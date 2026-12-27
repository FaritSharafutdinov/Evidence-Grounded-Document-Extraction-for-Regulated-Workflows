"""Synthetic owner label swaps. These statements are not chemical facts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis import m5_probes as m
from farit.src.analysis.m5_probes import old, json

DATA=Path("farit/data/exp25_mlx")
OUT=Path("farit/results/exp25_mlx")

def plan():
    values=sorted({r["value"] for r in m.plan() if r["exp"]==24})
    for i,v in enumerate(values):
        other=values[(i+1)%len(values)]
        for position in (0,1):
            for positive in (True,False):
                a,b=("Product","Ingredient") if positive else ("Ingredient","Product")
                lines=[f"{a} CAS: {v}",f"{b} CAS: {other}"]
                for rule in (0,1):
                    yield dict(value=v,other=other,position=position,positive=positive,rule=rule,
                               quote="\n".join(lines[::-1] if position else lines))

def main(mode):
    rows=list(plan())
    print(len(rows),flush=True)
    if mode=="plan":return
    DATA.mkdir(exist_ok=True)
    if mode=="generate":
        import mlx.core as mx
        mx.random.seed(0)
        backend=old.backends.MlxBackend(str(old.SNAP))
    for i,r in enumerate(rows):
        msgs=m.prompt("product_cas_number",r["value"],1,r["quote"],r["rule"])
        req=dict(model=old.MODEL,revision=old.REV,limit=200,temperature=0,thinking=False,messages=msgs)
        key=old.digest(json.dumps(req,sort_keys=True))
        path=DATA/(key+".json")
        if not path.exists():
            if mode!="generate":raise FileNotFoundError(path)
            g=backend.generate(msgs,max_tokens=200)
            old.save(path,dict(request=req,text=g.text,sha256=old.digest(g.text),seconds=g.usage.latency_s,
                               prompt_tokens=g.usage.prompt_tokens,completion_tokens=g.usage.completion_tokens))
        a=json.loads(path.read_text())
        assert a["request"]==req and old.digest(a["text"])==a["sha256"]
        r.update(key=key,yes=old.m._parse_bool_verdict(a["text"],"supported"))
        if i%50==0:print(i,flush=True)
    old.save(OUT/"rows.json",dict(split="dev",synthetic=True,rows=rows))

if __name__=="__main__":main(sys.argv[1])
