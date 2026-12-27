"""Recount the supervisor's verifier comparison from frozen dev case ledgers."""

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "farit/logs/TASK-055"
SNAP = ROOT / "farit/results/sds_accepted_review_20261107/snapshot"
EXPERIMENTS = {
    "EXP-11": ("EXP-11-sds-semantic-verification", "TASK-051", "all"),
    "EXP-12": ("EXP-12-frozen-verifier-transfer", "TASK-052", "standard"),
}
MODELS = ("qwen35_2b", "qwen25_7b")
LABELS = ("SUPPORTED", "UNSUPPORTED", "REVIEW")
KEYS = {"verdict", "evidence_owner", "reason"}


def load(path):
    return json.loads(path.read_text())


def decoded_response(raw):
    body = raw.strip()
    marker = chr(96) * 3
    if body.startswith(marker) and body.endswith(marker):
        body = body[3:-3].removeprefix("json").strip()
    try:
        decoded = json.loads(body)
    except json.JSONDecodeError:
        return "REVIEW", "REVIEW", False
    if not isinstance(decoded, dict) or decoded.get("verdict") not in LABELS:
        return "REVIEW", "REVIEW", False
    verdict = decoded["verdict"]
    valid = decoded.keys() == KEYS and all(isinstance(v, str) and v.strip() for v in decoded.values())
    return verdict if valid else "REVIEW", verdict, valid


def matrix(ids, reference, verdicts):
    counts = Counter((reference[cid]["verdict"], verdicts[cid]) for cid in ids)
    return {expected: {verdict: counts[expected, verdict] for verdict in LABELS} for expected in LABELS[:2]}


def count_verdicts(ids, verdicts):
    counts = Counter(verdicts[cid] for cid in ids)
    return {label: counts[label] for label in LABELS}


def main():
    frozen_replay = load(SNAP / "exp09_evaluation_dev.json")
    assert frozen_replay["split"] == "dev"
    by_field = {(r["document"], r["field"]): r for r in frozen_replay["rows"]}
    assert len(by_field) == 140
    supported_baseline = {k for k, r in by_field.items() if r["joint"]["ocr_strict"] is True}
    assert len(supported_baseline) == 73
    combined_cost = {model: Counter() for model in MODELS}
    output = {}
    for exp, (directory, task, main_slice) in EXPERIMENTS.items():
        results_dir = ROOT / "farit/experiments" / directory
        run_dir = ROOT / "farit/logs" / task
        protocol = run_dir / "protocol.json"
        protocol_digest = hashlib.sha256(protocol.read_bytes()).hexdigest()
        for path, digest in load(protocol)["artifacts"].items():
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
        reference = {r["case_id"]: r for r in load(results_dir / "reference.json")}
        cases = {r["case_id"]: r for r in load(results_dir / "cases.json")}
        assert reference.keys() == cases.keys()
        ledger = load(run_dir / "rules.json")
        verdicts = {method: {cid: d["verdict"] for cid, d in rows.items()} for method, rows in ledger.items()}
        original = load(results_dir / "results.json")
        relaxed = {}
        costs = {}
        for model in MODELS:
            strict = {}
            relaxed[model] = {}
            invalid = 0
            for cid in reference:
                response = load(run_dir / model / "responses" / f"{cid}.json")
                assert response["case_id"] == cid and response["protocol_sha256"] == protocol_digest
                verdict, readable, valid = decoded_response(response["raw_text"])
                strict[cid] = verdict
                relaxed[model][cid] = readable
                invalid += not valid
            verdicts[model] = strict
            raw_rows = [load(path) for path in (run_dir / model / "responses").glob("*.json")]
            assert len(raw_rows) == len(reference)
            cost = {
                "calls": len(raw_rows),
                "prompt_tokens": sum(r["prompt_tokens"] for r in raw_rows),
                "generation_tokens": sum(r["generation_tokens"] for r in raw_rows),
                "run_wall_s": load(run_dir / model / "complete.json")["run_wall_s"],
                "invalid_output": invalid,
            }
            assert all(cost[k] == original["cost"][model][k] for k in cost)
            costs[model] = cost
            combined_cost[model].update(cost)

        primary = [cid for cid, r in reference.items() if main_slice == "all" or r["context_mode"] == "standard"]
        saved = [cid for cid, r in reference.items() if r["origin"].startswith("saved")]
        answer_cohorts = {"correct_with_sufficient_citation": [], "correct_with_insufficient_citation": [],
                          "legacy_state_or_value_mismatch": []}
        for cid in saved:
            case = cases[cid]
            key = case["document"], case["field"]
            old = by_field[key]
            assert old["old_axes"]["support"] == "satisfied"
            assert (key in supported_baseline) == (reference[cid]["origin"] != "saved_support_pass")
            correct = all(old["old_axes"][axis] == "satisfied" for axis in ("state", "value"))
            if correct:
                suffix = "sufficient" if reference[cid]["verdict"] == "SUPPORTED" else "insufficient"
                name = f"correct_with_{suffix}_citation"
            else:
                name = "legacy_state_or_value_mismatch"
            answer_cohorts[name].append(cid)

        strict_counts = {m: matrix(primary, reference, v) for m, v in verdicts.items()}
        for method, counts in strict_counts.items():
            assert counts == original["counts"][method][main_slice]
        saved_negative = [cid for cid in saved if reference[cid]["verdict"] == "UNSUPPORTED"]
        # REF's reference status depends on the product-name contract.
        confirmed = [cid for cid in saved_negative if cid != "REF-saved"]
        output[exp] = {
            "primary_strict": strict_counts,
            "primary_verdict_only_rescore": {m: matrix(primary, reference, v) for m, v in relaxed.items()},
            "saved_cohorts": answer_cohorts,
            "saved_dispositions": {m: {name: count_verdicts(ids, v) for name, ids in answer_cohorts.items()}
                                   for m, v in verdicts.items()},
            "source_confirmed_saved_negative_ids": confirmed,
            "source_confirmed_saved_negative_dispositions": {m: count_verdicts(confirmed, v) for m, v in verdicts.items()},
            "source_confirmed_saved_negative_verdict_only": {m: count_verdicts(confirmed, v) for m, v in relaxed.items()},
            "cost": costs,
        }

    result = {"experiments": output, "combined_model_cost": combined_cost,
              "new_model_calls": 0, "api_charges_usd": 0}
    path = LOG / "verifier-closeout.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
