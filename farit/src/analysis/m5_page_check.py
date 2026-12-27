"""Exploratory post-hoc page check, distinct from the M5 review-only policy."""
from pathlib import Path
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.m5_after_prompts import OUT,old
from farit.src.analysis.report_ablation import table
from sdsbench import annotations,textlayer
from sdsbench.schema import FieldPrediction


def on_page(candidate,doc):
    if candidate is None or not candidate.cited_spans:
        return False
    for span in candidate.cited_spans:
        page=doc.page(span.page)
        if page is None or not textlayer.occurs_on_page(page,span.text):
            return False
    return True


def main():
    dev={d.document for d in annotations.load_gold(split="dev")}
    j=json.loads((OUT/"fields.json").read_text())
    m=json.loads((old.OUT/"dev.json").read_text())
    hub=json.loads((OUT.parent/"exp19_m5_review/decisions.json").read_text())
    assert j["split"]==m["split"]==hub["split"]=="dev"
    idx={(r["doc"],r["layer"],r["arm"],r["field"]):r["converted"] for r in m["fields"]}
    rows=[]
    def add(n,l,a,f,claim,sv,joint,marker):
        assert n in dev and claim
        p=FieldPrediction.model_validate(claim)
        ok=on_page(p,textlayer.load(n,l))
        rows.append(dict(doc=n,layer=l,arm=a,field=f,sv=sv,joint=joint,marker=marker,
                         found=ok,spans=[dict(page=s.page,text=s.text) for s in p.cited_spans]))
    for r in j["rows"]:
        if not r["review"]:
            k=r["doc"],r["layer"],r["arm"],r["field"]
            add(*k,idx[k],r["sv"],r["joint"],r["marker"])
    for r in hub["rows"]:
        if not r["review_required"]:
            add(r["document"],r["layer"],"bf16",r["field"],r["candidate"],r["M1"]["sv"],r["M1"]["joint"],False)
    old.save(OUT/"page_check.json",dict(split="dev",rows=rows))
    stats=[]
    for arm in ("bf16","P0","P1","P2"):
        for l in ("native","ocr"):
            group=[r for r in rows if r["arm"]==arm and r["layer"]==l]
            kept=[r for r in group if r["found"]]
            lost=[r for r in group if not r["found"]]
            stats.append([l,arm,len(group),len(kept),sum(x["sv"] for x in kept),sum(x["joint"] for x in kept),
                          len(lost),sum(x["sv"] for x in lost),sum(x["joint"] for x in lost),sum(x["marker"] for x in kept) if arm=="P2" else "—"])
    t=table(["Слой","Условия","Yes","Осталось","SV","Joint","На проверку дополнительно","Из них SV","Из них Joint","Маркеры в выдаче"],stats)
    print(t)
    (OUT/"page_check.md").write_text("# Дополнительная проверка страницы · после наблюдения ошибки\n\nПроверяем все цитаты и предпосылки, включая номер страницы, через occurs_on_page по соответствующему слою. Сопоставление после нормализации, в порядке чтения или строк. Доступ к gold нужен только при оценке. В каждой группе 140 входных полей. bf16 — замороженные решения EXP-19, P0–P2 — локальные MLX 4-bit (dev) из EXP-21. Столбцы SV и Joint считают оставшиеся правильные ответы.\n\n"+t+"\n\nПроверка использует тот же тест вхождения, что и оценщик. Отсутствие потерь Joint частично обусловлено этим пересечением. Совпадение строки не устанавливает принадлежность значения продукту. Плохой OCR, неверный номер страницы или перефразирование также дают отказ.\n")


if __name__=="__main__":
    main()
