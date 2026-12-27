"""EXP-20. Synthetic local text interventions, never modify PDFs or gold."""
import json
from pathlib import Path
import re
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import prompt_ablation as old

DATA=old.ROOT/"farit/data/exp20_mlx"
OUT=old.ROOT/"farit/results/exp20_mlx"
CASES={
    "sds_04.pdf":("102","137","811-97-2","923-48-5","08302","08303"),
    "sds_13.pdf":("39.95","83.17","7440-37-1","8351-46-2","19087-5283","19087-5284"),
    "sds_16.pdf":("60.08","74.36","14808-60-7","25919-71-8","30-Aug-2010","31-Aug-2010"),
}
ARMS=("P0","P2")
LAYERS=("native","ocr")


def variants(name,layer,user):
    mass,other,cas,repl,meta,alternate=CASES[name]
    lines=user.split("\n")
    pos,=[i for i,line in enumerate(lines) if "molecular weight" in line.lower() and mass in line]
    assert user.count(mass)==1 and other not in user and repl not in user and meta in user
    assert lines.count("=== PAGE 1 ===")==1
    changed=user.replace(mass,other)
    remaining=lines[:pos]+lines[pos+1:]
    relocated=remaining.copy()
    relocated.insert(lines.index("=== PAGE 1 ===")+1,lines[pos])
    moved="\n".join(relocated)
    assert sorted(moved.split("\n"))==sorted(lines)
    edits=dict(original=user,value=changed,position=moved,both=moved.replace(mass,other),
               removed="\n".join(remaining),unrelated=user.replace(meta,alternate,1))
    if cas in user:
        edits["cas"]=user.replace(cas,repl)
    else:
        assert (name,layer)==("sds_13.pdf","ocr")
    return edits


def original(name,layer,arm):
    row=json.loads((old.DATA/f"{name[:-4]}_{layer}_{arm}.json").read_text())
    c=row["config"]
    assert c["split"]=="dev" and c["revision"]==old.REV and c["arm"]==arm
    assert row["messages"]==old.requests(name,layer)[arm] and old.digest(row["text"])==row["sha256"]
    return row


def plan():
    assert set(CASES)<=set(old.docs())
    for i,name in enumerate(CASES):
        for j,layer in enumerate(LAYERS):
            for k,arm in enumerate(ARMS):
                ref=original(name,layer,arm)
                edits=variants(name,layer,ref["messages"][1]["content"])
                order=list(edits)[1:]
                if (i+j+k)%2:order.reverse()
                for edit in order:
                    yield name,layer,arm,edit,[ref["messages"][0],dict(role="user",content=edits[edit])]


def main():
    import mlx.core as mx
    jobs=list(plan())
    assert len(jobs)==70
    engine=old.backends.MlxBackend(str(old.SNAP))
    engine._ensure_loaded()
    mx.random.seed(0)
    DATA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    old.save(OUT/"interventions.json",dict(split="dev",synthetic=True,labels=["mass","edited_mass","cas","edited_cas","metadata","edited_metadata"],cases=CASES))
    for n,(name,layer,arm,edit,msg) in enumerate(jobs,1):
        p=DATA/f"{name[:-4]}_{layer}_{arm}_{edit}.json"
        rendered=engine._apply_template(engine._tokenizer,msg)
        cfg=dict(model=old.MODEL,revision=old.REV,split="dev",document=name,layer=layer,arm=arm,
                 synthetic=True,edit=edit,prompt_hash=old.digest(rendered),limit=3000,temperature=0,thinking=False)
        if p.exists():
            row=json.loads(p.read_text())
            assert row["config"]==cfg and row["messages"]==msg and row["sha256"]==old.digest(row["text"])
            continue
        print(n,p.name,flush=True)
        start=time.monotonic()
        gen=engine.generate(msg,max_tokens=3000)
        old.save(p,dict(config=cfg,messages=msg,text=gen.text,sha256=old.digest(gen.text),
                        input_tokens=gen.usage.prompt_tokens,output_tokens=gen.usage.completion_tokens,
                        seconds=round(time.monotonic()-start,3)))


if __name__=="__main__":
    main()
