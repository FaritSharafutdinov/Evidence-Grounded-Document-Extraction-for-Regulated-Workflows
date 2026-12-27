"""Descriptive concentration check on matched contexts, using archived chat messages."""
from pathlib import Path
import json
from collections import Counter
data=json.loads(Path("farit/results/exp23_24_mlx/rows.json").read_bytes())
assert data["split"]=="dev"
lookup={}
for p in Path("farit/data/exp26_mlx").glob("*.json"):
    r=json.loads(p.read_bytes())
    lookup[r["request"]["messages"][0]["content"]]=r["text"].strip()
rows=[x for x in data["rows"] if x["exp"]==24]
for x in rows:
    a=json.loads(Path("farit/data/exp23_24_mlx",x["key"]+".json").read_bytes())
    result=lookup[a["request"]["messages"][0]["content"]]
    assert result in ["Yes","No"]
    x["large"]=result=="Yes"
for c in [0,1]:
    for r in [0,1]:
        g=[x for x in rows if x["context"]==c and x["rule"]==r]
        for k in ["yes","large"]:
            neg=[x for x in g if not x["positive"]]
            docs=sorted({x["doc"] for x in neg})
            rates=[sum(x[k] for x in neg if x["doc"]==n)/sum(x["doc"]==n for x in neg) for n in docs]
            print(c,r,k,'accepted',sum(x[k] for x in neg),'macro',round(sum(rates)/len(rates),4),
                  'affected',sum(v>0 for v in rates),'controls',[x["doc"] for x in g if x["positive"] and x[k]])
