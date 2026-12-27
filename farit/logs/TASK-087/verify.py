"""Recompute M5 decisions directly from request archive and EXP-17 fields."""
import json
from pathlib import Path
import sys
import hashlib
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations
from sdsbench.evaluator import evaluate_instance
from sdsbench.schema import FieldPrediction
from farit.src.analysis.m5_after_prompts import OUT,DATA,old

gold={d.document:d for d in annotations.load_gold(split="dev")}
prior=json.loads((old.OUT/"dev.json").read_text())
report=json.loads((OUT/"fields.json").read_text())
assert prior["split"]==report["split"]=="dev"
index={(x["doc"],x["field"],x["layer"],x["arm"]):x for x in prior["fields"]}
assert len(index)==len(report["rows"])==840
stats={}
keys=set()
markers=[]
for x in report["rows"]:
    k=(x["doc"],x["field"],x["layer"],x["arm"])
    ref=index.pop(k)
    n,f,l,a=k
    assert n in gold
    c=stats.setdefault((l,a),Counter())
    p=FieldPrediction.model_validate(ref["converted"]) if ref["converted"] else None
    original=p
    auto=False
    if p and p.cited_spans and p.state.value!="NOT_STATED":
        key=x["request"]
        keys.add(key)
        cache=json.loads((DATA/(key+".json")).read_text())
        req=cache["request"]
        assert old.digest(json.dumps(req,sort_keys=True))==key and cache["sha256"]==old.digest(cache["text"])
        assert req["revision"]==old.REV and req["limit"]==200
        content=req["messages"][0]["content"]
        assert f'field "{f}"' in content and f'- state: {p.state.value}' in content
        assert "- value: "+(p.value if p.value is not None else "null") in content
        for span in p.cited_spans:
            assert f"page {span.page}: "+json.dumps(span.text,ensure_ascii=False) in content
        verdict=cache["text"].lower().strip()
        assert verdict in ("yes","no")
        auto=verdict=="yes" and all(s.text.strip() for s in p.cited_spans)
        if verdict=="no":
            original=FieldPrediction(state="NOT_STATED")
    else:
        assert x["request"] is None
        verdict="skipped"
    assert x["review"]!=auto and x["verdict"]==verdict
    original_score=evaluate_instance(gold[n],f,gold[n].fields[f],original,layer=l)
    assert x["original_sv"]==original_score.conjunction_of(("state","value"))
    assert x["original_joint"]==original_score.joint_correct
    assert (ref["sv"],ref["joint"])==(x["sv"],x["joint"])
    assert x["marker"]==bool(p and p.value in old.EXAMPLES)
    if x["marker"]:
        c["marker "+verdict]+=1
        markers.append((n,l,f,x["answer"][1],verdict))
    c[verdict]+=1
    c["M1 SV"]+=x["sv"]
    c["M5 SV"]+=x["original_sv"]
    c["SV auto"]+=x["sv"] and auto
    c["joint auto"]+=x["joint"] and auto
    c["held correct"]+=x["sv"] and not auto
    c["lost"]+=x["sv"] and not x["original_sv"]
    c["gained"]+=not x["sv"] and x["original_sv"]
print(len(keys),"distinct",sum(s["yes"]+s["no"] for s in stats.values()),"calls with reuse")
for k,v in sorted(stats.items()):print(k,dict(v))
print("marker fields",len(markers))
for t in markers:print(t)
print("PASS")
from sdsbench import textlayer
j=json.loads((OUT/"page_check.json").read_text())
assert j["split"]=="dev"
groups={}
def normalize(s):
    return textlayer.normalize_for_search(s)[0]
for r in j["rows"]:
    assert r["doc"] in gold
    t=textlayer.load(r["doc"],r["layer"])
    ok=bool(r["spans"])
    for span in r["spans"]:
        page=t.page(span["page"])
        q=normalize(span["text"])
        ok=ok and bool(q and page and any(q in normalize(x) for x in [page.text,page.row_text]))
    assert r["found"]==ok
    s=groups.setdefault((r["arm"],r["layer"]),Counter())
    s["n"]+=1
    s["pass"]+=ok
    s["filtered SV"]+=r["sv"] and not ok
    s["filtered Joint"]+=r["joint"] and not ok
    s["retained marker"]+=r["marker"] and ok
    if r["marker"]:
        assert not ok and all("987.65" not in p.row_text for p in t.pages)
for k,v in sorted(groups.items()):print(k,dict(v))
print("PASS: normalized citation presence, severity and marker")
all_pass={}
for x in report["rows"]:
    if not x["review"]:
        k=x["doc"],x["field"],x["layer"],x["arm"]
        all_pass[k]=(x["sv"],x["joint"])
claims={(x["doc"],x["field"],x["layer"],x["arm"]):x["converted"] for x in prior["fields"]}
canonical=json.loads((OUT.parent/"exp19_m5_review/decisions.json").read_text())
assert canonical["split"]=="dev"
for x in canonical["rows"]:
    assert x["document"] in gold
    if not x["review_required"]:
        k=x["document"],x["field"],x["layer"],"bf16"
        all_pass[k]=(x["M1"]["sv"],x["M1"]["joint"])
        claims[k]=x["candidate"]
for r in j["rows"]:
    k=r["doc"],r["field"],r["layer"],r["arm"]
    assert all_pass.pop(k)==(r["sv"],r["joint"])
    p=FieldPrediction.model_validate(claims[k])
    assert [dict(page=s.page,text=s.text) for s in p.cited_spans]==r["spans"]
assert not all_pass
print("PASS: one-to-one coverage of all automatic decisions, candidate citations unchanged")
for r in j["rows"]:
    key=r["doc"],r["field"],r["layer"],r["arm"]
    d=gold[r["doc"]]
    result=evaluate_instance(d,r["field"],d.fields[r["field"]],FieldPrediction.model_validate(claims[key]),layer=r["layer"])
    assert result.joint_correct==r["joint"] and result.conjunction_of(("state","value"))==r["sv"]
print("PASS: rescored SV and joint on automatic candidates")
verdicts=Counter(t[-1] for t in markers)
print("marker totals",len(markers),verdicts["no"],verdicts["yes"],verdicts["skipped"])
