"""Exploratory audit of CAS attribution against dev ingredient annotations."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.prompt_ablation import ARMS, DATA, OUT, EXAMPLES
from farit.src.analysis.report_ablation import table
from sdsbench import annotations


def main(scope):
    source=json.loads(((DATA if scope=="progress" else OUT)/(scope+".json")).read_text())
    assert source["split"]=="dev"
    mixes={d.document:d for d in annotations.load_gold(split="dev") if d.fields["substance_or_mixture"].value=="MIXTURE"}
    result=[]
    for r in source["fields"]:
        if r["doc"] not in mixes or r["field"]!="product_cas_number":
            continue
        doc=mixes[r["doc"]]
        cas=r["answer"][1]
        assert r["gold"][0]=="NOT_APPLICABLE"
        identical=[i for i in doc.ingredients.items if i.cas_number and i.cas_number==cas]
        result.append(dict(name=r["doc"],layer=r["layer"],arm=r["arm"],answer=r["answer"],raw=r["raw"],
                       matches=[dict(name=i.name,cas=i.cas_number,concentration=i.concentration,
                                     pages=[e.page for e in i.evidence]) for i in identical],
                       echo=cas in EXAMPLES))
    summary=[]
    for layer in ("native","ocr"):
        for arm in ARMS:
            records=[r for r in result if r["layer"]==layer and r["arm"]==arm]
            summary.append([layer,arm,len(records),sum(x["answer"][0]=="PRESENT" for x in records),
                            sum(bool(x["matches"]) for x in records),sum(x["echo"] for x in records)])
    md=["# CAS продукта на смесях · MLX 4-bit (dev) · "+scope,
        "Дополнительная проверка после просмотра ошибок. У всех смесей эталонный CAS продукта неприменим. Сравнение после обработки M1 с отдельно размеченными CAS ингредиентов по точному совпадению. Отсутствие совпадения не доказывает выдумку. Состав может быть размечен неполно. Совпадение не доказывает, откуда взят ответ.",
        table(["Слой","Промпт","Смесей","PRESENT","CAS компонента","Маркер P2"],summary),
        table(["SDS","Слой","Промпт","CAS продукта у M1","Компонент по gold","Доля","Стр."],
              [[x["name"][:6],x["layer"],x["arm"],x["answer"][1],
                ", ".join(str(a["name"]) for a in x["matches"]),", ".join(str(a["concentration"]) for a in x["matches"]),
                str(sorted({n for a in x["matches"] for n in a["pages"]}))] for x in result if x["answer"][0]=="PRESENT"])]
    dest=DATA if scope=="progress" else OUT
    (dest/(scope+"_mixtures.md")).write_text("\n\n".join(md)+"\n")
    print(md[2])


if __name__=="__main__":
    main(sys.argv[1])
