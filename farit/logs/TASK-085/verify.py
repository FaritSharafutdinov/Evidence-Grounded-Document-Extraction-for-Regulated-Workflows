"""Cross-check replay using independent legacy axes and direct JSON comparisons."""
from collections import Counter
import csv
import json
from pathlib import Path
F=Path("farit")
with open("data/manifest.csv") as f:dev={r["document"] for r in csv.DictReader(f) if r["split"]=="dev"}
assert len(dev)==20
result=json.loads((F/"results/exp19_m5_review/decisions.json").read_text())
ref=json.loads((F/"results/s4_slice_matrix_goldv13.json").read_text())
assert ref["configuration"]["split"]==result["split"]=="dev"
index={(r["method"],r["layer"],r["document"],r["field"]):r for r in ref["rows"] if r["document"] in dev}
for layer in ("native","ocr"):
    answers={}
    for m in ("M1","M5"):
        p=json.loads((F/f"data/predictions/s4_{m}_{layer}.json").read_text())
        assert p["configuration"]["split"]=="dev"
        answers[m]={(d["document"],f):a for d in p["documents"] if d["document"] in dev for f,a in d["fields"].items()}
    assert len(answers["M1"])==len(answers["M5"])==140
    calls=json.loads((F/f"data/predictions/s4_M5_{layer}.meta.json").read_text())
    assert calls["split"]=="dev"
    asked={(a["document"],a["label"]) for a in calls["calls"] if a["document"] in dev and not a["error"]}
    assert len(asked)==len(calls["calls"])==139
    cnt=Counter()
    for r in result["rows"]:
        if r["layer"]!=layer:continue
        k=(r["document"],r["field"])
        x,y=answers["M1"][k],answers["M5"][k]
        assert x==r["candidate"] and y==r["original_m5"]
        label="skipped" if k not in asked else "no" if y.get("rationale")=="M5: unsupported claim" else "yes"
        assert label==r["verdict"] and (label!="yes")==r["review_required"]
        if label=="no": assert y["state"]=="NOT_STATED" and x["state"]!="NOT_STATED"
        else: assert y==x
        cnt[label]+=1
        for m in answers:
            s=index[m,layer,*k]
            assert s["axes"]==r[m]["axes"] and s["joint_pass"]==r[m]["joint"] and s["answer_pass"]==r[m]["sv"]
            cnt[m,"sv"]+=s["answer_pass"]
            cnt[m,"joint"]+=s["joint_pass"]
        cnt[label,"sv"]+=r["M1"]["sv"]
        cnt[label,"joint"]+=r["M1"]["joint"]
        cnt[label,"support"]+=r["M1"]["support"]=="satisfied"
        cnt["lost"]+=r["M1"]["sv"] and not r["M5"]["sv"]
        cnt["gained"]+=r["M5"]["sv"] and not r["M1"]["sv"]
    print(layer,dict(cnt))
print("PASS")
for layer in ("native","ocr"):
    r=[x for x in result["rows"] if x["layer"]==layer]
    printed_errors=[x for x in r if not x["review_required"] and not x["M1"]["sv"] and x["M1"]["support"]=="satisfied"]
    gained=[x for x in r if not x["M1"]["sv"] and x["M5"]["sv"]]
    print(layer,"documents with review",len({x["document"] for x in r if x["review_required"]}),
          "support satisfied but SV wrong among automatic",len(printed_errors),
          "gain gold",Counter(index["M1",layer,x["document"],x["field"]]["kind"] for x in gained))
