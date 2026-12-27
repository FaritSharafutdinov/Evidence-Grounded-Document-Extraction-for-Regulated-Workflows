"""Exploratory EXP-23 follow-up on actual M1 names."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.cas_replay import read,base
from farit.src.analysis.report_ablation import table
from farit.src.analysis.prompt_ablation import save,docs
from sdsbench.schema import FieldPrediction

def norm(v):return ' '.join(v.casefold().split())

def main():
    dev=set(docs())
    idx={(r["doc"],r["layer"],r["arm"],r["field"]):r for r in read('exp17_mlx/dev','fields')}
    rows=[]
    for r in read("exp21_mlx/fields","rows"):
        if r["field"] not in ("product_name","supplier_name") or r["answer"][0]!="PRESENT":continue
        n,l,a,f=k=(r["doc"],r["layer"],r["arm"],r["field"])
        assert n in dev and idx[k]["sv"]==r["sv"]
        v=FieldPrediction.model_validate(idx[k]["converted"])
        match=bool(v.value and norm(v.value) and any(norm(v.value) in norm(e.text) for e in v.cited_spans))
        rows.append(dict(doc=n,layer=l,arm=a,field=f,value=v.value,sv=r["sv"],match=match,
                         yes=r["verdict"]=="yes",cited=bool(v.cited_spans)))
    save(base/"exp23_24_mlx/name_replay.json",dict(split="dev",rows=rows))
    data=[]
    for f in ["product_name","supplier_name","all"]:
        for arm in ["P0","P1","P2","all"]:
            g=[r for r in rows if f in (r["field"],"all") and arm in (r["arm"],"all")]
            def counts(group):return "%d / %d"%(sum(r['sv'] for r in group),sum(not r['sv'] for r in group))
            data.append([f,arm,counts(g),counts([r for r in g if r['yes']]),counts([r for r in g if r['match']]),counts([r for r in g if r['match'] and r['yes']])])
    t=table(["Field","Prompt","All","M5 Yes","Literal","Both"],data)
    print(t)
    (base/"exp23_24_mlx/name_replay.md").write_text("# Actual PRESENT names from EXP-17 · exploratory\n\nCells show accepted SV-correct / SV-wrong. Native and OCR pooled. The same SDS can appear under three prompts and two layers. Literal means a normalized substring of at least one cited span.\n\n"+t+"\n")
    for label in [True,False]:
        sample=[r for r in rows if r["yes"] and not r["match"] and r["sv"]==label]
        print(len(sample),sample[:1])

if __name__=="__main__":main()
