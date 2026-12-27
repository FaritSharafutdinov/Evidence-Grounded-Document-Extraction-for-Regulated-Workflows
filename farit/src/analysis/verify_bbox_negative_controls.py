"""Independent arithmetic, source binding and canonical evaluator replay."""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from sdsbench import annotations, evaluator, textlayer  # noqa: E402
from sdsbench.schema import PredictionSet  # noqa: E402

RESULT = ROOT/"farit/results/bbox_negative_controls_20261105.json"
LOG = ROOT/"farit/logs/TASK-042/verification.json"


def area(box):
    return max(0,box[2]-box[0])*max(0,box[3]-box[1]) if box else 0


def metrics(box,ref):
    if not box or not ref:
        return 0,0
    intersection=max(0,min(box[2],ref[2])-max(box[0],ref[0]))*max(0,min(box[3],ref[3])-max(box[1],ref[1]))
    coverage=intersection/area(ref) if area(ref) else 0
    union=area(box)+area(ref)-intersection
    return coverage,intersection/union if union else 0


def main():
    data=json.loads(RESULT.read_text())
    assert data["split"]=="dev"
    for path,digest in data["source_hashes"].items():
        assert sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
    old=json.loads((ROOT/"farit/results/bbox_inspector_goldv13.json").read_text())
    assert old["configuration"]["split"]=="dev"
    original={(r["document"],r["field"]):r for r in old["rows"] if r["method"]=="M4" and r["layer"]=="ocr"}
    gold=annotations.load_gold(split="dev")
    assert {d.document for d in gold}=={f"sds_{i:02}.pdf" for i in range(1,21)}
    lookup={}
    for row in data["rows"]:
        key=row["document"],row["field"]
        assert row["old_axes"]==original[key]["axes"]
        assert row["old_joint"]==original[key]["joint"]
        for group in row["groups"]:
            for target in group["targets"]:
                source=textlayer.load(row["document"],"ocr").page(target["page"])
                matches=textlayer.find_all_in_page(source,target["text"])
                overlaps=[a for a in matches if metrics(a.bbox,target["native_box"])[1]>0]
                projection=target["projection"]
                assert (projection["anchor"] is not None)==(len(overlaps)==1)
                if overlaps and len(overlaps)==1:
                    assert projection["anchor"]["bbox"]==list(overlaps[0].bbox)
                    assert projection["anchor"]["text"]==overlaps[0].text
                lookup[row["document"],target["page"],target["text"],tuple(target["native_box"])]=projection
    shadow=deepcopy(gold)
    for doc in shadow:
        for field in doc.fields.values():
            for targets in (field.resolved_evidence,field.resolved_premises):
                for i,target in enumerate(targets):
                    projection=lookup.get((doc.document,target.page,target.text,tuple(target.bbox)))
                    if projection is not None:
                        targets[i]=replace(target,bbox=projection["anchor"]["bbox"] if projection["anchor"] else [])
    predictions=PredictionSet.load(ROOT/"farit/data/predictions/s4_M4_ocr.json")
    assert predictions.split=="dev"
    replay={(r.document,r.field):r for r in evaluator.evaluate(shadow,predictions).instances}
    for row in data["rows"]:
        r=replay[row["document"],row["field"]]
        expected=row["bbox"]["ocr_strict"]
        assert r.axes["bbox"]==("violated" if expected=="unresolved_reference" else expected)
        assert r.joint_correct==(row["joint"]["ocr_strict"] is True)

    for control in data["geometry_controls"]:
        region=data["regions"][control["region_id"]]
        anchor=region["projection"]["anchor"]
        native_cov,native_iou=metrics(control["box"],region["native_box"])
        ocr_cov,ocr_iou=metrics(control["box"],anchor["bbox"])
        token_cov=min(metrics(control["box"],t["bbox"])[0] for t in region["projection"]["tokens"])
        assert control["criteria"]=={
            "native_strict":native_cov>=.8 and native_iou>=.5,
            "native_relaxed":native_cov>=.5 and native_iou>=.5,
            "ocr_strict":ocr_cov>=.8 and ocr_iou>=.5,
            "ocr_token_guard":ocr_cov>=.8 and ocr_iou>=.5 and token_cov>=.8,
        }
        if control["kind"].startswith("clip"):
            assert any(metrics(control["box"],t["bbox"])[0]==0 for t in region["projection"]["tokens"])
        if control["kind"]=="oversized":
            assert ocr_cov==1 and area(control["box"])/area(anchor["bbox"])>2

    summary=data["summary"]
    for criterion in data["criteria"]:
        assert summary["joint"][criterion]==dict(Counter(str(r["joint"][criterion]) for r in data["rows"]))
        for kind,counts in summary["geometry"].items():
            selected=[c for c in data["geometry_controls"] if c["kind"]==kind]
            assert counts["n"]==len(selected)
            assert counts["accepted"][criterion]==sum(c["criteria"][criterion] for c in selected)
    assert summary["cohort_n"]==sum(r["cohort"] for r in data["rows"])==31
    assert summary["cohort"]["ocr_strict"]=={"satisfied":31}
    assert all(c["axes"]["bbox"]=="satisfied" for c in data["negation_controls"])
    assert not any(c["joint"] for c in data["negation_controls"])
    assert all(c["scoped_joint"]==c["expected"] for c in data["ownership_controls"])
    LOG.write_text(json.dumps({
        "result_sha256":sha256(RESULT.read_bytes()).hexdigest(),"status":"PASS",
        "source_hashes":len(data["source_hashes"]),"rows_replayed":len(data["rows"]),
        "unique_regions":len(data["regions"]),"geometry_controls":len(data["geometry_controls"]),
        "negation_controls":len(data["negation_controls"]),"owner_pairs":len(data["ownership_controls"]),
        "independent_rectangle_arithmetic":True,"gold_driven_candidate_binding":True,
        "canonical_evaluator_ocr_replay":True,"baseline_vectors_match_saved_inspector":True,
    },indent=2)+"\n")
    print(LOG.read_text())


if __name__=="__main__":
    main()
