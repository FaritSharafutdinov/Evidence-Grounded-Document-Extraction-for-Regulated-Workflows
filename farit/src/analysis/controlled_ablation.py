"""EXP-18. Fixed dev-only M1 prompt interventions, no remote access."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import prompt_ablation as old

DATA=old.ROOT/"farit/data/exp18_mlx"
OUT=old.ROOT/"farit/results/exp18_mlx"
PANEL=("sds_03.pdf","sds_04.pdf","sds_08.pdf","sds_16.pdf")
LAYERS=("native","ocr")
MARKERS=dict(zip(old.IDS,zip(old.EXAMPLES,("73918-26-4","Xy7Z","654.32 g/mol"),
                             ("58264-37-9","Xy5Z","321.98 g/mol"))))
PREFIX=dict(zip(old.IDS,("CAS","FORMULA","MASS")))
CONTROL=("P0","P3","P4","P5")


def formats():
    orig=old.formats()
    base=orig["P0"]
    assert base.count('"MIXTURE"')==1 and base.count('"NOT_APPLICABLE"')==3
    schema=old.m.llm.LlmOutput.model_json_schema()
    schema["properties"]["substance_or_mixture"]={
        "$ref":"#/$defs/LlmField",
        "description":"When PRESENT the value must be one of SUBSTANCE, MIXTURE, ARTICLE."}
    result=dict(P0=base,P2=orig["P2"],
                P3="Return ONLY a JSON object conforming to this schema. Use the document for values. No markdown or prose.\n"+json.dumps(schema,separators=(",",":")),
                P4=base.replace('"MIXTURE"','"SUBSTANCE"'),
                P5=base.replace('"NOT_APPLICABLE"','"NOT_STATED"'),
                REPEAT=orig["P2"])
    for field,(a,b,c) in MARKERS.items():
        assert orig["P2"].count(a)==1
        for label,value in zip(("B","C"),(b,c)):
            result[PREFIX[field]+label]=orig["P2"].replace(a,value)
    return result


def trials(doc):
    arms=["CASB","CASC"]
    if doc in PANEL:
        arms+=["FORMULAB","FORMULAC","MASSB","MASSC"]
    if doc in PANEL[:2]:
        arms.append("REPEAT")
    return arms+["P3","P4","P5"]


def inputs(doc,layer):
    system,user=old.m.llm.build_messages(doc,old.m.textlayer.load(doc,layer),"rows")
    assert all(value not in user for markers in MARKERS.values() for value in markers)
    return {a:[dict(role="system",content=system+"\n\n"+fmt),dict(role="user",content=user)]
            for a,fmt in formats().items()}


def load(doc,layer,arm):
    base=old.DATA if arm in ("P0","P2") else DATA
    row=json.loads((base/f"{doc[:-4]}_{layer}_{arm}.json").read_text())
    c=row["config"]
    assert (c["model"],c["revision"],c["split"],c["document"],c["layer"],c["arm"])==(
        old.MODEL,old.REV,"dev",doc,layer,arm)
    assert c["temperature"]==0 and not c["thinking"] and c["limit"]==3000
    assert row["sha256"]==old.digest(row["text"])
    return row


def plan(names):
    order=list(PANEL)+[n for n in names if n not in PANEL]
    for phase in ("markers","controls"):
        for i,name in enumerate(order):
            for j,layer in enumerate(LAYERS):
                arms=[a for a in trials(name) if (a in CONTROL)==(phase=="controls")]
                if phase=="markers":
                    if (i+j)%2:
                        arms=list(reversed(arms[:2]))+list(reversed(arms[2:]))
                else:
                    k=(i+j)%3
                    arms=arms[k:]+arms[:k]
                for arm in arms:
                    yield name,layer,arm


def main():
    import mlx.core as mx
    DATA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    jobs=list(plan(old.docs()))
    assert len(jobs)==len(set(jobs))==236
    old.save(OUT/"formats.json",formats())
    old.save(OUT/"plan.json",jobs)
    engine=old.backends.MlxBackend(str(old.SNAP))
    engine._ensure_loaded()
    mx.random.seed(0)
    tok=engine._tokenizer
    prompts={}
    for name in old.docs():
        for layer in LAYERS:
            req=inputs(name,layer)
            prompts[name,layer]=req
            for arm in ("P0","P2"):
                base=load(name,layer,arm)
                assert base["messages"]==req[arm]
                assert base["config"]["prompt_hash"]==old.digest(engine._apply_template(tok,req[arm]))
    for n,(name,layer,arm) in enumerate(jobs,1):
        p=DATA/f"{name[:-4]}_{layer}_{arm}.json"
        msg=prompts[name,layer][arm]
        rendered=engine._apply_template(tok,msg)
        cfg=dict(model=old.MODEL,revision=old.REV,split="dev",document=name,layer=layer,arm=arm,
                 prompt_hash=old.digest(rendered),limit=3000,temperature=0,thinking=False)
        if p.exists():
            row=load(name,layer,arm)
            assert row["config"]==cfg and row["messages"]==msg
            continue
        if arm not in CONTROL:
            assert len(tok.encode(rendered,add_special_tokens=False))==load(name,layer,"P2")["input_tokens"]
        start=time.monotonic()
        print(n,p.name,flush=True)
        gen=engine.generate(msg,max_tokens=3000)
        old.save(p,dict(config=cfg,messages=msg,text=gen.text,sha256=old.digest(gen.text),
                        input_tokens=gen.usage.prompt_tokens,output_tokens=gen.usage.completion_tokens,
                        seconds=round(time.monotonic()-start,3)))


if __name__=="__main__":
    main()
