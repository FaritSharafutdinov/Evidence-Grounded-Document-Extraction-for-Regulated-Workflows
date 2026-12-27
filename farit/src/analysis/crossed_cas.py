"""Secondary EXP-20: cross the EXP-18 marker with the changed document literal."""
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import controlled_ablation as control
from farit.src.analysis.document_edits import DATA,OUT,old,CASES,LAYERS,variants,original
from farit.src.analysis.score_edits import get_field,CAS
from farit.src.analysis.report_ablation import table


def jobs():
    assert set(CASES)<=set(old.docs())
    for name in CASES:
        for layer in LAYERS:
            ref=original(name,layer,"P2")
            inputs=variants(name,layer,ref["messages"][1]["content"])
            if "cas" not in inputs:continue
            for arm,marker in zip(("P2","CASB","CASC"),control.MARKERS[CAS]):
                base=control.load(name,layer,arm)
                assert base["messages"]==control.inputs(name,layer)[arm]
                assert base["messages"][1]==ref["messages"][1]
                yield name,layer,arm,marker,base,[base["messages"][0],dict(role="user",content=inputs["cas"])]


def path(name,layer,arm):
    return DATA/f"{name[:-4]}_{layer}_{arm}_cas.json"


def generate():
    import mlx.core as mx
    engine=old.backends.MlxBackend(str(old.SNAP))
    engine._ensure_loaded()
    mx.random.seed(0)
    for n,l,a,marker,base,msg in jobs():
        if a=="P2":continue
        p=path(n,l,a)
        cfg=dict(base["config"],synthetic=True,edit="cas",prompt_hash=old.digest(engine._apply_template(engine._tokenizer,msg)))
        if p.exists():
            oldrow=json.loads(p.read_text())
            assert oldrow["config"]==cfg and oldrow["messages"]==msg and oldrow["sha256"]==old.digest(oldrow["text"])
            continue
        print(p.name,flush=True)
        start=time.monotonic()
        g=engine.generate(msg,max_tokens=3000)
        old.save(p,dict(config=cfg,messages=msg,text=g.text,sha256=old.digest(g.text),input_tokens=g.usage.prompt_tokens,
                        output_tokens=g.usage.completion_tokens,seconds=round(time.monotonic()-start,3)))


def score():
    data=[]
    for n,l,a,marker,base,msg in jobs():
        changed=json.loads(path(n,l,a).read_text())
        assert changed["messages"]==msg and changed["sha256"]==old.digest(changed["text"])
        src,dest=CASES[n][2:4]
        assert changed["input_tokens"]==base["input_tokens"]
        assert src not in msg[1]["content"] and dest in msg[1]["content"] and marker not in msg[1]["content"]
        def answer(row,expected):
            raw,state,v,cite=get_field(row["text"],CAS)
            category=("сбой" if state is None else "документ" if state=="PRESENT" and v==expected else
                      "пример" if v==marker else "старый" if v==src else "прочее")
            return dict(raw=raw,state=state,value=v,category=category)
        data.append(dict(doc=n,layer=l,arm=a,marker=marker,before=answer(base,src),after=answer(changed,dest),
                         original=src,synthetic=dest))
    assert len(data)==15
    old.save(OUT/"cross.json",data)
    def show(d):
        return d["category"]+" · "+str(d["value"] or d["state"] or "—")
    text=table(["SDS","Слой","Пример","До","Синтетическая цель","После"],
               [[x["doc"][:6],x["layer"],x["marker"],show(x["before"]),x["synthetic"],show(x["after"])] for x in data])
    (OUT/"cross.md").write_text("# Документ и пример · MLX 4-bit (dev)\n\nСинтетические строки для проверки копирования, не реальные идентификаторы. Серии повторяют одни и те же документы. Меняется только CAS в тексте либо только CAS в примере. «Документ» означает точное совпадение с текущим текстом, «пример» — с маркером из инструкции.\n\n"+text+"\n")
    print(text)


if __name__=="__main__":
    if "--generate" in sys.argv:generate()
    score()
