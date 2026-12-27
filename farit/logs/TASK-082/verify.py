"""Independent audit from raw dev labels, frozen answers and previous axis export."""
from pathlib import Path
import sys,json
from collections import Counter
import statistics
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations
from sdsbench.evaluator import FIELD_SPECS, values_equal
from sdsbench.schema import PredictionSet

base=Path("farit/results/exp16_prior_m1")
read=lambda p: json.loads(p.read_text())
gold=annotations.load_gold(split="dev")
g={(d.document,f):v for d in gold for f,v in d.fields.items()}
dev={d.document for d in gold}
assert len(g)==140 and len(dev)==20
def ans(v):
    return [v.state.value,(v.value or "").lower().strip() or None] if v else [None,None]

frozen=read(base.parent/"s4_slice_matrix_goldv13.json")
assert frozen["configuration"]["split"]=="dev"
ref={(r["method"],r["layer"],r["document"],r["field"]):r for r in frozen["rows"] if r["document"] in dev}
assert len(ref)==1680
data=read(base/"instances.json")
idx={(r["method"],r["layer"],r["document"],r["field"]):r for r in data}
assert len(idx)==len(data)==1960
for l in ("native","ocr"):
    ps={}
    for i in range(1,7):
        a=PredictionSet.load(Path(f"farit/data/predictions/s4_M{i}_{l}.json"))
        assert a.split=="dev" and set(a.document_names)==dev
        ps[f"M{i}"]=a.by_document()
    counts=Counter()
    for (doc,field),v in g.items():
        others=[g[d,field] for d in sorted(dev-{doc})]
        modes=statistics.multimode(tuple(ans(x)) for x in others)
        mode=list(modes[0])
        prior=next(x for x in others if ans(x)==mode)
        spec=FIELD_SPECS[field]
        for method in ["LOO",*ps]:
            key=(method,l,doc,field)
            row=idx[key]
            p=prior if method=="LOO" else ps[method][doc].fields.get(field)
            ok=p is not None and p.state==v.state and (not p.value if not v.value else bool(p.value) and any(
                values_equal(p.value,x,spec.value_kind,spec.numeric_tolerance) for x in v.all_values))
            assert row["prior"]==mode and row["tied_modes"]==len(modes)
            assert row["gold"]==ans(v) and row["prediction"]==ans(p)
            assert row["sv"]==ok and row["exact"]==(ans(v)==ans(p))
            assert row["copies_prior"]==(ans(p)==mode) and row["agree"]==(mode==ans(v))
            if method!="LOO":
                assert row["axes"]==ref[key]["axes"] and row["joint"]==ref[key]["joint_pass"]
            else:
                assert not row["joint"] and not row["support"]
            if method=="M1" and ans(v)!=mode and len(modes)==1:
                counts["conflict"]+=1
                counts["correct"]+=ok
                counts["mode"]+=ans(p)==mode
                counts["other errors"]+=not ok and ans(p)!=mode
    print(l,dict(counts))
    for doc in sorted(dev & {"sds_04.pdf","sds_13.pdf","sds_16.pdf"}):
        p=ps["M1"][doc]
        print(doc,p.fields["substance_or_mixture"].value, [x.cas_number for x in p.ingredients.items],
              [(x,p.fields[x].state.value,idx["M1",l,doc,x]["joint"]) for x in ("product_cas_number","chemical_formula","molecular_weight")])
for s in read(base/"summary.json"):
    group=s["group"]
    def keep(x):
        if group=="all":return True
        if group=="inference":return x["kind"] in {"ONTOLOGY","COMPOSITION_IMPLIED"}
        if group=="tie":return x["tied_modes"]!=1
        if group=="printed_conflict":return x["tied_modes"]==1 and not x["agree"] and x["kind"]=="EXPLICIT" and x["gold"][0]=="PRESENT"
        if group=="explicit_conflict":return x["tied_modes"]==1 and not x["agree"] and x["kind"]=="EXPLICIT"
        if group=="unique_disagree":return x["tied_modes"]==1 and not x["agree"]
        if group in ("agree","disagree"):return x["agree"]==(group=="agree")
        if group.endswith("/disagree"):return not x["agree"] and group.startswith(x["field"]+"/")
        return group in (x["field"],x["kind"])
    r=[x for x in data if x["method"]==s["method"] and x["layer"]==s["layer"] and keep(x)]
    assert len(r)==s["n"]
    for k in ("exact","sv","joint","copies_prior","evidence"):
        assert s[k]==sum(x[k] for x in r)
    ev=[x for x in r if x["evidence"]]
    assert sum(x["joint"] for x in ev)==s["joint_ev"]
    assert sum(x["axes"]["support"]=="satisfied" for x in ev)==s["support"]
    assert sum(all(x["axes"][a]=="satisfied" for a in ["page","span","bbox"]) for x in ev)==s["localized"]
print("PASS: prior, raw answers, legacy axes, all aggregate cells")
errors=[]
for layer in ("native","ocr"):
    # Select from previous axis export and independently reconstructed modes.
    subset=[]
    for (m,l,d,f),v in ref.items():
        if m!="M1" or l!=layer or v["kind"]!="EXPLICIT" or v["gold_state"]!="PRESENT":
            continue
        modes=statistics.multimode(tuple(ans(g[o,f])) for o in dev-{d})
        if len(modes)==1 and list(modes[0])!=ans(g[d,f]):
            subset.append((d,f,v,modes[0]))
    assert len(subset)==19 and len({d for d,f,v,a in subset})==12
    missed={(d,f,a) for d,f,v,a in subset if not v["answer_pass"]}
    assert len(missed)==7
    for d,f,a in missed:
        x=ref["M1",layer,d,f]
        assert (x["predicted_state"],(x["predicted_value"] or "").strip().lower() or None)==a
    errors.append(missed)
assert errors[0]==errors[1]
print("PASS: same seven evaluator errors matching the mode on 19 explicit PRESENT conflicts, both layers")
