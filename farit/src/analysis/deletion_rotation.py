"""Exploratory test after sds_16 returned the mass marker on deletion."""
from pathlib import Path
import sys
import time
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import controlled_ablation as control
from farit.src.analysis.score_edits import get_field,MASS
from farit.src.analysis.document_edits import DATA,OUT,old,CASES,LAYERS,variants,original
from farit.src.analysis.report_ablation import table


def jobs():
    assert set(CASES)<=set(old.docs())
    for name in CASES:
        for layer in LAYERS:
            ref=original(name,layer,"P2")
            texts=variants(name,layer,ref["messages"][1]["content"])
            for edit in ("original","removed"):
                for arm,marker in zip(("P2","MASSB","MASSC"),control.MARKERS[MASS]):
                    sysmsg=control.inputs(name,layer)[arm][0]
                    msg=[sysmsg,dict(role="user",content=texts[edit])]
                    if edit=="original" and (arm=="P2" or name in control.PANEL):
                        base=old.DATA if arm=="P2" else control.DATA
                        path=base/f"{name[:-4]}_{layer}_{arm}.json"
                    else:
                        path=DATA/f"{name[:-4]}_{layer}_{arm}_{edit}.json"
                    yield name,layer,arm,edit,marker,msg,path


def generate():
    import mlx.core as mx
    engine=old.backends.MlxBackend(str(old.SNAP))
    engine._ensure_loaded()
    mx.random.seed(0)
    for name,layer,arm,edit,marker,msg,path in jobs():
        if path.exists():continue
        assert path.parent==DATA and arm!="P2"
        rendered=engine._apply_template(engine._tokenizer,msg)
        cfg=dict(model=old.MODEL,revision=old.REV,split="dev",document=name,layer=layer,arm=arm,
                 synthetic=edit=="removed",edit=edit,prompt_hash=old.digest(rendered),limit=3000,temperature=0,thinking=False)
        start=time.monotonic()
        print(path.name,flush=True)
        g=engine.generate(msg,max_tokens=3000)
        old.save(path,dict(config=cfg,messages=msg,text=g.text,sha256=old.digest(g.text),
                           input_tokens=g.usage.prompt_tokens,output_tokens=g.usage.completion_tokens,
                           seconds=round(time.monotonic()-start,3)))


def score():
    data=[]
    for n,l,a,e,marker,msg,path in jobs():
        r=json.loads(path.read_text())
        assert r["config"]["split"]=="dev" and r["messages"]==msg and r["sha256"]==old.digest(r["text"])
        assert marker not in msg[1]["content"] and marker in msg[0]["content"]
        raw,state,value,cite=get_field(r["text"],MASS)
        data.append(dict(doc=n,layer=l,arm=a,edit=e,marker=marker,raw=raw,state=state,value=value,
                         literal=value==marker,parsed=state is not None,reference=path.name))
    assert len(data)==36
    old.save(OUT/"deletion.json",data)
    rows=[]
    for n in CASES:
        for l in LAYERS:
            for e in ("original","removed"):
                cells=[r for r in data if (r["doc"],r["layer"],r["edit"])==(n,l,e)]
                rows.append([n[:6],l,e]+[r["value"] or r["state"] or "сбой" for r in cells]+[sum(r["literal"] for r in cells)])
    text=table(["SDS","Слой","Строка",*control.MARKERS[MASS],"Совпадений"],rows)
    (OUT/"deletion.md").write_text("# Масса с подсказкой и без строки · MLX 4-bit (dev)\n\nДополнительная проверка после обнаружения подстановки в sds_16. Синтетические числа не являются свойствами веществ. Заголовки столбцов — значения в примере. В ячейках — фактические ответы M1. Сравнение точное, включая единицы.\n\n"+text+"\n")
    print(text)


if __name__=="__main__":
    if "--generate" in sys.argv:generate()
    score()
