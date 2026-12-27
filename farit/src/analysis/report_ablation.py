"""Generate paired EXP-17 tables without inference."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.prompt_ablation import OUT,ARMS,IDS,PILOT

LABEL={"all":"Все поля","matched":"Все три ответа разобраны","missed":"Пять пропусков EXP-16","positive":"Положительный контроль",
       "absence":"Отсутствующие идентификаторы","form":"Форма продукта",
       "identifiers":"Все идентификаторы","remaining_ids":"Остальные идентификаторы",
       "mixture_ids":"Идентификаторы смесей","other":"Название, поставщик, вспышка"}


def cell(x):
    return str(x).replace("|","&#124;").replace("\n"," ").replace("<","&lt;").replace(">","&gt;")


def table(headers,rows):
    return "\n".join("|"+"|".join(map(cell,row))+"|" for row in [headers,["---"]*len(headers),*rows])


def generate(scope):
    data=json.loads((OUT/(scope+".json")).read_text())
    fields=data["fields"]
    calls=data["calls"]
    idx={(x["doc"],x["field"],x["layer"],x["arm"]):x for x in fields}
    def label(r):
        state,value=r["answer"]
        return ("✓ " if r["sv"] else "× ")+(str(value) if state=="PRESENT" else state or "Сбой")+(" •" if r["joint"] else "")
    lines=["# EXP-17 · MLX 4-bit (dev) · "+scope,
           "Отдельный прогон Qwen3.5-2B на Mac. P0 — исходный пример смеси, P1 — заполнители, P2 — пример вещества с синтетическими значениями. Все три варианта заново запущены на одних весах. Сравнение с bf16 требует отдельного прогона.",
           "## Результаты",
           "SV — состояние и значение по оценщику, Joint — все семь осей. Плюс и минус показывают исправления и потери SV относительно местного P0 на тех же полях. Δ ответа учитывает любое изменение пары, включая разное написание. Группы пересекаются. В отсутствие ответа начисляется ошибка. Дополнительный срез matched оставляет только документы, где на данном слое удалось разобрать все три ответа. Это анализ чувствительности к сбоям, а не замена основной оценки.",
           table(["Слой","Группа","Промпт","N","SV","Joint","+","−","Δ ответа","N/A"],
                 [[l,LABEL[g],r["arm"],r["n"],r["sv"],r["joint"],r["gains"],r["losses"],r["changed"],r["na"]]
                 for g in LABEL for l in ("native","ocr") for r in data["stats"] if r["group"]==g and r["layer"]==l]),
           "## Качество структуры ответа",
           "JSON означает корректный документ целиком. Строго — дополнительно проходит LlmOutput до восстановления. Разобрано — удалось получить структуру стандартным парсером M1. Эхо — обнаружена буквальная подстановка синтетического значения P2 где-либо в тексте. Противоречие — SUBSTANCE и хотя бы один идентификатор NOT_APPLICABLE, повод для проверки.",
           table(["Слой","Промпт","Запросов","JSON","Строго","Разобрано","Эхо","Заполнители","Противоречие","Форма вне словаря","Токены вход","Выход"],
                 [[l,a,len(c)]+[sum(bool(x[k]) for x in c) for k in ("valid_json","strict","parsed","example_echo","placeholders","substance_na","invalid_form")]+
                  [sum(x[k] for x in c) for k in ("input_tokens","output_tokens")]
                  for l in ("native","ocr") for a in ARMS for c in [[x for x in calls if x["arm"]==a and x["layer"]==l]]]),
           "## Ответы по документам",
           "✓ — SV зачтён, × — ошибка SV, • — зачтены все оси. Показаны все целевые поля пилота и остальные поля с изменениями ответа либо Joint.",
           table(["SDS","Слой","Поле","Gold","P0","P1","P2"],[
               [d[:6],l,f,r["gold"][1] or r["gold"][0]]+[label(v) for v in group]
               for (d,f,l,a),r in idx.items() if a=="P0"
               for group in [[idx[d,f,l,b] for b in ARMS]]
               if (d in PILOT and f in (*IDS,"substance_or_mixture")) or len({str((v["answer"],v["joint"])) for v in group})>1])]
    (OUT/(scope+".md")).write_text("\n\n".join(lines)+"\n")


if __name__=="__main__":
    generate(sys.argv[1])
