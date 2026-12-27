"""EXP-22. Same page, same words, change the order in a two-row property block."""
import sys
import time
import json
from pathlib import Path
from collections import Counter
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import document_edits as base
from farit.src.analysis.score_edits import MASS,measure,number
from farit.src.analysis.report_ablation import table
from farit.src.analysis.prompt_ablation import ROOT,digest,save,REV,MODEL,SNAP,backends,m

DATA=ROOT/"farit/data/exp22_mlx"
OUT=ROOT/"farit/results/exp22_mlx"
BEFORE={"sds_04.pdf":"PHYSICAL STATE:","sds_13.pdf":"Flow time (ISO 2431) :","sds_16.pdf":"Molecular Formula"}


def transpose(text,name,target):
    lines=text.split("\n")
    pos,=[i for i,line in enumerate(lines) if "molecular weight" in line.lower() and target in line]
    key=BEFORE[name]
    assert lines[pos-1].startswith(key+" ")
    left=lines[pos-1][len(key):].strip()
    label,value=lines[pos].split(target,1)
    right=target+value
    lines[pos-1:pos+1]=[key+"\t"+label.rstrip(),left+"\t"+right]
    result="\n".join(lines)
    assert Counter(result.split())==Counter(text.split()) and text!=result
    return result


def jobs():
    assert set(base.CASES)<=set(base.old.docs())
    for name in base.CASES:
        for l in base.LAYERS:
            for a in base.ARMS:
                for e in ("original","value"):
                    prev=base.original(name,l,a) if e=="original" else json.loads((base.DATA/f"{name[:-4]}_{l}_{a}_value.json").read_text())
                    user=prev["messages"][1]["content"]
                    assert prev["config"]["split"]=="dev" and prev["config"]["revision"]==REV
                    msg=[prev["messages"][0],dict(role="user",content=transpose(user,name,base.CASES[name][int(e=="value")]))]
                    yield name,l,a,e,prev,msg,DATA/f"{name[:-4]}_{l}_{a}_{e}.json"


def generate():
    import mlx.core as mx
    engine=backends.MlxBackend(str(SNAP))
    engine._ensure_loaded()
    mx.random.seed(0)
    DATA.mkdir(exist_ok=True)
    for name,l,a,e,prev,msg,path in jobs():
        config=dict(model=MODEL,revision=REV,split="dev",document=name,layer=l,arm=a,
                    synthetic=True,edit=e,layout="columns",prompt_hash=digest(engine._apply_template(engine._tokenizer,msg)),
                    temperature=0,limit=3000,thinking=False)
        if path.exists():
            assert json.loads(path.read_text())["config"]==config
            continue
        print(path.name,flush=True)
        start=time.monotonic()
        g=engine.generate(msg,max_tokens=3000)
        save(path,dict(config=config,messages=msg,text=g.text,sha256=digest(g.text),input_tokens=g.usage.prompt_tokens,
                       output_tokens=g.usage.completion_tokens,seconds=round(time.monotonic()-start,3)))


def score():
    data=[]
    for n,l,a,e,prev,msg,path in jobs():
        cur=json.loads(path.read_text())
        assert cur["messages"]==msg and cur["config"]["split"]=="dev"
        row=dict(document=n,layer=l,arm=a,edit=e)
        for k,r in (("rows",prev),("columns",cur)):
            result=measure(r,n,a,l,e)
            fld=result["fields"][MASS]
            v=number(fld["value"] or "")
            row[k]=dict(**fld,numeric=bool(fld["state"]=="PRESENT" and v and Decimal(v)==Decimal(fld["target"])),
                        parsed=result["parsed"])
        p,q=[m.parse_llm_output(r["text"]) for r in (prev,cur)]
        row["other_changed"]=None if not p or not q else [
            f for f in m.PRODUCT_FIELD_NAMES if f!=MASS and
            (getattr(p,f).state,getattr(p,f).value)!=(getattr(q,f).state,getattr(q,f).value)]
        data.append(row)
    assert len(data)==24
    OUT.mkdir(exist_ok=True)
    save(OUT/"pairs.json",dict(split="dev",synthetic=True,rows=data))
    def desc(x):
        return str(x["value"] or x["state"] or "сбой")+(" ✓" if x["numeric"] else "")+(" •" if x["anchored"] else "")
    t=table(["SDS","Слой","Пример","Вход","Построчно","По столбцам","Другие изменения"],
        [[x["document"][:6],x["layer"],x["arm"],x["edit"],desc(x["rows"]),desc(x["columns"]),
          ", ".join(x["other_changed"]) if x["other_changed"] is not None else "сбой"] for x in data])
    (OUT/"tables.md").write_text("# Текстовая таблица · MLX 4-bit (dev)\n\nСинтетические тексты. Страница остаётся прежней. Две соседние пары «свойство — значение» преобразованы в строку заголовков и строку значений. ✓ — число совпадает, включая несущественные нули. • — целевая запись в прямой цитате на указанной странице после нормализации пробелов. Остальные изменения — точная пара состояния и значения после разбора.\n\n"+t+"\n")
    print(t)


if __name__=="__main__":
    if "--generate" in sys.argv:generate()
    score()
