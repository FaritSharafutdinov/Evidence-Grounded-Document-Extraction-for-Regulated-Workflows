"""Combine the scoped source readings while retaining the frozen cohort."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "farit/logs/TASK-047"
REVIEW = ROOT / "farit/results/sds_accepted_review_20261107"
OUT = REVIEW / "full_source_review_20261108.json"
STATUSES = {
    "supported", "conditional_rule", "not_found_in_text", "source_weak",
    "policy_uncertain", "needs_review", "unsupported", "valid_alternative",
}


def load(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    manifest_path = REVIEW / "freeze_manifest.json"
    manifest = load(manifest_path)
    selection = load(REVIEW / "selection.json")
    bundle = load(LOG / "all_cases.json")
    assert manifest["split"] == selection["split"] == bundle["split"] == "dev"
    assert digest(REVIEW / "selection.json") == manifest["selection_sha256"]
    for name, expected in manifest["snapshot_sha256"].items():
        assert digest(REVIEW / "snapshot" / name) == expected
    records = bundle["records"]
    by_id = {record["id"]: record for record in records}
    pool = {(record["document"],record["field"]) for record in selection["pool"]}
    assert len(records) == len(by_id) == 78
    assert {(r["document"],r["field"]) for r in records if r["accepted"]} == pool
    assert [r["id"] for r in sorted(records,key=lambda r:r["id"]) if r["random_sample"]] == [
        r["id"] for r in selection["random"]
    ]

    readings = {}
    source_hashes = {}
    for index in (1,2,3):
        path = LOG / f"reader-{index}.json"
        reviewed = load(path)["cases"]
        assert {item["id"] for item in reviewed} == {
            item["id"] for item in load(LOG / f"blind_{index}.json")["cases"]
        }
        assert len(reviewed) == 26
        source_hashes[path.name] = digest(path)
        for note in reviewed:
            assert note["id"] not in readings
            assert note["status"] in STATUSES
            assert note["source_fact"] and note["reasoning"] and note["pages"]
            readings[note["id"]] = note
    assert set(readings) == set(by_id)
    k3_path = LOG / "k3_review.json"
    k3 = load(k3_path)
    source_hashes[k3_path.name] = digest(k3_path)
    assert set(k3["overrides"]) <= set(by_id)
    question_for = {}
    for question in k3["questions"]:
        for case_id in question["cases"]:
            assert case_id in by_id and case_id not in question_for
            question_for[case_id] = question["id"]

    bindings = load(LOG / "source_bindings.json")
    assert set(bindings["by_case"]) == set(by_id)
    cases = []
    for case in records:
        case_id = case["id"]
        note = {**readings[case_id], **k3["overrides"].get(case_id,{})}
        assert note["status"] in STATUSES
        source = bindings["by_case"][case_id]
        assert all(isinstance(p,int) and 1 <= p <= source["ocr_pages"] for p in note["pages"])
        question = question_for.get(case_id)
        if note["status"] in {"source_weak","policy_uncertain","needs_review","unsupported"}:
            assert question, case_id
        cases.append({
            **case, "review": note, "followup": question, "source_binding": source,
            "k3_adjusted": case_id in k3["overrides"],
        })
    accepted = [case for case in cases if case["accepted"]]
    counts = {
        "accepted": len(accepted), "random_sample": sum(r["random_sample"] for r in cases),
        "targeted": sum(r["targeted_id"] is not None for r in cases),
        "unique_cases": len(cases), "accepted_status": dict(Counter(r["review"]["status"] for r in accepted)),
        "cases_for_followup": sum(r["followup"] is not None for r in cases),
        "questions": len(k3["questions"]),
        "accepted_citations": sum(len(r["citations"]) for r in accepted),
        "ocr_citation_binding": bindings["accepted_citation_binding_counts"],
    }
    OUT.write_text(json.dumps({
        "scope": "preliminary AI source review; human adjudication separate",
        "split": "dev", "method": "M4", "layer": "ocr", "evaluation": "EXP-09 / ocr_strict",
        "freeze_sha256": digest(manifest_path), "selection_sha256": manifest["selection_sha256"],
        "review_input_hashes": source_hashes, "counts": counts, "questions": k3["questions"], "cases": cases,
    }, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(counts, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
