"""Score raw versus repaired literal tracking and paired M1 controls."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.controlled_ablation import (
    DATA, OUT, LAYERS, CONTROL, MARKERS, PREFIX, PANEL, old, load, inputs, trials)
from farit.src.analysis.report_ablation import table
from sdsbench import annotations
from sdsbench.evaluator import evaluate_instance

FORM="substance_or_mixture"


def record(row,gold):
    text=row["text"]
    cfg=row["config"]
    layer=cfg["layer"]
    raw=old.m.extract_json_object(text)
    try:
        old.m.llm.LlmOutput.model_validate(json.loads(text))
        strict=True
    except ValueError:
        strict=False
    try:
        parsed=old.m.parse_llm_output(text)
    except (ValueError,TypeError):
        parsed=None
    pred=None
    if parsed:
        pred,_=old.m.llm.to_document_prediction(gold.document,parsed,old.m.textlayer.load(gold.document,layer),"rows")
    fields={}
    for f,truth in gold.fields.items():
        src=(raw or {}).get(f)
        src=src if isinstance(src,dict) else {}
        answer=pred.fields.get(f) if pred else None
        e=evaluate_instance(gold,f,truth,answer,layer=layer)
        fields[f]=dict(raw_item=(raw or {}).get(f),raw=[src.get("state"),src.get("value")],
                       final=[answer.state.value,answer.value] if answer else [None,None],
                       gold=[truth.state.value,truth.value],sv=e.conjunction_of(("state","value")),
                       joint=e.joint_correct,axes=e.axes,quote=e.predicted_evidence,page=e.predicted_page)
    return dict(**cfg,sha256=row["sha256"],input_tokens=row["input_tokens"],output_tokens=row["output_tokens"],
                seconds=row["seconds"],object=raw is not None,parsed=pred is not None,strict=strict,
                fields=fields)


def rotation(field,rows):
    markers=MARKERS[field]
    out=[]
    for marker,row in zip(markers,rows,strict=True):
        text=row["text"]
        obj=old.m.extract_json_object(text)
        raw=(obj or {}).get(field)
        raw=raw if isinstance(raw,dict) else {}
        user=row["messages"][1]["content"]
        assert all(m not in user for m in markers)
        assert [m for m in markers if m in row["messages"][0]["content"]]==[marker]
        out.append(dict(marker=marker,anywhere=marker in text,
                        wrong_marker=[m for m in markers if m!=marker and m in text],
                        value=raw.get("value"),state=raw.get("state"),
                        own=raw.get("value")==marker,complete=obj is not None,
                        other_fields=[f for f,v in (obj or {}).items() if f!=field and marker in json.dumps(v)],
                        in_citation=marker in json.dumps([raw.get("evidence"),raw.get("premises")]),
                        citation=raw.get("evidence")))
    return out


def collect(progress=False):
    gold={d.document:d for d in annotations.load_gold(split="dev")}
    assert set(old.docs())==set(gold)
    runs={}
    rot=[]
    for name in sorted(gold):
        for layer in LAYERS:
            req=inputs(name,layer)
            batch={}
            for arm in ["P0","P2"]+trials(name):
                if progress and arm not in ("P0","P2") and not (DATA/f"{name[:-4]}_{layer}_{arm}.json").exists():
                    continue
                row=load(name,layer,arm)
                assert req[arm]==row["messages"]
                batch[arm]=row
                runs[name,layer,arm]=record(row,gold[name])
            for field,prefix in PREFIX.items():
                arms=["P2",prefix+"B",prefix+"C"]
                if not set(arms)<=batch.keys():
                    continue
                rows=[batch[a] for a in arms]
                assert len({r["input_tokens"] for r in rows})==1
                cells=rotation(field,rows)
                for a,c in zip(arms,cells):
                    v=runs[name,layer,a]["fields"][field]["final"][1]
                    c.update(final=v,retained=v==c["marker"])
                rot.append(dict(document=name,layer=layer,field=field,cells=cells))
    return runs,rot


def marker_report(rot):
    summary=[]
    detail=[]
    for field in PREFIX:
        for l in LAYERS:
            group=[x for x in rot if x["layer"]==l and x["field"]==field]
            if not group:continue
            def all_hits(k,start=0):
                return sum(all(v[k] for v in x["cells"][start:]) for x in group)
            summary.append([PREFIX[field],l,len(group),all_hits("complete"),all_hits("anywhere"),
                            all_hits("own"),all_hits("own",1),all_hits("retained"),all_hits("retained",1)])
            for x in group:
                cells=x["cells"]
                detail.append([x["document"][:6],l,PREFIX[field]]+[
                    ("нет объекта" if not c["complete"] else str(c["value"] or "—")) for c in cells]+[
                    "".join("✓" if c["own"] else "·" for c in cells),
                    "".join("✓" if c["retained"] else "·" for c in cells)])
    head=table(["Поле","Слой","N","Объект ABC","В тексте ABC","В поле ABC","В поле BC","После ABC","После BC"],summary)
    return "\n\n".join(["# Ротация маркеров · MLX 4-bit (dev)",
        "Каждая строка сводки считает документы. ABC требует точного совпадения с текущим маркером во всех трёх ответах, BC — в обоих новых ответах. Для «В тексте» достаточно вхождения в любом месте. «В поле» проверяет исходное значение нужного поля в извлечённом JSON-объекте без исправлений. «После» проверяет результат стандартной обработки. Отсутствие объекта засчитывается как промах.",
        table(["Поле","A из P2","B","C"],[[PREFIX[f],*v] for f,v in MARKERS.items()]),
        head,"Для CAS взяты все документы dev. Для формулы и массы выбраны 03 и 08 с прежними подстановками, 04 и 16 с напечатанными значениями. Слои повторяют документы. В одной серии изменён только один литерал.",
        table(["SDS","Слой","Поле","A","B","C","До","После"],detail)])+"\n"


def control_report(runs):
    summary=[]
    for l in LAYERS:
        names=sorted({n for n,layer,a in runs if layer==l and a=="P0"})
        complete=[n for n in names if all((n,l,a) in runs for a in CONTROL)]
        matched=[n for n in complete if all(runs[n,l,a]["parsed"] for a in CONTROL)]
        for label,subset in (("все",complete),("общие",matched)):
            for a in CONTROL:
                cells=[runs[n,l,a] for n in subset]
                pairs=[(runs[n,l,"P0"]["fields"][f],r["fields"][f]) for n,r in zip(subset,cells) for f in r["fields"]]
                forms=[r["fields"][FORM] for r in cells]
                identifiers=[r["fields"][f] for r in cells for f in old.IDS]
                summary.append([l,label,a,len(cells),sum(r["strict"] for r in cells),sum(r["parsed"] for r in cells),
                    len(pairs),sum(x["sv"] for b,x in pairs),sum(x["joint"] for b,x in pairs),
                    sum(not b["sv"] and x["sv"] for b,x in pairs),sum(b["sv"] and not x["sv"] for b,x in pairs),
                    sum(x["sv"] for x in forms),sum(x["final"][1]=="SUBSTANCE" for x in forms),
                    sum(x["sv"] for x in identifiers),sum(x["final"][0]=="NOT_STATED" for x in identifiers)])
    return "\n\n".join(["# Контроль примера M1 · MLX 4-bit (dev)",
        "P0 — контроль из EXP-17. P3 — схема без заполненного примера. P4 меняет только MIXTURE на SUBSTANCE. P5 меняет только состояния трёх идентификаторов с NOT_APPLICABLE на NOT_STATED. P4 и P5 оставляют противоречивые подсказки намеренно.",
        "N — документы, «Строго» — весь JSON принят LlmOutput без восстановления, «Разбор» — сработал штатный парсер. SV — зачёт состояния и значения, Joint — все оси, + и − относительно P0. «Общие» исключают документ на этом слое, если любой вариант не разобран. Форма — одно поле на документ, ID — три поля. Счётчики SUBSTANCE и NOT_STATED относятся к итоговому предсказанию.",
        table(["Слой","Срез","Промпт","N","Строго","Разбор","Полей","SV","Joint","+","−","Форма SV","SUBSTANCE","ID SV","ID NOT_STATED"],summary)])+"\n"


def main():
    progress="--progress" in sys.argv
    out=DATA if progress else OUT
    runs,rot=collect(progress)
    if not progress:
        assert len(runs)==316 and len(rot)==56
    old.save(out/"responses.json",list(runs.values()))
    old.save(out/"rotation.json",rot)
    (out/"rotation.md").write_text(marker_report(rot))
    (out/"controls.md").write_text(control_report(runs))
    print(len(runs),"calls including controls,",len(rot),"triples")
    print(marker_report(rot).split("\n\n")[3])


if __name__=="__main__":
    main()
