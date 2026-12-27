"""EXP-16. Read-only dev replay of canonical S4, plus input reconstruction."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sdsbench import annotations, textlayer
from sdsbench.evaluator import PASSING, evaluate, evaluate_instance
from sdsbench.schema import FieldPrediction, PredictionSet
from farit.src.extraction import methods as m, backends

OUT = ROOT / "farit/results/exp16_prior_m1"
PRED = ROOT / "farit/data/predictions"
FOCUS = {"sds_04.pdf": [(2,"811-97-2"),(4,"MOLECULAR WEIGHT")],
         "sds_13.pdf": [(2,"7440-37-1"),(5,"39.95")],
         "sds_16.pdf": [(1,"14808-60-7"),(5,"60.08")]}
IDS = ["product_cas_number","chemical_formula","molecular_weight"]
METHODS = ["LOO"] + [f"M{i}" for i in range(1,7)]
LAYERS = ["native","ocr"]


def pair(state, value):
    return (state.value if state else None, (value or "").strip().lower() or None)


def prior(gold):
    result = {}
    for doc in gold:
        for field in doc.fields:
            donors = [d.fields[field] for d in gold if d.document != doc.document]
            assert len(donors) == 19
            counts = Counter(pair(x.state,x.value) for x in donors)
            winner, votes = counts.most_common(1)[0]
            exemplar = next(x for x in donors if pair(x.state,x.value)==winner)
            pred = FieldPrediction(state=exemplar.state,value=exemplar.value)
            result[doc.document,field] = (pred,votes,sum(v==votes for v in counts.values()))
    return result


def trace(doc, layer, prediction):
    name = doc.document
    meta = json.loads((PRED/f"s4_M1_{layer}.meta.json").read_text())
    assert meta["split"]=="dev" and meta["prediction_id"]==prediction.prediction_id
    call, = [c for c in meta["calls"] if c["document"]==name]
    t = textlayer.load(name,layer)
    system,user = m.llm.build_messages(name,t,"rows")
    messages = [dict(role="system",content=system+"\n\n"+m._M1_FORMAT),dict(role="user",content=user)]
    key = backends.cache_key(meta["backend"],meta["model"],messages,3000,m.llm.LlmOutput.model_json_schema())
    cached = backends.CACHE_DIR/(key+".json")
    pred = prediction.by_document()[name]
    pages = {p.page_number:p.row_text for p in t.pages}
    excerpts = {}
    with pymupdf.open(ROOT/"documents"/name) as pdf:
        assert len(pdf)==len(pages)
        for number,needle in FOCUS[name]:
            page = pdf[number-1]
            rect = page.search_for(needle)[0]
            clip = pymupdf.Rect(0,rect.y0-54,page.rect.width,rect.y1+58)
            if layer=="native":
                page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5),clip=clip).save(OUT/f"{name[:-4]}-p{number}.png")
            lines = pages[number].splitlines()
            excerpts[number] = [f"{i+1} {line}" for i,line in enumerate(lines)
                                if any(s in line.lower() for s in ("cas ","chemical formula","molecular","811-","7440-","14808-","argon","ingredient name","concentration shown","tetrafluoroethane","substance/mixture"))]
    fields = {}
    for f in ["substance_or_mixture"]+IDS:
        gold = doc.fields[f]
        normalized = "".join((gold.value or "").lower().split())
        hits = [n for n,s in pages.items() if normalized and normalized in "".join(s.lower().split())]
        fields[f] = dict(gold=[gold.state.value,gold.value],gold_pages=sorted({x.page for x in gold.gold_targets}),
                         whitespace_folded_hits=hits,converted=pred.fields[f].model_dump(mode="json"))
    return dict(call=call,cache_key=key,cache_found=cached.is_file(),input_chars=len(user),
                page_count=len(pages),excerpts=excerpts,fields=fields,ingredients=pred.ingredients.model_dump(mode="json"))


def record(i, method, layer, base):
    pred,votes,ties = base
    gold = pair(i.gold_state,i.gold_value)
    got = pair(i.predicted_state,i.predicted_value)
    mode = pair(pred.state,pred.value)
    ok = lambda *axes: all(i.axes[a] in PASSING for a in axes)
    evidence = i.gold_requires_evidence
    return dict(method=method,layer=layer,document=i.document,field=i.field,kind=i.gold_derivation,
                gold=gold,prior=mode,votes=votes,tied_modes=ties,agree=gold==mode,prediction=got,
                exact=got==gold,sv=ok("state","value"),copies_prior=got==mode,evidence=evidence,
                localized=evidence and ok("page","span","bbox"),support=evidence and i.axes["support"]=="satisfied",
                joint=i.joint_correct,axes=i.axes,quote=i.predicted_evidence,page=i.predicted_page,
                gold_pages=i.gold_pages,reason=i.support_note)


def groups(r):
    yield "all"
    yield r["kind"]
    if r["kind"] in ("ONTOLOGY","COMPOSITION_IMPLIED"):
        yield "inference"
    yield "agree" if r["agree"] else "disagree"
    if r["tied_modes"]>1:
        yield "tie"
    elif not r["agree"]:
        yield "unique_disagree"
        if r["kind"]=="EXPLICIT":
            yield "explicit_conflict"
            if r["gold"][0]=="PRESENT":
                yield "printed_conflict"
    yield r["field"]
    if not r["agree"]:
        yield r["field"]+"/disagree"


def summarize(rows):
    buckets = {}
    for r in rows:
        for group in groups(r):
            c = buckets.setdefault((group,r["method"],r["layer"]),Counter())
            c["n"] += 1
            for key in ("exact","sv","copies_prior","evidence","localized","support","joint"):
                c[key] += int(r[key])
            c["joint_ev"] += int(r["joint"] and r["evidence"])
    return [dict(group=g,method=m,layer=l,**v) for (g,m,l),v in sorted(buckets.items())]


def table(stats):
    lines = ["# S4 · контроль по частотному ответу · dev v1.3",
             "Все ячейки показывают число успехов. N — знаменатель для точного совпадения, оценки state+value, совпадения с prior и joint. E — число полей с обязательным доказательством для локализации (page + span + bbox), support и joint E. Support учитывает только satisfied, включая поддержку ошибочного утверждения, и исключает n/a. LOO не предъявляет цитат. На ABSENT возможен joint без цитаты. Срезы пересекаются.",
             "LOO выбирает самую частую пару состояния и значения в остальных документах. При равенстве частот берётся первая по порядку документов. Точное сравнение использует нижний регистр и удаляет внешние пробелы. Оценщик дополнительно учитывает допустимые варианты и тип поля. Срезы согласия определены по точному сравнению."]
    lines.append("disagree — несовпадение с эталоном. tie — несколько равных мод. unique_disagree — единственная мода расходится с эталоном. explicit_conflict — из них с явным указанием в документе. printed_conflict — подмножество EXPLICIT со значением PRESENT. inference — ONTOLOGY и COMPOSITION_IMPLIED. copies_prior в файлах означает только равенство пары после нормализации, механизм совпадения неизвестен.")
    for group in dict.fromkeys(["all","agree","disagree","tie","unique_disagree","explicit_conflict","printed_conflict","inference"]+[s["group"] for s in stats]):
        lines += ["## "+group,"|Метод|Слой|N|Точно|Оценщик|Как prior|Joint|E|Локализация|Support|Joint E|\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for s in stats:
            if s["group"]==group:
                lines[-1]+="\n|"+"|".join(str(s[k]) for k in ("method","layer","n","exact","sv","copies_prior","joint","evidence","localized","support","joint_ev"))+"|"
    (OUT/"tables.md").write_text("\n\n".join(lines)+"\n")


def main():
    OUT.mkdir(exist_ok=True)
    gold = sorted(annotations.load_gold(split="dev"),key=lambda d:d.document)
    dev = {d.document for d in gold}
    assert len(dev)==len(gold)==20 and set(FOCUS)<=dev and pymupdf.VersionBind=="1.28.2"
    modes = prior(gold)
    assert len(modes)==140
    rows, traces = [], {}
    for method in METHODS:
        for layer in LAYERS:
            if method=="LOO":
                instances = [evaluate_instance(d,f,x,modes[d.document,f][0],layer=layer)
                             for d in gold for f,x in d.fields.items()]
            else:
                p = PredictionSet.load(PRED/f"s4_{method}_{layer}.json")
                assert p.split=="dev" and set(p.document_names)==dev and len(p.documents)==20
                assert p.configuration["layer"]==layer
                instances = evaluate(gold,p).instances
                if method=="M1":
                    for d in gold:
                        if d.document in FOCUS:
                            traces[layer+"/"+d.document] = trace(d,layer,p)
            assert len(instances)==140 and sum(i.gold_requires_evidence for i in instances)==134
            rows.extend(record(i,method,layer,modes[i.document,i.field]) for i in instances)
    stats = summarize(rows)
    for name,obj in [("instances",rows),("trace",traces),("summary",stats)]:
        (OUT/(name+".json")).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
    with (OUT/"summary.csv").open("w") as file:
        w=csv.DictWriter(file,fieldnames=stats[0].keys())
        w.writeheader()
        w.writerows(stats)
    table(stats)
    issues = ["# M1 · все ошибки по состоянию или значению",
              "Данные после преобразования ответа. Пустое значение обозначено прочерком. Совпадение с prior относится ко всей паре. Страницы в последнем столбце относятся к gold.",
              "|Слой|Документ|Поле|Gold|M1|Как prior|Страницы|\n|---|---|---|---|---|---|---|"]
    for row in rows:
        if row["method"]!="M1" or row["sv"]:
            continue
        def display(key):
            state,value = row[key]
            return f"{state} {value or '—'}".replace("|","&#124;").replace("\n"," ")
        issues[-1]+="\n|"+"|".join([row["layer"],row["document"],row["field"],display("gold"),display("prediction"),
                                  "да" if row["copies_prior"] else "нет",str(row["gold_pages"])])+"|"
    (OUT/"errors.md").write_text("\n\n".join(issues)+"\n")


if __name__=="__main__":
    main()
