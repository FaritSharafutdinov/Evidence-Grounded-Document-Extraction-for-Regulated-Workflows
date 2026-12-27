"""Numerical README fragments after independent raw reconstruction."""
import json,sys
from pathlib import Path
from collections import Counter
import subprocess

def load(path):
    j=json.loads(Path("farit/results",path).read_bytes())
    assert j["split"]=="dev"
    return j["rows"]

def count(g,k="yes"):
    return f"{sum(x[k] is True for x in g)}/{len(g)}"

def swap_metrics(g,key):
    idx={(x["value"],x["position"],x["positive"]):x[key] for x in g}
    pairs={(v,p):(a,idx[v,p,False]) for (v,p,b),a in idx.items() if b}
    assert len(pairs)*2==len(g)
    correct={k for k,p in pairs.items() if p==(True,False)}
    return [f"{sum(p==i for v,p in correct)}/{len(pairs)//2}" for i in [0,1]]+[f"{len(correct)}/{len(pairs)}",f"{sum((v,1) in correct for v,p in correct if p==0)}/{len(pairs)//2}"]

def line(label,values):
    return "| "+" | ".join([label,*values])+" |"

def statements():
    rows=load("exp23_24_mlx/rows.json")
    real=load("exp23_24_mlx/real.json")
    names=load("exp23_24_mlx/name_replay.json")
    cas=[x for x in rows if x["exp"]==24]
    swap=load("exp25_mlx/rows.json")
    donor={x["reference"]:x["yes"] for x in load("exp26_mlx/rows.json")}
    for x in cas+swap:
        if x["key"] in donor:x['large']=donor[x['key']]
    out={n:[] for n in range(23,28)}
    for f,label in [('product_name','Product'),('supplier_name','Supplier')]:
        for pos,source in [(True,'same sheet'),(False,'other name')]:
            g=[r for r in rows if r["field"]==f and r["positive"]==pos]
            out[23].append(line(label+', '+source,[count(g),count(g,'contains')]))
    good=[x for x in names if x['sv']]
    out[23].append(f"Of {len(good)} SV-correct outputs, M5 accepted {sum(x['yes'] for x in good)}, substring matching retained {sum(x['match'] for x in good)}, and their intersection retained {sum(x['yes'] and x['match'] for x in good)}.")
    for c in [0,1]:
        for rule in [0,1]:
            label=['Span','Window'][c]+(' + ownership rule' if rule else '')
            g=[r for r in cas if r["context"]==c and r["rule"]==rule]
            for n,keys in [(24,["yes"]),(26,["yes","large"])]:
                out[n].append(line(label,[count([x for x in g if x['positive']==p],k) for p in (False,True) for k in keys]))
    kept=[x for x in real if x['page']]
    out[24].append(f"Adding page presence retained {len(kept)} including {sum(x['sv'] for x in kept)} correct.")
    for rule in [0,1]:
        label=['Original','Ownership'][rule]
        g=[r for r in swap if r['rule']==rule]
        out[25].append(line(label,swap_metrics(g,'yes')))
        h=[x for x in g if 'large' in x]
        out[26].append(line(label,[swap_metrics(h,k)[2] for k in ('yes','large')]))
    windows={(x["doc"],x["item"],x["rule"]):x["large"] for x in cas if x["context"] and not x["positive"]}
    flips=Counter((y,windows[n,i,1]) for (n,i,r),y in windows.items() if not r)
    out[26].append(f'On ingredient windows, {flips[True,False]} false Yes decisions changed to No and {flips[False,True]} changed from No to a false Yes.')
    for rule in [0,1]:
        h=[r for r in swap if r['rule']==rule and "large" in r]
        out[26].append(line(["Original","Ownership"][rule],swap_metrics(h,"large")))
    orders=load("exp27_orders/orders.json")
    for a in ["P0","P1","P2","bf16"]:
        group=[x for x in orders if x["layer"]=="native" and x["arm"]==a]
        kept=[x for x in group if x["kind"]!="missing"]
        held=[x for x in kept if x["kind"]!="both"]
        out[27].append(line("Frozen bf16" if a=="bf16" else a,
            list(map(str,[len(group),len(kept),len(kept)-len(held),len(held),sum(x["sv"] for x in held)]))))
    return out

if __name__=="__main__":
    for name in ['verify','verify_names','verify_transfer','verify_orders']:
        p=subprocess.run([sys.executable,'-B',f'farit/logs/TASK-097/{name}.py'],stdout=subprocess.DEVNULL)
        if p.returncode:sys.exit(name+" failed")
    print(json.dumps(statements()))
