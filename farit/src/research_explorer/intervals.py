"""Offline EXP-16 companion. Run from repository root."""
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations

base = Path("farit/results/exp16_prior_m1")
docs = sorted(d.document for d in annotations.load_gold(split="dev"))
assert len(docs)==20
rows = []
for r in json.loads((base/"instances.json").read_text()):
    if r["document"] not in docs or r["method"]!="M1" or r["layer"]!="native":
        continue
    stage = (0 if r["agree"] else 1 if r["tied_modes"]>1 else
             3 if r["kind"]=="EXPLICIT" and r["gold"][0]=="PRESENT" else 2)
    result = 0 if r["sv"] else 1 if r["copies_prior"] else 2
    rows.append([docs.index(r["document"]),stage,result,r["field"],*[
        r[k][1] or r[k][0] for k in ("gold","prior","prediction")]])
rows.sort()
assert [sum(s>=i for d,s,*_ in rows) for i in range(4)]==[140,71,31,19]
# Same draws for both nested subsets. Keep the original LOO labels fixed.
weights = np.random.default_rng(16).multinomial(20,[.05]*20,100000)
stats = []
for stage in range(4):
    counts = np.zeros((20,3),int)
    for d,s,r,*_ in rows:
        if s>=stage:
            counts[d,r]+=1
    if stage>=2:
        assert counts.sum(0).tolist()==([14,14,3] if stage==2 else [12,7,0])
    a,b,c = (weights@counts).T.astype(float)
    with np.errstate(invalid="ignore"):
        accuracy = a/(a+b+c)
        share = b/(b+c)
    if stage==2:
        wide=accuracy
    def ci(x):
        return np.nanpercentile(100*x,[2.5,97.5]).round(1).tolist()
    stats.append([ci(accuracy),ci(share) if stage==2 else None])
    print(stage,stats[-1],sum(np.isnan(share)),sum(counts.sum(1)>0),sum(counts[:,1:].sum(1)>0))
delta=ci(accuracy-wide)
print(delta)
template=Path(__file__).with_name("intervals.html")
if "--check" in sys.argv:
    expected=template.read_text().replace("__DATA__",json.dumps([rows,stats,delta],ensure_ascii=False).replace("<",r"\u003c"))
    assert (base/"play.html").read_text()==expected, "Stale EXP-16 intervals"
elif template.exists():
    payload=json.dumps([rows,stats,delta],ensure_ascii=False).replace("<","\\u003c")
    (base/"play.html").write_text(template.read_text().replace("__DATA__",payload))
