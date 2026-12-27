"""Freeze the dev gold, M4 inputs and EXP-09 sampling frame before source review."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sdsbench import annotations  # noqa: E402
from sdsbench.ontology import PRODUCT_FIELD_NAMES  # noqa: E402
from sdsbench.schema import PredictionSet  # noqa: E402

OUT = ROOT / "farit/results/sds_accepted_review_20261107"
SNAPSHOT = OUT / "snapshot"
SOURCE = ROOT / "farit/results/bbox_negative_controls_20261105.json"
SEED = 20261107
SAMPLE_SIZE = 20
DEV = {f"sds_{n:02}.pdf" for n in range(1, 21)}
DISPUTED = [
    ("sds_18.pdf", "substance_or_mixture"),
    ("sds_18.pdf", "flash_point"),
    ("sds_19.pdf", "substance_or_mixture"),
    ("sds_04.pdf", "substance_or_mixture"),
    ("sds_12.pdf", "supplier_name"),
    ("sds_09.pdf", "substance_or_mixture"),
    ("sds_11.pdf", "molecular_weight"),
    ("sds_20.pdf", "substance_or_mixture"),
]


def digest(data):
    return sha256(data).hexdigest()


def frozen_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Refusing to overwrite frozen artifact {path}")
        return
    path.write_bytes(data)


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def export_case(case_id, key, gold, predictions, evaluations):
    document, name = key
    field = gold[document].fields[name]
    prediction = predictions[document].fields.get(name)
    evaluation = evaluations[key]
    return {
        "id": case_id, "document": document, "field": name,
        "prediction": prediction.model_dump(mode="json") if prediction else None,
        "citations": [item.model_dump(mode="json") for item in prediction.cited_spans] if prediction else [],
        "gold": {
            "state": field.state.value, "value": field.value, "kind": field.derivation.value,
            "rule": field.rule, "note": field.note, "ambiguous": field.ambiguous,
            "targets": [asdict(item) for item in field.gold_targets],
        },
        "original_axes": evaluation["old_axes"],
        "original_joint": evaluation["old_joint"],
        "ocr_strict_bbox": evaluation["bbox"]["ocr_strict"],
        "ocr_strict_joint": evaluation["joint"]["ocr_strict"],
    }


def main():
    raw = SOURCE.read_bytes()
    evaluation = json.loads(raw)
    proof = json.loads((ROOT / "farit/logs/TASK-042/verification.json").read_text())
    assert evaluation["split"] == "dev" and evaluation["method"] == "M4"
    assert proof["result_sha256"] == digest(raw)
    for path, expected in evaluation["source_hashes"].items():
        assert digest((ROOT / path).read_bytes()) == expected, path

    resolved = annotations.load_gold(split="dev")
    assert {item.document for item in resolved} == DEV
    records = [asdict(item) for item in resolved]
    assert digest(json.dumps(records, sort_keys=True).encode()) == evaluation["resolved_dev_gold_sha256"]
    assert len(evaluation["rows"]) == 140
    assert sum(item.fields[field].state.requires_evidence and bool(item.fields[field].gold_targets)
               for item in resolved for field in PRODUCT_FIELD_NAMES) == 134
    gold = {item.document: item for item in resolved}

    predicted_path = ROOT / "farit/data/predictions/s4_M4_ocr.json"
    predictions = PredictionSet.load(predicted_path)
    assert predictions.split == "dev" and set(predictions.document_names) == DEV
    assert predictions.configuration.get("layer") == "ocr"
    by_document = predictions.by_document()

    rows = {(row["document"], row["field"]): row for row in evaluation["rows"]}
    eligible = sorted(key for key, row in rows.items() if row["joint"]["ocr_strict"] is True)
    assert len(eligible) == 73
    chosen = random.Random(SEED).sample(eligible, SAMPLE_SIZE)
    random_cases = [
        export_case(f"R{index:02}", key, gold, by_document, rows)
        for index, key in enumerate(chosen, 1)
    ]
    disputed_cases = [
        export_case(f"D{index:02}", key, gold, by_document, rows)
        for index, key in enumerate(DISPUTED, 1)
    ]
    snapshots = {
        "gold_dev_v1.3.json": json_bytes({"documents": records}),
        "predictions_M4_ocr_dev.json": predicted_path.read_bytes(),
        "exp09_evaluation_dev.json": raw,
    }
    for name in ("run_bbox_negative_controls.py", "bbox_reference_projection.py"):
        snapshots[f"scoring/{name}"] = (ROOT / "farit/src/analysis" / name).read_bytes()
    for name, content in snapshots.items():
        frozen_write(SNAPSHOT / name, content)
    selection = {
        "split": "dev", "method": "M4", "layer": "ocr", "evaluation": "EXP-09 / ocr_strict",
        "pool": [{"document": doc, "field": field} for doc, field in eligible],
        "sampling": {
            "unit": "document × product field", "size": SAMPLE_SIZE, "seed": SEED,
            "algorithm": "Python 3.11 random.Random(seed).sample(sorted_pool, size)",
            "replacement": False, "targeted_overlap": "Retain in both groups, review once if needed.",
        },
        "random": random_cases, "disputed": disputed_cases,
    }
    frozen_write(OUT / "selection.json", json_bytes(selection))
    manifest = {
        "date": "2026-11-07", "split": "dev", "gold_version": "v1.3",
        "canonical_gold": "data/annotations/gold.json",
        "repository_head_at_freeze": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "resolved_dev_gold_sha256": evaluation["resolved_dev_gold_sha256"],
        "exp09_sha256": digest(raw), "eligible_joint_passes": len(eligible),
        "source_hashes_from_exp09": evaluation["source_hashes"],
        "snapshot_sha256": {name: digest(content) for name, content in snapshots.items()},
        "selection_sha256": digest((OUT / "selection.json").read_bytes()),
    }
    frozen_write(OUT / "freeze_manifest.json", json_bytes(manifest))
    print(f"{len(eligible)} eligible · {len(random_cases)} random · {len(disputed_cases)} disputed")
    print("Random cases in draw order:")
    for case in random_cases:
        print(case["id"], case["document"], case["field"], case["prediction"]["state"])
    print("Overlap:", sorted(set(chosen).intersection(DISPUTED)))


if __name__ == "__main__":
    main()
