"""Fixed dev-only bbox controls and occurrence-aware M4 projection replay."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sdsbench import annotations, evaluator, textlayer  # noqa: E402
from sdsbench.ontology import PRODUCT_FIELD_NAMES  # noqa: E402
from sdsbench.schema import EvidenceSpan, PredictionSet  # noqa: E402
from bbox_reference_projection import project_target  # noqa: E402

OUT = ROOT / "farit/results/bbox_negative_controls_20261105.json"
UNKNOWN = "unresolved_reference"
CRITERIA = ("native_strict", "native_relaxed", "ocr_strict", "ocr_token_guard")


def overlap_metrics(box, reference):
    coverage, ratio = textlayer.bbox_containment(box, reference)
    return {"coverage": coverage, "iou": textlayer.bbox_iou(box, reference), "area_ratio": ratio}


def token_minimum(box, tokens):
    return min((textlayer.bbox_containment(box, t["bbox"])[0] for t in tokens), default=0.0)


def compare_box(box, native_box, projection, same_page=True):
    if not same_page or box is None:
        return {name: False for name in CRITERIA}, {}
    native = overlap_metrics(box, native_box)
    mapped = projection["anchor"]
    scores = {
        "native_strict": native["coverage"] >= .8 and native["iou"] >= .5,
        "native_relaxed": native["coverage"] >= .5 and native["iou"] >= .5,
        "ocr_strict": None, "ocr_token_guard": None,
    }
    detail = {"native": native}
    if mapped:
        ocr = overlap_metrics(box, mapped["bbox"])
        token_coverage = token_minimum(box, projection["tokens"])
        scores["ocr_strict"] = ocr["coverage"] >= .8 and ocr["iou"] >= .5
        scores["ocr_token_guard"] = scores["ocr_strict"] and token_coverage >= .8
        detail.update({"ocr": ocr, "minimum_token_coverage": token_coverage})
    return scores, detail


def group_verdict(statuses, minimum):
    passed = sum(item is True for item in statuses)
    unknown = sum(item is None for item in statuses)
    if passed >= minimum:
        return "satisfied"
    return UNKNOWN if passed + unknown >= minimum else "violated"


def field_verdict(statuses):
    if "violated" in statuses:
        return "violated"
    return UNKNOWN if UNKNOWN in statuses else "satisfied"


def score_field(document, field, citations):
    groups, described = evaluator._target_groups(field)
    outcomes = defaultdict(list)
    details = []
    for group in groups:
        targets = []
        for target in group.targets:
            projection = project_target(document, target.page, target.text, tuple(target.bbox))
            projected_target = replace(target, bbox=projection["anchor"]["bbox"]) if projection["anchor"] else target
            # Same lexicographic ordering as the legacy evaluator, using the
            # reference geometry for the corresponding scoring regime.
            native_best = max(
                citations, key=lambda c: evaluator._score_against_gold(c, target), default=None
            )
            ocr_best = max(
                citations, key=lambda c: evaluator._score_against_gold(c, projected_target), default=None
            )
            native_scores, native_metrics = compare_box(
                native_best.bbox if native_best else None, tuple(target.bbox), projection,
                native_best is not None and native_best.page == target.page,
            )
            ocr_scores, ocr_metrics = compare_box(
                ocr_best.bbox if ocr_best else None, tuple(target.bbox), projection,
                ocr_best is not None and ocr_best.page == target.page,
            )
            scores = {key: (native_scores if key.startswith("native") else ocr_scores)[key] for key in CRITERIA}
            targets.append({"page": target.page, "text": target.text, "native_box": target.bbox,
                            "projection": projection, "criteria": scores,
                            "native_metrics": native_metrics, "ocr_metrics": ocr_metrics})
        for criterion in CRITERIA:
            outcomes[criterion].append(group_verdict([t["criteria"][criterion] for t in targets], group.minimum))
        details.append({"role": group.role, "minimum": group.minimum, "targets": targets})
    return {name: field_verdict(statuses) for name, statuses in outcomes.items()}, details, described


def geometry_controls(regions):
    rows = []
    excluded = Counter()
    for region_id, region in regions.items():
        projection = region["projection"]
        anchor = projection["anchor"]
        x0, y0, x1, y1 = anchor["bbox"]
        tokens = projection["tokens"]
        padded = [max(0, x0-.002), max(0, y0-.002), min(1, x1+.002), min(1, y1+.002)]
        variants = [("reference", True, list(anchor["bbox"]))]
        if textlayer.bbox_iou(padded, anchor["bbox"]) >= .5:
            variants.append(("padded", True, padded))
        else:
            excluded["padded_iou_below_half"] += 1
        cuts = [
            ("clip_left_token", [min(tokens, key=lambda t: t["bbox"][0])["bbox"][2], y0, x1, y1]),
            ("clip_right_token", [x0, y0, max(tokens, key=lambda t: t["bbox"][2])["bbox"][0], y1]),
        ]
        for name, box in cuts:
            if box[0] < box[2] and box[1] < box[3]:
                variants.append((name, False, box))
            else:
                excluded[name+"_empty"] += 1
        oversized = [0, max(0,y0-.1), 1, min(1,y1+.1)]
        if textlayer.bbox_containment(oversized, anchor["bbox"])[1] > 2:
            variants.append(("oversized", False, oversized))
        else:
            excluded["oversized_area_ratio_not_above_two"] += 1
        for kind, expected, box in variants:
            scores, detail = compare_box(box, tuple(region["native_box"]), projection)
            rows.append({"region_id": region_id, "document": region["document"], "page": region["page"],
                         "text": region["text"], "kind": kind, "expected": expected, "box": box,
                         "criteria": scores, "metrics": detail})
    return rows, dict(excluded)


def summarize_controls(rows):
    result = {}
    for kind in sorted({r["kind"] for r in rows}):
        subset = [r for r in rows if r["kind"] == kind]
        result[kind] = {"n": len(subset), "expected": subset[0]["expected"],
                        "accepted": {c: sum(r["criteria"][c] is True for r in subset) for c in CRITERIA}}
    return result


def build_shadow(gold, reference_records):
    shadow = deepcopy(gold)
    for doc in shadow:
        for field in doc.fields.values():
            for targets in (field.resolved_evidence, field.resolved_premises):
                for i, target in enumerate(targets):
                    projection = reference_records[(doc.document,target.page,target.text,tuple(target.bbox))]
                    targets[i] = replace(target, bbox=projection["anchor"]["bbox"] if projection["anchor"] else [])
    return {doc.document: doc for doc in shadow}


def negation_controls(gold, shadow, predictions, replay_rows):
    cases = []
    for row in replay_rows:
        if row["joint"]["ocr_strict"] is not True:
            continue
        doc, field_name = row["document"], row["field"]
        prediction = predictions[doc].fields[field_name]
        for citation_index, citation in enumerate(prediction.cited_spans):
            for match in re.finditer(r"\b(?:not|no|without)\b", citation.text, re.I):
                if match.group().lower() == "no" and citation.text[match.end():].lstrip().startswith((".", ":")):
                    continue  # CAS No. is a field label, not a negation.
                altered = citation.text[:match.start()] + citation.text[match.end():]
                altered = re.sub(r"[ \t]+", " ", altered).strip()
                variant = prediction.model_copy(deep=True)
                if variant.derivation == "DERIVED":
                    variant.premises[citation_index].text = altered
                else:
                    variant.evidence.text = altered
                result = evaluator.evaluate_instance(
                    gold[doc], field_name, shadow[doc].fields[field_name], variant, layer="ocr"
                )
                cases.append({
                    "document": doc, "field": field_name, "citation_index": citation_index,
                    "removed": match.group(), "original_text": citation.text, "altered_text": altered,
                    "page": citation.page, "box": citation.bbox, "axes": result.axes,
                    "joint": result.joint_correct, "verbatim": result.verbatim, "support_note": result.support_note,
                    "original_joint": True,
                })
    return cases


def ownership_controls(gold, shadow, predictions):
    document = "sds_18.pdf"
    doc = gold[document]
    original = predictions[document].fields["flash_point"]
    source_field = shadow[document].fields["flash_point"]
    cases = []
    page_parts = {8: "Part A", 19: "Part B"}
    for requested_page, requested_part in page_parts.items():
        restricted = deepcopy(source_field)
        restricted.resolved_evidence = [t for t in restricted.resolved_evidence if t.page == requested_page]
        assert len(restricted.gold_targets) == 1
        for cited_page, cited_part in page_parts.items():
            target = next(t for t in source_field.gold_targets if t.page == cited_page)
            quote = target.text
            pred = original.model_copy(update={"evidence": EvidenceSpan(
                page=cited_page, text=quote, bbox=target.bbox, bbox_provenance="system"
            )})
            scoped = evaluator.evaluate_instance(doc, "flash_point", restricted, pred, layer="ocr")
            current = evaluator.evaluate_instance(doc, "flash_point", source_field, pred, layer="ocr")
            cases.append({
                "document": document, "requested_owner": requested_part, "cited_owner": cited_part,
                "page": cited_page, "text": quote, "expected": requested_page == cited_page,
                "scoped_axes": scoped.axes, "scoped_joint": scoped.joint_correct,
                "current_kit_gold_axes": current.axes, "current_kit_gold_joint": current.joint_correct,
            })
    return cases


def main():
    gold = annotations.load_gold(split="dev")
    by_doc = {d.document:d for d in gold}
    assert set(by_doc) == {f"sds_{i:02}.pdf" for i in range(1,21)}
    predictions = {}
    baseline = {}
    paths = []
    for layer in ("native", "ocr"):
        path = ROOT / f"farit/data/predictions/s4_M4_{layer}.json"
        pred = PredictionSet.load(path)
        assert pred.split == "dev" and set(pred.document_names) == set(by_doc)
        baseline[layer] = {(r.document,r.field):r for r in evaluator.evaluate(gold,pred).instances}
        assert len(baseline[layer]) == 140
        predictions[layer] = pred.by_document()
        paths.append(path)

    reference_records = {}
    regions = {}
    rows = []
    for doc in gold:
        for field_name in PRODUCT_FIELD_NAMES:
            field = doc.fields[field_name]
            old = baseline["ocr"][doc.document,field_name]
            native = baseline["native"][doc.document,field_name]
            prediction = predictions["ocr"][doc.document].fields.get(field_name)
            citations = prediction.cited_spans if prediction else []
            if old.gold_requires_evidence:
                verdicts, groups, described = score_field(doc.document,field,citations)
            else:
                verdicts, groups, described = {c:old.axes["bbox"] for c in CRITERIA}, [], True
            assert verdicts["native_strict"] == old.axes["bbox"]
            other_pass = all(v in evaluator.PASSING for k,v in old.axes.items() if k!="bbox")
            joint = {c: None if other_pass and s==UNKNOWN else (
                other_pass and s in evaluator.PASSING
            ) for c,s in verdicts.items()}
            for group in groups:
                for target in group["targets"]:
                    key = doc.document,target["page"],target["text"],tuple(target["native_box"])
                    reference_records[key] = target["projection"]
                    if target["projection"]["anchor"]:
                        rid = f'{doc.document}|{target["page"]}|{target["projection"]["anchor"]["start"]}|{target["projection"]["anchor"]["end"]}'
                        if rid not in regions:
                            regions[rid] = {"document":doc.document,"page":target["page"],"text":target["text"],
                                            "native_box":target["native_box"],"projection":target["projection"],"uses":[]}
                        regions[rid]["uses"].append(field_name)
            rows.append({
                "document":doc.document,"field":field_name,"old_axes":old.axes,
                "old_joint":old.joint_correct,"native_joint":native.joint_correct,
                "cohort":native.joint_correct and other_pass and not old.joint_correct,
                "bbox":verdicts,"joint":joint,"groups":groups,"registry_described":described,
            })

    # Include source targets for every field, including the ingredient metadata
    # resolved in memory by the standard loader. Only product fields are scored.
    for doc in gold:
        for field in doc.fields.values():
            for target in field.resolved_evidence + field.resolved_premises:
                key = doc.document,target.page,target.text,tuple(target.bbox)
                reference_records.setdefault(key,project_target(*key))
    shadow = build_shadow(gold,reference_records)
    geometry, exclusions = geometry_controls(regions)
    negations = negation_controls(by_doc,shadow,predictions["ocr"],rows)
    owners = ownership_controls(by_doc,shadow,predictions["ocr"])
    cohort = [r for r in rows if r["cohort"]]
    summary = {
        "instances":len(rows),"cohort_n":len(cohort),"unique_mapped_regions":len(regions),
        "field_target_slots":sum(len(g["targets"]) for r in rows for g in r["groups"]),
        "mapping_unique_targets":dict(Counter(p["status"] for p in reference_records.values())),
        "joint":{c:dict(Counter(str(r["joint"][c]) for r in rows)) for c in CRITERIA},
        "cohort":{c:dict(Counter(r["bbox"][c] for r in cohort)) for c in CRITERIA},
        "transitions":{c:dict(Counter(f'{r["old_joint"]}->{r["joint"][c]}' for r in rows)) for c in CRITERIA},
        "geometry":summarize_controls(geometry),"geometry_exclusions":exclusions,
        "negation": {"n":len(negations),"bbox_accepted":sum(c["axes"]["bbox"]=="satisfied" for c in negations),
                     "joint_accepted":sum(c["joint"] for c in negations)},
        "ownership":{"n":len(owners),"wrong_owner":sum(not c["expected"] for c in owners),
                     "wrong_owner_support_accepted":sum(not c["expected"] and c["scoped_axes"]["support"]=="satisfied" for c in owners),
                     "wrong_owner_scoped_joint_accepted":sum(not c["expected"] and c["scoped_joint"] for c in owners)},
    }
    paths.extend([Path(__file__),ROOT/"farit/src/analysis/bbox_reference_projection.py"])
    paths.extend(ROOT/"sdsbench"/f"{n}.py" for n in ("annotations","evaluator","textlayer","derivation","matching","schema"))
    paths.extend(ROOT/"data/ocr"/f"{Path(d).stem}.json" for d in sorted(by_doc))
    paths.extend(ROOT/"documents"/d for d in sorted(by_doc))
    payload = {
        "split":"dev","method":"M4","criteria":list(CRITERIA),"summary":summary,
        "resolved_dev_gold_sha256":sha256(json.dumps([asdict(d) for d in gold],sort_keys=True).encode()).hexdigest(),
        "source_hashes":{p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths},
        "regions":regions,"rows":rows,"geometry_controls":geometry,"negation_controls":negations,"ownership_controls":owners,
    }
    OUT.write_text(json.dumps(payload,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
