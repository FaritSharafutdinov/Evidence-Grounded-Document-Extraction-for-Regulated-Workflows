"""Re-match transfer by full request, independently of generated reference joins."""
from verify import read,load,sha,Path,Counter,json
base=Path("farit/results")
cas=load(base/"exp23_24_mlx/rows.json")
swap=load(base/"exp25_mlx/rows.json")
chosen=set(sorted({r["value"] for r in cas if r["exp"]==24})[0:51:5])
assert len(chosen)==11
large=load(base/"exp26_mlx/rows.json")
match={r["reference"]:r for r in large}
assert len(large)==len(match)==296
cost=[]
for group,folder in [(cas,"exp23_24_mlx"),(swap,"exp25_mlx")]:
    for r in group:
        if r.get("exp")==23 or (group is swap and r["value"] not in chosen):continue
        row=match.pop(r["key"])
        ref=read(Path("farit/data",folder,r["key"]+".json"))
        obj=read(Path("farit/data/exp26_mlx",row["key"]+".json"))
        req=obj["request"]
        assert req==dict(ref["request"],model="mlx-community/Qwen2.5-7B-Instruct-4bit",revision="c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed")
        assert sha(json.dumps(req,sort_keys=True))==row["key"] and sha(obj["text"])==obj["sha256"]
        assert obj["text"].lower().strip() in ["yes","no"]
        r["large"]=obj["text"].lower().strip()=="yes"
        assert r["large"]==row["yes"]
        cost.append(obj)
assert not match
print("unique",len({x["key"] for x in large}),"time and tokens",*[round(sum(x[k] for x in cost),2) for k in ("seconds","prompt_tokens","completion_tokens")])
for c in [0,1]:
    for rule in [0,1]:
        for pos in [False,True]:
            g=[x for x in cas if x["exp"]==24 and (x["context"],x["rule"],x["positive"])==(c,rule,pos)]
            print(c,rule,pos,"accepted",sum(x["large"] for x in g),Counter((x["yes"],x["large"]) for x in g))
for model in ["yes","large"]:
    for rule in [0,1]:
        idx={(x["value"],x["position"],x["positive"]):x[model] for x in swap if x["value"] in chosen and x["rule"]==rule}
        pairs={(v,p):(idx[v,p,True],idx[v,p,False]) for v in chosen for p in (0,1)}
        print(model,rule,Counter(pairs.values()),"both orders",sum(pairs[v,0]==pairs[v,1]==(True,False) for v in chosen))
print("PASS paired 7B transfer")
windows = {(x["doc"],x["item"],x["rule"]):x for x in cas
           if x["exp"]==24 and x["context"] and not x["positive"]}
changes = [(x,windows[n,i,1]) for (n,i,r),x in windows.items() if not r]
print("7B false claim window transitions",Counter((a["large"],b["large"]) for a,b in changes))
print("7B new false Yes",[(a["doc"],a["value"]) for a,b in changes if not a["large"] and b["large"]])
