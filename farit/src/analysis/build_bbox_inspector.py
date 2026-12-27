#!/usr/bin/env python3
"""Build a local, dev-only visual inspector of saved S4 bbox evaluations."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import pymupdf  # noqa: E402
from sdsbench import annotations  # noqa: E402
from sdsbench.evaluator import AXES, PASSING, Thresholds, _target_groups, evaluate  # noqa: E402
from sdsbench.matching import span_overlap  # noqa: E402
from sdsbench.ontology import PRODUCT_FIELD_NAMES  # noqa: E402
from sdsbench.schema import PredictionSet  # noqa: E402
from sdsbench.textlayer import bbox_containment, bbox_iou  # noqa: E402

SOURCE = ROOT / "farit/src/analysis/bbox_inspector"
ASSETS = ROOT / "farit/data/bbox_inspector_goldv13"
OUTPUT = ROOT / "farit/results/bbox_inspector_goldv13"
METHODS = tuple(f"M{i}" for i in range(1, 7))
LAYERS = ("native", "ocr")
KINDS = ("EXPLICIT", "ONTOLOGY", "COMPOSITION_IMPLIED", "ABSENT")
RENDER_WIDTH = 1600


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def semantic_sha(payload) -> str:
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def box_metrics(predicted, reference):
    """Keep coverage, area ratio and IoU distinct; no fabricated score for no box."""
    if predicted is None or reference is None:
        return None
    p, r = tuple(predicted), tuple(reference)
    if p[2] <= p[0] or p[3] <= p[1] or r[2] <= r[0] or r[3] <= r[1]:
        return None
    coverage, area_ratio = bbox_containment(p, r)
    return {"coverage": coverage, "iou": bbox_iou(p, r), "area_ratio": area_ratio,
        "height_ratio": (p[3] - p[1]) / (r[3] - r[1]),
        "width_ratio": (p[2] - p[0]) / (r[2] - r[0]),
        "center_dx": (p[0] + p[2] - r[0] - r[2]) / 2,
        "center_dy": (p[1] + p[3] - r[1] - r[3]) / 2}


def compare_pair(citation, target):
    same_page = citation["page"] == target["page"]
    text = span_overlap(citation["text"], target["text"]) if same_page else None
    native = box_metrics(citation["bbox"], target["bbox"]) if same_page else None
    ocr = box_metrics(citation["bbox"], target["ocr_bbox"]) if citation["page"] == target["ocr_page"] else None
    return {"same_page": same_page, "native": native, "ocr_reference": ocr,
        "span": {"coverage": text.coverage, "iou": text.iou} if text else None}


def build_field(document, name, field):
    groups, described = _target_groups(field)
    targets = []
    for index, target in enumerate(field.gold_targets):
        roles = [{"role": g.role, "minimum": g.minimum,
                  "alternative_target_ids": [i for i, t in enumerate(field.gold_targets) if t in g.targets]}
                 for g in groups if target in g.targets]
        targets.append({"id": index, "page": target.page, "text": target.text,
            "bbox": target.bbox, "ocr_page": target.ocr_page, "ocr_bbox": target.ocr_bbox,
            "ocr_exact": target.ocr_exact, "ocr_score": target.ocr_score, "roles": roles})
    return {"document": document, "field": name, "kind": field.derivation.value,
        "state": field.state.value, "value": field.value, "rule": field.rule,
        "ambiguous": field.ambiguous, "alternative_state": field.alternative_state.value if field.alternative_state else None,
        "note": field.note, "targets": targets,
        "n_targets": len(targets), "n_pages": len({t["page"] for t in targets}),
        "registry_described": described if targets else None,
        "groups": [{"role": g.role, "minimum": g.minimum,
                    "target_ids": [i for i, t in enumerate(field.gold_targets) if t in g.targets]} for g in groups] if targets else []}


def render_documents(gold):
    """Whitelist is resolved dev annotations; audit PDFs are never opened."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    manifest_path = ASSETS / "render_manifest.json"
    previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    result = {}
    for doc in gold:
        assert doc.split == "dev"
        source = ROOT / "documents" / doc.document
        source_hash = sha(source)
        cached = previous.get(doc.document, {})
        signature = {"source_sha256": source_hash, "pymupdf": pymupdf.VersionBind,
                     "width": RENDER_WIDTH, "jpeg_quality": 88}
        if cached.get("signature") == signature and all((ROOT / p["repository_path"]).exists() for p in cached.get("pages", [])) and cached.get("pages"):
            result[doc.document] = cached
            print(f"cached pages: {doc.document}", flush=True)
            continue
        directory = ASSETS / "pages" / Path(doc.document).stem
        directory.mkdir(parents=True, exist_ok=True)
        pages = []
        with pymupdf.open(source) as pdf:
            for page in pdf:
                image = directory / f"page-{page.number + 1:03}.jpg"
                scale = RENDER_WIDTH / page.rect.width
                pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False)
                pix.save(image, jpg_quality=88)
                pages.append({"number": page.number + 1, "width": page.rect.width,
                    "height": page.rect.height, "rotation": page.rotation,
                    "image_width": pix.width, "image_height": pix.height,
                    "image": "../data/bbox_inspector_goldv13/" + image.relative_to(ASSETS).as_posix(),
                    "repository_path": image.relative_to(ROOT).as_posix()})
        result[doc.document] = {"signature": signature, "pages": pages}
        print(f"rendered {doc.document}: {len(pages)} pages", flush=True)
    manifest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def build_dataset(gold):
    assert len(gold) == 20 and all(d.split == "dev" for d in gold)
    names = {d.document for d in gold}
    fields = {f"{d.document}|{name}": build_field(d.document, name, d.fields[name])
              for d in gold for name in PRODUCT_FIELD_NAMES}
    assert len(fields) == 140
    rows, hashes, totals = [], {}, {}
    original = json.loads((ROOT / "farit/results/s4_battery_goldv13.json").read_text())
    for layer in LAYERS:
        for method in METHODS:
            path = ROOT / f"farit/data/predictions/s4_{method}_{layer}.json"
            hashes[path.relative_to(ROOT).as_posix()] = sha(path)
            prediction = PredictionSet.load(path)
            assert prediction.split == "dev" and set(prediction.document_names) == names
            by_doc = prediction.by_document()
            summary = evaluate(gold, prediction)
            assert len(summary.instances) == 140 and len(summary.evidence_bearing) == 134
            for item in summary.instances:
                field_id = f"{item.document}|{item.field}"
                pred = by_doc[item.document].fields.get(item.field)
                citations = [{"id": i, "page": c.page, "text": c.text,
                              "bbox": c.bbox, "provenance": c.bbox_provenance}
                             for i, c in enumerate(pred.cited_spans if pred else [])]
                targets = fields[field_id]["targets"]
                pairs = [{"citation_id": c["id"], "target_id": t["id"], **compare_pair(c, t)}
                         for c in citations for t in targets]
                failed = [a for a in AXES if item.axes[a] not in PASSING]
                answer_pass = all(item.axes[a] in PASSING for a in ("state", "value"))
                row = {"id": f"{method}|{layer}|{field_id}", "field_id": field_id,
                    "method": method, "layer": layer, "document": item.document, "field": item.field,
                    "kind": fields[field_id]["kind"], "gold_state": fields[field_id]["state"],
                    "axes": item.axes, "failed_axes": failed, "joint": item.joint_correct,
                    "answer_pass": answer_pass, "verbatim": item.verbatim,
                    "predicted_state": item.predicted_state.value if item.predicted_state else None,
                    "predicted_value": item.predicted_value, "predicted_derivation": item.predicted_derivation,
                    "predicted_rule": item.predicted_rule, "prediction_present": pred is not None,
                    "rationale": pred.rationale if pred else None,
                    "citations": citations, "pairs": pairs,
                    "support_note": item.support_note, "evaluator_note": item.note,
                    "target_groups": item.target_groups, "groups_located": item.groups_located,
                    "bbox_failed": item.axes["bbox"] not in PASSING,
                    "bbox_only": failed == ["bbox"],
                    "geometry_candidate": item.axes["bbox"] not in PASSING and answer_pass and item.axes["page"] in PASSING and item.axes["span"] in PASSING,
                    "has_citations": bool(citations), "has_box": any(c["bbox"] is not None for c in citations),
                    "partial_missing_boxes": bool(citations) and any(c["bbox"] is None for c in citations),
                    "bbox_applicable": item.axes["bbox"] != "n/a"}
                rows.append(row)
            cell_rows = [r for r in rows if r["method"] == method and r["layer"] == layer]
            totals[f"{method}/{layer}"] = {
                "n": len(cell_rows), "joint": sum(r["joint"] for r in cell_rows),
                "bbox_failed": sum(r["bbox_failed"] for r in cell_rows),
                "bbox_only": sum(r["bbox_only"] for r in cell_rows),
                "geometry_candidate": sum(r["geometry_candidate"] for r in cell_rows)}
            assert abs(sum(r["joint"] for r in cell_rows)/140-original["methods"][f"{method}/{layer}"]["joint_all"]) < 1e-12
    assert len(rows) == 1680
    resolved_hash = semantic_sha([asdict(d) for d in sorted(gold, key=lambda d: d.document)])
    pdf_hashes = {d.document: sha(ROOT / "documents" / d.document) for d in gold}
    ocr_hashes = {d.document: sha(ROOT / "data/ocr" / Path(d.document).with_suffix(".json")) for d in gold}
    scoring_hashes = {f"sdsbench/{name}": sha(ROOT / "sdsbench" / name) for name in
        ("evaluator.py", "annotations.py", "schema.py", "textlayer.py", "matching.py", "ontology.py", "derivation.py")}
    dataset_id = semantic_sha({"resolved_dev": resolved_hash, "predictions": hashes, "pdfs": pdf_hashes,
                              "ocr": ocr_hashes, "scoring_code": scoring_hashes})[:24]
    code_paths = [Path(__file__), *sorted(SOURCE.glob("*")), *[ROOT / "sdsbench" / name for name in
        ("evaluator.py", "annotations.py", "schema.py", "textlayer.py", "matching.py", "ontology.py", "derivation.py")]]
    return {"configuration": {"format": "sds-bbox-inspector-v1", "dataset_id": dataset_id,
                "split": "dev", "gold": "v1.3", "thresholds": asdict(Thresholds()),
                "resolved_dev_payload_sha256": resolved_hash, "prediction_sha256": hashes,
                "pdf_sha256": pdf_hashes,
                "ocr_sha256": ocr_hashes, "scoring_code_sha256": scoring_hashes,
                "code_sha256": {p.relative_to(ROOT).as_posix(): sha(p) for p in code_paths if p.is_file()},
                "coordinate_system": "Normalized fractions of displayed PDF page; origin top-left.",
                "scope": "Saved dev predictions only. Pair diagnostics do not replace evaluator group semantics. No inference or gold changes."},
            "fields": fields, "rows": rows, "totals": totals}


def main():
    gold = annotations.load_gold(split="dev")
    data = build_dataset(gold)
    data["documents"] = render_documents(gold)
    OUTPUT.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    template = (SOURCE / "index.html").read_text()
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = template.replace("__STYLES__", (SOURCE / "style.css").read_text())
    html = html.replace("__DATA__", packed).replace("__CORE__", (SOURCE / "core.js").read_text())
    html = html.replace("__APP__", (SOURCE / "app.js").read_text())
    OUTPUT.with_suffix(".html").write_text(html)
    # Keep a directly openable local app next to its images: no sibling-folder
    # traversal is required by the page renderer or a local file viewer.
    (ASSETS / "index.html").write_text(html.replace("../data/bbox_inspector_goldv13/", ""))
    print(json.dumps({"fields": len(data["fields"]), "evaluations": len(data["rows"]),
        "documents": len(data["documents"]), "pages": sum(len(d["pages"]) for d in data["documents"].values()),
        "totals": data["totals"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
