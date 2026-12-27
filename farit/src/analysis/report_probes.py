"""Build compact audit tables for the M5 owner series."""
from pathlib import Path
import sys,json
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.report_ablation import table
from farit.src.analysis.prompt_ablation import docs

out=Path('farit/results')
def load(p):
    data=json.loads((out/p).read_text())
    assert data["split"]=="dev"
    return data["rows"]
def fraction(group,k):
    return f"{sum(x[k] is True for x in group)}/{len(group)}"
def pair_table(rows,key):
    result=[]
    for rule in (0,1):
        for pos in (0,1):
            g=[r for r in rows if r["rule"]==rule and r["position"]==pos and key in r]
            a={(r["value"],r["positive"]):r[key] for r in g}
            counts=Counter((y,a[v,False]) for (v,b),y in a.items() if b)
            result.append([key,rule,1+pos,*[counts[t] for t in [(True,False),(True,True),(False,False),(False,True)]],sum(n for t,n in counts.items() if None in t)])
    return result
def main():
    rows=load("exp23_24_mlx/rows.json")
    dev=set(docs())
    assert all(r["doc"] in dev for r in rows)
    real=load("exp23_24_mlx/real.json")
    cas=[x for x in rows if x["exp"]==24]
    names=[x for x in rows if x["exp"]==23]
    stats=[]
    for f in ["product_name","supplier_name"]:
        for same in [True,False]:
            g=[x for x in names if x["field"]==f and x["positive"]==same]
            stats.append([f,same,fraction(g,"yes"),fraction(g,"contains"),*[sum(x["yes"] and x["doc"] in x["pages"][l] for x in g) for l in ("native","ocr")]])
    txt="# EXP-23 · gold name cross-product\n\n"+table(["Field","Same sheet","Yes","Value in quote","Yes + native","Yes + OCR"],stats)
    txt+="\n\nPage check uses the sheet supplying the quote. For a different test, reassign each intact answer and quote to every other dev sheet. No new model requests.\n\n"
    pos=[x for x in names if x["positive"]]
    txt+=table(["Layer","Reassigned","Yes","Yes + page"],[[l,len(pos)*19,sum(x["yes"] for x in pos)*19,sum(len(set(x["pages"][l])-{x["doc"]}) for x in pos if x["yes"])] for l in ["native","ocr"]])
    txt+="\n\n## Disagreements with intended labels\n\n"+table(["Field","Quote source","Claim source","Yes"],[[x["field"],x["doc"],x["donor"],x["yes"]] for x in names if x["yes"]!=x["positive"]])
    (out/"exp23_24_mlx/names.md").write_text(txt+"\n")
    stats=[]
    for c in [0,1]:
        for rule in [0,1]:
            g=[x for x in cas if x["context"]==c and x["rule"]==rule]
            bad=[x for x in g if not x["positive"]]
            stats.append([c,rule,fraction(bad,"yes"),len({x["doc"] for x in bad if x["yes"]}),fraction([x for x in g if x["positive"]],"yes"),sum(x["yes"] and x["native"] for x in bad)])
    txt="# EXP-24 · native CAS spans and windows\n\nContext 0 = annotated span, 1 = up to five visual rows. Rule 1 adds explicit ownership wording.\n\n"+table(["Context","Rule","False Yes","Mixtures affected","True Yes","False Yes + native"],stats)
    txt+="\n\n## EXP-17 PRESENT product CAS replay · repeated observations\n\n"
    tmp=[]
    for arm in ["P0","P1","P2","all"]:
        for layer in ["native","ocr","both"]:
            g=[x for x in real if arm in ("all",x["arm"]) and layer in ("both",x["layer"])]
            for stage in ["all","released","page"]:
                a=[x for x in g if stage=="all" or x[stage]]
                tmp.append([arm,layer,stage,len(a),sum(x["sv"] for x in a),sum(x["component"] for x in a)])
    txt+=table(["Arm","Layer","Stage","N","Correct SV","Wrong, equals ingredient"],tmp)
    txt+="\n\n## By sheet · false claims accepted\n\n"+table(["Document","Span","Span + rule","Window","Window + rule"],[[d,*[fraction([x for x in cas if (x["doc"],x["context"],x["rule"])==(d,c,r)],"yes") for c in (0,1) for r in (0,1)]] for d in sorted({x["doc"] for x in cas if not x["positive"]})])
    (out/"exp23_24_mlx/cas.md").write_text(txt+"\n")
    if "--names" in sys.argv:return
    swap=load("exp25_mlx/rows.json")
    heads=["Model","Rule","Claim row","Correct pair","Both Yes","Both No","Reversed","Unparsed"]
    (out/"exp25_mlx/pairs.md").write_text("# EXP-25 · explicit label swap\n\n2B = Qwen3.5-2B MLX 4-bit. Rule 1 adds the ownership wording. Correct pair requires Yes on product and No on ingredient.\n\n"+table(heads,pair_table(swap,"yes")).replace("|yes|","|2B|")+"\n")
    if "--swap" in sys.argv:return
    large={x["reference"]:x["yes"] for x in load("exp26_mlx/rows.json")}
    for x in cas+swap:
        if x["key"] in large:
            x["7B"]=large[x["key"]]
            x["2B"]=x["yes"]
    stats=[]
    for c in [0,1]:
        for rule in [0,1]:
            g=[x for x in cas if x["context"]==c and x["rule"]==rule]
            stats.append([c,rule,*[fraction([x for x in g if x["positive"]==pos],key) for pos in [False,True] for key in ["2B","7B"]]])
    (out/"exp26_mlx/transfer.md").write_text("# EXP-26 · matched 2B and 7B comparison\n\n"+table(["Context","Rule","False Yes 2B","False Yes 7B","True Yes 2B","True Yes 7B"],stats)+"\n\n## Same 11 synthetic IDs\n\n"+table(heads,pair_table(swap,"2B")+pair_table(swap,"7B"))+"\n")
if __name__=="__main__":main()
