"""Audit mechanical effects of M1 repair, separately from scientific scores."""
from pathlib import Path
import sys
import json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.prompt_ablation import ARMS, DATA, OUT, EXAMPLES, IDS, docs
from farit.src.analysis.report_ablation import table


def audit(scope):
    scored=json.loads((OUT/(scope+".json")).read_text())
    assert scored["split"]=="dev"
    dev=set(docs())
    calls=scored["calls"]
    fields=scored["fields"]
    changes=[]
    rows=[]
    for arm in ARMS:
        for layer in ("native","ocr"):
            group=[x for x in calls if x["layer"]==layer and x["arm"]==arm]
            counts=Counter()
            for c in group:
                name=c["document"]
                assert name in dev
                raw=json.loads((DATA/f"{name[:-4]}_{layer}_{arm}.json").read_text())
                assert raw["config"]["split"]=="dev"
                user=raw["messages"][1]["content"]
                echoed=[e for e in EXAMPLES if e in raw["text"]]
                assert echoed==c["example_echo"]
                assert not any(e in user for e in EXAMPLES)
                counts["echo_requests"]+=int(bool(echoed))
                for f in fields:
                    if (f["doc"],f["layer"],f["arm"])!=(name,layer,arm):
                        continue
                    has_example=f["raw"][1] in EXAMPLES
                    remains=f["answer"][1] in EXAMPLES
                    counts["fields"]+=1
                    counts["echo_values"]+=has_example
                    counts["retained"]+=remains
                    counts["discarded_pass"]+=has_example and not remains and f["sv"]
                    counts["pair_changed"]+=f["repaired"]
                    counts["sv_no_change"]+=f["sv"] and not f["repaired"]
                    counts["sv"]+=f["sv"]
                    if has_example or f["repaired"]:
                        changes.append([name[:6],layer,arm,f["field"],str(f["raw"]),str(f["answer"]),"✓" if f["sv"] else "×"])
            rows.append([layer,arm,len(group)]+[counts[k] for k in ("echo_requests","fields","echo_values","retained","discarded_pass","pair_changed","sv","sv_no_change")])
    lines=["# Что изменил парсер · MLX 4-bit (dev) · "+scope,
           "Учитываются три буквальных маркера P2 из formats.json. Их нет в переданных текстах документов. Эхо в ответе охватывает весь сырой текст, включая ингредиенты. Эхо в полях — только точное совпадение значения одного из семи полей продукта с маркером. Показаны пары состояние/значение до и после стандартной обработки, без правок к эталону.",
           table(["Слой","Промпт","Вызовы","С эхом","Поля","Эхо в полях","Осталось","Удалено и SV зачтён","Δ пары","SV","SV без Δ пары"],rows),
           "SV без Δ пары считает зачтённые поля, где восстановление не изменило саму пару. Это дополнительная диагностика. Она не требует корректного JSON целиком и не означает, что исходная цитата прошла проверку.",
           "## Все изменения пар и буквальные подстановки в поля",
           table(["SDS","Слой","Промпт","Поле","До","После","SV"],changes)]
    (OUT/(scope+"_repair.md")).write_text("\n\n".join(lines)+"\n")


if __name__=="__main__":
    audit(sys.argv[1])
