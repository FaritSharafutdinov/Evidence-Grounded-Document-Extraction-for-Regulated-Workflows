"""Secondary cross-model replication, using frozen local messages from 24 and 25."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis import prompt_ablation as old

MODEL="mlx-community/Qwen2.5-7B-Instruct-4bit"
REV="c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed"
SNAP=old.SNAP.parents[2]/"models--mlx-community--Qwen2.5-7B-Instruct-4bit"/"snapshots"/REV
DATA=Path("farit/data/exp26_mlx")
OUT=Path("farit/results/exp26_mlx")

def main(mode):
    rows=[]
    dev=set(old.docs())
    for folder in ("exp23_24_mlx","exp25_mlx"):
        obj=json.loads(Path("farit/results",folder,"rows.json").read_text())
        assert obj["split"]=="dev"
        if folder=="exp25_mlx":
            chosen=sorted({x["value"] for x in obj["rows"]})[::5]
            rows.extend((folder,x) for x in obj["rows"] if x["value"] in chosen)
        else:
            rows.extend((folder,x) for x in obj["rows"] if x["doc"] in dev and x["exp"]==24)
    assert len(rows)==296
    DATA.mkdir(exist_ok=True)
    if mode=="generate":
        import mlx.core as mx
        mx.random.seed(0)
        backend=old.backends.MlxBackend(str(SNAP))
    records=[]
    for i,(folder,r) in enumerate(rows):
        ref=json.loads(Path("farit/data",folder,r['key']+'.json').read_text())
        req=dict(ref['request'],model=MODEL,revision=REV)
        key=old.digest(json.dumps(req,sort_keys=True))
        path=DATA/(key+".json")
        if not path.exists():
            if mode!="generate":raise FileNotFoundError(path)
            g=backend.generate(req["messages"],max_tokens=200)
            old.save(path,dict(request=req,text=g.text,sha256=old.digest(g.text),seconds=g.usage.latency_s,
                               prompt_tokens=g.usage.prompt_tokens,completion_tokens=g.usage.completion_tokens))
        a=json.loads(path.read_text())
        assert a["request"]==req and old.digest(a["text"])==a["sha256"]
        records.append(dict(reference=r["key"],key=key,yes=old.m._parse_bool_verdict(a["text"],"supported")))
        if i%20==0:print("7B",i,flush=True)
    old.save(OUT/"rows.json",dict(split="dev",rows=records))

if __name__=="__main__":main(sys.argv[1])
