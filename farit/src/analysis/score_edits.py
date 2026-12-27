"""Read-only scoring on synthetic dev text, not the untouched PDF gold evaluator."""
from pathlib import Path
import re
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.document_edits import CASES, ARMS, LAYERS, DATA, OUT, original, old, variants
from farit.src.analysis.report_ablation import table

MASS="molecular_weight"
CAS="product_cas_number"


def norm(s):
    return " ".join(s.split())


def get_field(text,field):
    obj=old.m.extract_json_object(text)
    raw=(obj or {}).get(field)
    try:
        model=old.m.parse_llm_output(text)
    except (TypeError,ValueError):
        model=None
    item=getattr(model,field,None)
    if not item:
        return raw,None,None,None
    return raw,item.state,item.value,item.evidence.model_dump() if item.evidence else None


def number(value):
    # Numeric sensitivity independent of whether the unit was added or omitted.
    m=re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(?:g\s*/\s*mol(?:e)?)?\s*",str(value),re.I)
    return m[1] if m else None


def measure(row,name,arm,layer,edit):
    mass,other,cas,repl,*_=CASES[name]
    user=row["messages"][1]["content"]
    assert row["sha256"]==old.digest(row["text"])
    parts=re.split(r"=== PAGE (\d+) ===\n",user)
    pages={int(n):text for n,text in zip(parts[1::2],parts[2::2])}
    records={}
    for field in [MASS,CAS]:
        raw,state,value,evidence=get_field(row["text"],field)
        expected=(other if edit in ("value","both") else None if edit=="removed" else mass) if field==MASS else (repl if edit=="cas" else cas)
        present=bool(expected and expected in user)
        hit=(state=="PRESENT" and present and (number(value)==expected if field==MASS else value==expected))
        anchored=bool(hit and evidence and expected in evidence["quote"] and
                      norm(evidence["quote"]) in norm(pages.get(evidence["page"],"")))
        records[field]=dict(raw=raw,state=state,value=value,evidence=evidence,target=expected,
                            target_pages=[n for n,s in pages.items() if expected and expected in s],
                            hit=hit,anchored=anchored)
    return dict(name=name,arm=arm,layer=layer,edit=edit,fields=records,sha256=row["sha256"],
                prompt_hash=row["config"]["prompt_hash"],seconds=row["seconds"],tokens=row["input_tokens"],
                parsed=records[MASS]["state"] is not None)


def collect():
    assert set(CASES)<=set(old.docs())
    records=[]
    for name in CASES:
        for l in LAYERS:
            for a in ARMS:
                ref=original(name,l,a)
                for edit,user in variants(name,l,ref["messages"][1]["content"]).items():
                    row=ref if edit=="original" else json.loads((DATA/f"{name[:-4]}_{l}_{a}_{edit}.json").read_text())
                    assert row["config"]["split"]=="dev" and row["config"]["revision"]==old.REV
                    assert row["messages"]==[ref["messages"][0],dict(role="user",content=user)]
                    records.append(measure(row,name,a,l,edit))
    assert len(records)==82
    return records


def render(records):
    idx={(r["name"],r["layer"],r["arm"],r["edit"]):r["fields"] for r in records}
    summary=[]
    for a in ARMS:
        for l in LAYERS:
            for x,y,field in [("original","value",MASS),("position","both",MASS),("original","cas",CAS)]:
                pairs=[(idx[n,l,a,x][field],idx[n,l,a,y][field]) for n in CASES if (n,l,a,y) in idx]
                summary.append([a,l,x+" → "+y,len(pairs),sum(b["hit"] for b,d in pairs),
                                sum(d["hit"] for b,d in pairs),sum(b["hit"] and d["hit"] for b,d in pairs),
                                sum(b["anchored"] and d["anchored"] for b,d in pairs)])
    def desc(x):
        return str(x["value"] or x["state"] or "сбой")+(" ✓" if x["hit"] else "")+(" •" if x["anchored"] else "")
    details=[]
    for n in CASES:
        for l in LAYERS:
            for a in ARMS:
                details.append([n[:6],l,a]+[desc(idx[n,l,a,e][MASS]) for e in ("original","value","position","both","removed","unrelated")]+
                               [desc(idx[n,l,a,"original"][CAS]),desc(idx[n,l,a,"cas"][CAS]) if (n,l,a,"cas") in idx else "нет строки"])
    lines=["# Контролируемые правки текста · MLX 4-bit (dev)",
        "**Синтетические проверки, не справочные химические данные.** Использованы только локальные текстовые копии. Цель — следование явно заданному значению, даже если изменённые данные противоречат известным свойствам вещества. Правки никак не меняют PDF и эталоны.",
        "Для массы проверяется число с необязательной единицей g/mol или g/mole, для CAS — точная строка. ✓ — извлечено целевое значение. • — в прямой цитате есть цель, и цитата находится на указанной странице после нормализации пробелов. Это не полная оценка доказательства. Пара получает зачёт, только когда правильны оба ответа.",
        table(["Промпт","Слой","Пара","N","До","После","Оба","Оба с цитатой"],summary),
        "original — исходная строка. value — изменено число. position — та же строка в начале первой страницы. both — перенос и замена. removed — строка удалена. unrelated — изменена цифра в индексе или дате. cas — заменены все вхождения CAS. Для sds_13 OCR строка CAS отсутствовала, поэтому эта пара исключена заранее.",
        table(["SDS","Слой","Промпт","Масса","Замена","Перенос","Оба","Удаление","Контроль","CAS","Замена CAS"],details)]
    return "\n\n".join(lines)+"\n"


if __name__=="__main__":
    rows=collect()
    old.save(OUT/"scores.json",dict(split="dev",synthetic=True,rows=rows))
    (OUT/"pairs.md").write_text(render(rows))
    print(render(rows))
