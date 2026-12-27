"""EXP-19. Replay M5 routing on frozen dev predictions without model calls."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.extraction.m5_review import apply_m5
from farit.src.analysis.report_ablation import table
from sdsbench import annotations
from sdsbench.schema import PredictionSet,FieldPrediction
from sdsbench.evaluator import evaluate

OUT=Path("farit/results/exp19_m5_review")


def main():
    OUT.mkdir(exist_ok=True)
    gold=annotations.load_gold(split="dev")
    dev={d.document for d in gold}
    assert len(dev)==20
    records=[]
    stats=[]
    for layer in ("native","ocr"):
        predictions={}
        scores={}
        for method in ("M1","M5"):
            file=Path(f"farit/data/predictions/s4_{method}_{layer}.json")
            p=PredictionSet.load(file)
            meta=json.loads(file.with_suffix(".meta.json").read_text())
            assert p.split==meta["split"]=="dev" and p.prediction_id==meta["prediction_id"]
            assert set(p.document_names)==dev and len(p.documents)==20
            assert meta["layer"]==layer and meta["model"]=="Qwen/Qwen3.5-2B"
            assert all(x["document"] in dev and x["layer"]==layer for x in meta["calls"])
            predictions[method]=p.by_document()
            scores[method]={(i.document,i.field):i for i in evaluate(gold,p).instances}
            assert len(scores[method])==140
        for d in gold:
            name=d.document
            a,b=predictions["M1"][name],predictions["M5"][name]
            calls=[x for x in meta["calls"] if x["document"]==name]
            decisions=apply_m5(a,b,calls)
            for field,g in d.fields.items():
                item=decisions[field]
                assert FieldPrediction.model_validate(item["candidate"])==a.fields[field]
                record=dict(layer=layer,document=name,field=field,**item,
                            original_m5=b.fields[field].model_dump(mode="json"),
                            gold=[g.state.value,g.value])
                for method in scores:
                    i=scores[method][name,field]
                    record[method]=dict(sv=i.conjunction_of(("state","value")),joint=i.joint_correct,
                                        support=i.axes["support"],axes=i.axes)
                records.append(record)
        rows=[r for r in records if r["layer"]==layer]
        for group,select,key in [
            ("M1",rows,"M1"),("M5 original",rows,"M5"),("M5 review · candidates",rows,"M1"),
            ("Auto · Yes",[r for r in rows if not r["review_required"]],"M1"),
            ("Review · all",[r for r in rows if r["review_required"]],"M1"),
            ("Review · No",[r for r in rows if r["verdict"]=="no"],"M1"),
            ("Review · skipped",[r for r in rows if r["verdict"]=="skipped"],"M1")]:
            stats.append([layer,group,len(select),sum(x[key]["sv"] for x in select),
                          sum(x[key]["joint"] for x in select),sum(x[key]["support"]=="satisfied" for x in select)])
    (OUT/"decisions.json").write_text(json.dumps(dict(split="dev",rows=records),ensure_ascii=False,indent=2)+"\n")
    md=["# M5 · проверка с сохранением ответа",
        "Замороженные M1 и M5, Qwen3.5-2B bf16, dev v1.3. Переиграна только политика обработки вердикта. В строке candidates хранятся все исходные кандидаты. В выдачу автоматически идут только Yes. Остальные требуют проверки. Строки пересекаются.",
        table(["Слой","Группа","N","Верно по состоянию и значению","Все оси","Support satisfied"],stats),
        "## Что было бы потеряно при замене на NOT_STATED",
        "No — вердикт M5 о цитате. Оценка support проверяет собственное утверждение системы. Она не устанавливает совпадение с эталоном. Для полей без обязательной цитаты возможен joint без support.",
        table(["Слой","SDS","Поле","Кандидат M1","Исходный M5","SV M1","Joint M1","SV M5"],[
             [r["layer"],r["document"][:6],r["field"],str(r["candidate"]["value"] or r["candidate"]["state"]),
              r["original_m5"]["state"],int(r["M1"]["sv"]),int(r["M1"]["joint"]),int(r["M5"]["sv"])]
             for r in records if r["verdict"]=="no"])]
    (OUT/"tables.md").write_text("\n\n".join(md)+"\n")
    print(md[2])


if __name__=="__main__":
    main()
