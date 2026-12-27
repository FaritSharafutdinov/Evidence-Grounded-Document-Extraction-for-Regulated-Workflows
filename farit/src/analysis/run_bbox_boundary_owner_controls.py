"""Source-grounded adjacent-field and same-page ownership controls."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from run_bbox_negative_controls import ROOT, annotations, compare_box, evaluator, textlayer
from sdsbench.ontology import FieldState
from sdsbench.schema import EvidenceSpan, FieldPrediction

SOURCE = ROOT / "farit/results/bbox_negative_controls_20261105.json"
OUT = ROOT / "farit/results/bbox_boundary_owner_controls_20261107.json"

# Source-reviewed adjacency cases around the existing 2x-area boundary.
# Direction and expected label were fixed before the scored replay.
NEIGHBORS = [
    ("sds_14.pdf", 1, "Details of the supplier of the safety data sheet Nutrien", "above", "Relevant identified uses Vaccine"),
    ("sds_10.pdf", 1, "Company: Columbia Industrial Products", "above", "Product Name: CIP Composites"),
    ("sds_11.pdf", 5, "flashpoint: not specified, solid", "above", "boiling point and boiling range:"),
    ("sds_11.pdf", 5, "flashpoint: not specified, solid", "below", "rate of vaporization:"),
    ("sds_11.pdf", 5, "flashpoint: not specified, aqueous", "above", "boiling point and boiling range:"),
    ("sds_11.pdf", 5, "flashpoint: not specified, aqueous", "below", "rate of vaporization:"),
    ("sds_09.pdf", 5, "h) Flash point:", "below", "i) Flashing temperature:"),
    ("sds_09.pdf", 6, "h) Flash point:", "below", "i) Flashing temperature:"),
    ("sds_10.pdf", 3, "Flash point:", "above", "Initial boiling point/boiling range:"),
    ("sds_10.pdf", 3, "Flash point:", "below", "Evaporation rate:"),
    ("sds_10.pdf", 2, "Flash point:", "below", "Flammable limits:"),
]


def region_for(source, document, page, prefix):
    matches = [
        (key, region) for key, region in source["regions"].items()
        if (region["document"], region["page"]) == (document, page)
        and " ".join(region["text"].split()).startswith(prefix)
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one EXP-09 reference for {document} p{page}: {prefix}")
    return matches[0]


def adjacent_row(page, reference, direction):
    rows = [(row, textlayer.union_bbox([token.bbox for token in row.tokens])) for row in textlayer.rows(page)]
    if direction == "above":
        options = [(reference[1] - box[3], row, box) for row, box in rows if box[3] <= reference[1]]
    else:
        options = [(box[1] - reference[3], row, box) for row, box in rows if box[1] >= reference[3]]
    _, row, box = min(options, key=lambda item: item[0])
    return row.text, box


def whitespace_match(page, reference, ratio):
    """Find a same-area extension that intersects no additional OCR token area."""
    left, top, right, bottom = reference
    extra_width = (right - left) * (ratio - 1)
    extra_height = (bottom - top) * (ratio - 1)
    for share in (0, 1, .5, .25, .75):
        options = (
            (left - share * extra_width, top, right + (1 - share) * extra_width, bottom),
            (left, top - share * extra_height, right, bottom + (1 - share) * extra_height),
        )
        for box in options:
            if min(box) < 0 or max(box) > 1:
                continue
            if all(
                textlayer.bbox_containment(box, token.bbox)[0]
                <= textlayer.bbox_containment(reference, token.bbox)[0] + 1e-9
                for token in page.tokens
            ):
                return box
    return None


def geometry_controls(source):
    controls = []
    for index, (document, page_number, prefix, direction, neighbor_prefix) in enumerate(NEIGHBORS, 1):
        region_id, region = region_for(source, document, page_number, prefix)
        projection = region["projection"]
        reference = projection["anchor"]["bbox"]
        page = textlayer.load(document, textlayer.OCR).page(page_number)
        neighbor_text, neighbor_box = adjacent_row(page, reference, direction)
        assert neighbor_text.casefold().startswith(neighbor_prefix.casefold()), neighbor_text
        box = textlayer.union_bbox([reference, neighbor_box])
        criteria, metrics = compare_box(box, region["native_box"], projection)
        padding = whitespace_match(page, reference, metrics["ocr"]["area_ratio"])
        if padding:
            pad_criteria, pad_metrics = compare_box(padding, region["native_box"], projection)
            matched = {"box": padding, "criteria": pad_criteria, "metrics": pad_metrics}
        else:
            matched = None
        controls.append({
            "id": f"neighbor-{index:02}", "region_id": region_id, "document": document, "page": page_number,
            "fields": sorted(set(region["uses"])), "reference_text": region["text"], "reference_box": reference,
            "neighbor_text": neighbor_text, "neighbor_box": neighbor_box, "direction": direction,
            "box": box, "criteria": criteria, "metrics": metrics, "whitespace_match": matched,
        })
    return controls


def exact_anchor(page, quote, within=None):
    candidates = textlayer.find_all_in_page(page, quote)
    if within is not None:
        candidates = [anchor for anchor in candidates if textlayer.bbox_containment(within, anchor.bbox)[0] >= .999]
    if len(candidates) != 1 or candidates[0].bbox is None:
        raise ValueError(f"Expected one source anchor for {quote!r}")
    return candidates[0]


def header_anchor(page, text):
    rows = [row for row in textlayer.rows(page) if row.text == text]
    if len(rows) != 1:
        raise ValueError(f"Expected one source row with heading {text!r}")
    row_box = textlayer.union_bbox([token.bbox for token in rows[0].tokens])
    return exact_anchor(page, text, within=row_box)


def owner_source(page, owner, quote, *, header=None, context=None):
    """Anchor a scoped quotation to its explicitly labeled source location."""
    context_anchor = exact_anchor(page, context) if context else None
    anchor = exact_anchor(page, quote, context_anchor.bbox if context_anchor else None)
    heading = header_anchor(page, header) if header else None
    if heading:
        assert heading.bbox[3] <= anchor.bbox[1]
    resolved = annotations.ResolvedEvidence(
        page=page.page_number, text=anchor.text, char_start=anchor.char_start,
        char_end=anchor.char_end, bbox=list(anchor.bbox), occurrences_on_page=len(textlayer.find_all_in_page(page, quote)),
    )
    source = {
        "owner": owner, "page": page.page_number, "quote": anchor.text, "box": list(anchor.bbox),
        "context_text": context_anchor.text if context_anchor else anchor.text,
        "context_box": list(context_anchor.bbox if context_anchor else anchor.bbox),
        "header_text": heading.text if heading else None,
        "header_box": list(heading.bbox) if heading else None,
    }
    return resolved, source


def component_cas_row(page, owner):
    rows = [row.text for row in textlayer.rows(page) if row.text.startswith(owner + " ") and "30007-47-7" in row.text]
    assert len(rows) == 1
    return rows[0]


def build_owner_group(doc, group_id, field, purpose, sources):
    pairs = []
    for (gold_ref, requested), state, value in sources:
        target = annotations.FieldAnnotation(
            state=state, derivation=annotations.Derivation.EXPLICIT, value=value,
            resolved_evidence=[gold_ref],
        )
        for (cited_ref, cited), _, _ in sources:
            prediction = FieldPrediction(
                state=state, value=value, evidence=EvidenceSpan(
                    page=cited_ref.page, text=cited_ref.text, bbox=cited_ref.bbox, bbox_provenance="derived",
                ),
            )
            verdict = evaluator.evaluate_instance(doc, field, target, prediction, layer=textlayer.OCR)
            pairs.append({
                "requested_owner": requested["owner"], "cited_owner": cited["owner"],
                "expected": requested["owner"] == cited["owner"], "claim_state": state.value,
                "claim_value": value, "axes": verdict.axes, "joint": verdict.joint_correct,
                "verbatim": verdict.verbatim, "coverage": verdict.bbox_coverage, "iou": verdict.bbox_iou,
            })
    return {
        "id": group_id, "document": doc.document, "field": field, "purpose": purpose,
        "sources": [{**source, "state": state.value, "value": value} for (_, source), state, value in sources],
        "pairs": pairs,
    }


def owner_controls(gold):
    doc11, doc09 = gold["sds_11.pdf"], gold["sds_09.pdf"]
    page5 = textlayer.load(doc11.document, textlayer.OCR).page(5)
    cassette = "Test cassette"
    diluent = "Sample diluent, aqueous solution"
    # The nearest preceding component heading for each flash-point line must be its own.
    headings = [header_anchor(page5, owner).bbox for owner in (cassette, diluent)]
    fp = [
        owner_source(page5, cassette, "flashpoint: not specified, solid", header=cassette),
        owner_source(page5, diluent, "flashpoint: not specified, aqueous solution without flammable ingredients", header=diluent),
    ]
    assert fp[0][1]["box"][3] < headings[1][1] <= fp[1][1]["box"][1]

    page2 = textlayer.load(doc11.document, textlayer.OCR).page(2)
    ingredient_cas = "30007-47-7"
    cas_rows = [
        owner_source(page2, owner, ingredient_cas, context=component_cas_row(page2, owner))
        for owner in (cassette, "Diluent Buffer")
    ]
    assert cas_rows[0][1]["box"] != cas_rows[1][1]["box"]

    page3 = textlayer.load(doc09.document, textlayer.OCR).page(3)
    names_and_values = [("sodium chloride", "7647-14-5"), ("sulfanilamide", "63-74-1")]
    row_text = [row.text for row in textlayer.rows(page3)]
    substances = []
    for name, cas in names_and_values:
        header, quote = f"Substance name: {name}", f"CAS No.: {cas}"
        assert row_text[row_text.index(header) + 1] == quote
        substances.append((owner_source(page3, name, quote, header=header), FieldState.PRESENT, cas))

    return [
        build_owner_group(doc11, "flash-same-state", "flash_point",
                          "Flash point in the explicitly named component subsection",
                          [(item, FieldState.NO_DATA, None) for item in fp]),
        build_owner_group(doc11, "cas-same-value", "product_cas_number",
                          "CAS printed in the 5-Bromo-5-Nitro-1,3-Dioxane ingredient row of the named kit component",
                          [(item, FieldState.PRESENT, ingredient_cas) for item in cas_rows]),
        build_owner_group(doc09, "cas-different-value", "product_cas_number",
                          "CAS printed under the named substance in the composition section", substances),
    ]


def summarize(geometry, owners):
    criteria = tuple(geometry[0]["criteria"])
    return {
        "neighbor_controls": len(geometry),
        "neighbor_pass": {key: sum(row["criteria"][key] for row in geometry) for key in criteria},
        "matched_whitespace": sum(row["whitespace_match"] is not None for row in geometry),
        "owner_pairs": {
            "wrong": sum(not pair["expected"] for group in owners for pair in group["pairs"]),
            "correct": sum(pair["expected"] for group in owners for pair in group["pairs"]),
            "wrong_support_pass": sum(not p["expected"] and p["axes"]["support"] == "satisfied" for g in owners for p in g["pairs"]),
            "wrong_joint_pass": sum(not p["expected"] and p["joint"] for g in owners for p in g["pairs"]),
            "correct_joint_pass": sum(p["expected"] and p["joint"] for g in owners for p in g["pairs"]),
        },
        "owner_group_axes": {
            group["id"]: dict(Counter(
                f"{axis}:{status}" for p in group["pairs"] if not p["expected"] for axis, status in p["axes"].items()
            )) for group in owners
        },
    }


def main():
    raw = SOURCE.read_bytes()
    digest = sha256(raw).hexdigest()
    proof = json.loads((ROOT / "farit/logs/TASK-042/verification.json").read_text())
    assert proof["result_sha256"] == digest
    source = json.loads(raw)
    assert source["split"] == "dev"
    gold = {doc.document: doc for doc in annotations.load_gold(split="dev")}
    assert set(gold) == {f"sds_{n:02}.pdf" for n in range(1, 21)}
    geometry = geometry_controls(source)
    owners = owner_controls(gold)
    summary = summarize(geometry, owners)
    used = {row["document"] for row in geometry + owners}
    sources = [ROOT / "data/ocr" / (Path(doc).stem + ".json") for doc in sorted(used)]
    OUT.write_text(json.dumps({
        "split": "dev", "source_sha256": digest,
        "ocr_source_sha256": {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sources},
        "summary": summary, "geometry": geometry, "ownership": owners,
    }, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
