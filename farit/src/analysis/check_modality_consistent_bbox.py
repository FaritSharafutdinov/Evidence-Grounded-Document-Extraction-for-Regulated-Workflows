"""Re-score saved M4 dev boxes against unique OCR projections of frozen gold."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, replace
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sdsbench import annotations, evaluator, textlayer  # noqa: E402
from sdsbench.ontology import PRODUCT_FIELD_NAMES  # noqa: E402
from sdsbench.schema import PredictionSet  # noqa: E402

OUT = ROOT / "farit/results/m4_modality_consistent_bbox_20261104.json"
THRESHOLDS = evaluator.DEFAULT_THRESHOLDS
UNRESOLVED = "unresolved_reference"


@lru_cache
def project(document, page_number, gold_text, native_bbox):
    page = textlayer.load(document, textlayer.OCR).page(page_number)
    if page is None:
        return "missing_ocr_page", None, 0
    matches = textlayer.find_all_in_page(page, gold_text)
    if not matches:
        return "no_exact_match", None, 0
    if len(matches) > 1:
        return "multiple_exact_matches", None, len(matches)
    box = matches[0].bbox
    if box is None or textlayer.bbox_iou(box, native_bbox) <= 0:
        return "no_overlap_with_native_anchor", None, 1
    return "mapped", box, 1


def best_box(citations, target):
    # Preserve the evaluator's citation ordering for each target. Page and
    # span dominate that ordering, followed by bbox coverage and IoU.
    match = max(
        (evaluator._score_against_gold(citation, target) for citation in citations),
        default=evaluator._Localization(page_match=False),
    )
    passed = (
        match.box_coverage >= THRESHOLDS.bbox_coverage
        and match.box_iou >= THRESHOLDS.bbox_iou
    )
    return passed, match.box_coverage, match.box_iou


def combine(groups):
    """Return unknown only if unresolved targets can change the field verdict."""
    if any(group["status"] == "violated" for group in groups):
        return "violated"
    if any(group["status"] == UNRESOLVED for group in groups):
        return UNRESOLVED
    return "satisfied"


def recheck(document, field, citations):
    groups, _ = evaluator._target_groups(field)
    details = []
    for group in groups:
        targets = []
        for target in group.targets:
            status, box, occurrences = project(
                document, target.page, target.text, tuple(target.bbox)
            )
            native = best_box(citations, target)
            mapped = best_box(citations, replace(target, bbox=list(box))) if box else None
            targets.append({
                "page": target.page, "text": target.text, "native_box": target.bbox,
                "ocr_box": box, "projection": status, "exact_matches": occurrences,
                "native_score": native, "ocr_score": mapped,
            })
        hits = sum(bool(t["ocr_score"] and t["ocr_score"][0]) for t in targets)
        # A missing projection matters only if a cited bbox exists on that page.
        unknown = sum(
            t["ocr_score"] is None and any(c.page == t["page"] and c.bbox for c in citations)
            for t in targets
        )
        status = "satisfied" if hits >= group.minimum else (
            UNRESOLVED if hits + unknown >= group.minimum else "violated"
        )
        details.append({"role": group.role, "minimum": group.minimum, "status": status,
                        "targets": targets})
    return combine(details), details


def main():
    gold = annotations.load_gold(split="dev")
    names = {doc.document for doc in gold}
    assert names == {f"sds_{i:02}.pdf" for i in range(1, 21)}
    baseline = {}
    prediction_paths = {}
    for layer in (textlayer.NATIVE, textlayer.OCR):
        path = ROOT / f"farit/data/predictions/s4_M4_{layer}.json"
        pred = PredictionSet.load(path)
        assert pred.split == "dev" and set(pred.document_names) == names
        assert pred.configuration.get("layer") == layer
        summary = evaluator.evaluate(gold, pred)
        assert len(summary.instances) == 140 and len(summary.evidence_bearing) == 134
        baseline[layer] = {(r.document, r.field): r for r in summary.instances}
        if layer == textlayer.OCR:
            predictions = pred.by_document()
        prediction_paths[layer] = path

    rows = []
    for doc in gold:
        for name in PRODUCT_FIELD_NAMES:
            field = doc.fields[name]
            key = doc.document, name
            native = baseline["native"][key]
            ocr = baseline["ocr"][key]
            prediction = predictions[doc.document].fields.get(name)
            citations = prediction.cited_spans if prediction else []
            new_bbox = ocr.axes["bbox"]
            groups = []
            if ocr.gold_requires_evidence:
                new_bbox, groups = recheck(doc.document, field, citations)
                old_pass = all(
                    sum(t["native_score"][0] for t in g["targets"]) >= g["minimum"]
                    for g in groups
                )
                assert old_pass == (ocr.axes["bbox"] == "satisfied"), key
            new_axes = {**ocr.axes, "bbox": new_bbox}
            non_bbox_pass = all(v in evaluator.PASSING for k, v in ocr.axes.items() if k != "bbox")
            new_joint = None if non_bbox_pass and new_bbox == UNRESOLVED else all(
                v in evaluator.PASSING for v in new_axes.values()
            )
            rows.append({
                "document": doc.document, "field": name, "gold_kind": field.derivation.value,
                "native_joint": native.joint_correct, "old_ocr_joint": ocr.joint_correct,
                "new_ocr_joint": new_joint, "old_axes": ocr.axes, "new_axes": new_axes,
                "native_success_ocr_bbox_only": native.joint_correct and non_bbox_pass and not ocr.joint_correct,
                "citations": [c.model_dump(mode="json") for c in citations], "groups": groups,
            })

    cohort = [r for r in rows if r["native_success_ocr_bbox_only"]]
    summary = {
        "instances": len(rows), "native_joint_pass": sum(r["native_joint"] for r in rows),
        "old_ocr_joint_pass": sum(r["old_ocr_joint"] for r in rows),
        "new_ocr_joint": dict(Counter(str(r["new_ocr_joint"]) for r in rows)),
        "ocr_joint_transitions": dict(Counter(
            f'{r["old_ocr_joint"]}->{r["new_ocr_joint"]}' for r in rows
        )),
        "new_bbox_status": dict(Counter(r["new_axes"]["bbox"] for r in rows)),
        "native_success_ocr_failure": sum(r["native_joint"] and not r["old_ocr_joint"] for r in rows),
        "bbox_only_cohort": len(cohort),
        "cohort_outcomes": dict(Counter(r["new_axes"]["bbox"] for r in cohort)),
        "projection_status_field_target_slots": dict(Counter(
            t["projection"] for r in rows for g in r["groups"] for t in g["targets"]
        )),
    }
    paths = [*prediction_paths.values(), Path(__file__)]
    paths.extend(ROOT / "data/ocr" / f"{Path(doc).stem}.json" for doc in sorted(names))
    paths.extend(ROOT / "documents" / doc for doc in sorted(names))
    paths.extend(ROOT / "sdsbench" / f"{module}.py" for module in
                 ("annotations", "evaluator", "textlayer", "derivation", "matching", "schema"))
    payload = {
        "split": "dev", "method": "M4", "thresholds": asdict(THRESHOLDS),
        "resolved_dev_gold_sha256": sha256(json.dumps([asdict(d) for d in gold], sort_keys=True).encode()).hexdigest(),
        "source_hashes": {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths},
        "summary": summary, "rows": rows,
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
