"""Build the portable 13 November supervisor progress report from dev records."""
from collections import Counter
import base64
import csv
import hashlib
import html
import json
from pathlib import Path
import re

import pymupdf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FARIT = ROOT / "farit"
RESULTS = FARIT / "results"
REVIEW = RESULTS / "sds_accepted_review_20261107"
LOG = FARIT / "logs"
OUT = RESULTS / "share_20261113/sds_evidence_evaluation_progress.html"
LABELS = ("SUPPORTED", "UNSUPPORTED", "REVIEW")
METHODS = {
    "legacy": "Legacy support", "rules": "Simple rules",
    "qwen35_2b": "Qwen3.5 2B", "qwen25_7b": "Qwen2.5 7B",
}


def load(path):
    return json.loads(path.read_text())


def png(data):
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def crop(doc, page, terms, dev):
    assert doc in dev
    with pymupdf.open(ROOT / "documents" / doc) as pdf:
        source = pdf[page - 1]
        hits = [source.search_for(term) for term in terms]
        assert all(hits) and len(hits[0]) == 1, (doc, page, terms)
        region = pymupdf.Rect()
        for items in hits:
            anchor = hits[0][0]
            region |= min(items, key=lambda item: abs(item.y0 - anchor.y0))
        region.x0 -= 8
        region.x1 += 10
        region.y0 -= 2
        region.y1 += 3
        return png(source.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=region, alpha=False).tobytes("png"))


def table(key, caption, headers, rows):
    header = "".join(f'<th scope="col">{html.escape(str(v))}</th>' for v in headers)
    body = []
    for name, *values in rows:
        cells = "".join(f"<td>{html.escape(str(value))}</td>" for value in values)
        body.append(f'<tr><th scope="row">{html.escape(str(name))}</th>{cells}</tr>')
    return (f'<div class="table-wrap" role="region" tabindex="0" aria-label="{html.escape(caption)}">'
            f'<table id="{key}"><caption>{html.escape(caption)}</caption><thead><tr>{header}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def keyed(rows):
    return {(row["document"], row["field"]) for row in rows}


def fraction(k, n):
    return f"{k}/{n}"


def geometry(dev):
    exp09 = load(RESULTS / "bbox_negative_controls_20261105.json")
    exp10 = load(RESULTS / "bbox_boundary_owner_controls_20261107.json")
    fields = exp09["rows"]
    assert exp09["split"] == exp10["split"] == "dev"
    assert {row["document"] for row in fields} == dev and len(fields) == len(keyed(fields))
    cohort = [row for row in fields if row["cohort"]]
    baseline, current = "native_strict", "ocr_strict"
    box_rows = []
    for key, label in [(baseline, "Native strict"), ("native_relaxed", "Native relaxed"),
                       (current, "OCR strict"), ("ocr_token_guard", "OCR token guard")]:
        counts = Counter(row["joint"][key] for row in fields)
        box_rows.append((label, counts[True], counts[False], counts[None],
                         fraction(sum(row["joint"][key] is True for row in cohort), len(cohort))))
    transitions = Counter((row["joint"][baseline], row["joint"][current]) for row in fields)
    cuts = [row for row in exp09["geometry_controls"] if row["kind"].startswith("clip_")]
    oversized = [row for row in exp09["geometry_controls"] if row["kind"] == "oversized"]
    negations = exp09["negation_controls"]
    cross = [row for row in exp09["ownership_controls"] if not row["expected"]]
    same = [pair for row in exp10["ownership"] for pair in row["pairs"] if not pair["expected"]]
    neighbors = exp10["geometry"]
    assert all({row["document"] for row in rows} <= dev for rows in
               [cuts, oversized, negations, cross, exp10["ownership"], neighbors])
    control_rows = [
        ("Whole-word clipping", len(cuts), fraction(sum(row["criteria"][current] for row in cuts), len(cuts)),
         f'{fraction(sum(row["criteria"]["ocr_token_guard"] for row in cuts), len(cuts))} pass the token guard.'),
        ("Negation removed from submitted text, bbox fixed", len(negations),
         f'{fraction(sum(row["axes"]["bbox"] == "satisfied" for row in negations), len(negations))} pass bbox',
         f'{fraction(sum(row["joint"] for row in negations), len(negations))} pass joint. Verbatim and support reject the altered citations.'),
        ("Gross oversized boxes", len(oversized), fraction(sum(row["criteria"][current] for row in oversized), len(oversized)),
         "Complete coverage with an area above twice the reference mechanically fails the OCR IoU cutoff."),
        ("Adjacent field added near the cutoff", len(neighbors),
         fraction(sum(row["criteria"][current] for row in neighbors), len(neighbors)),
         f'{fraction(sum(row["criteria"]["ocr_token_guard"] for row in neighbors), len(neighbors))} also pass the token guard.'),
        ("Wrong-owner swaps on different pages", len(cross),
         f'{fraction(sum(row["scoped_joint"] for row in cross), len(cross))} pass scoped joint',
         f'{fraction(sum(row["scoped_axes"]["support"] == "satisfied" for row in cross), len(cross))} pass legacy support.'),
        ("Wrong-owner swaps on the same page", len(same),
         f'{fraction(sum(row["joint"] for row in same), len(same))} pass scoped joint',
         f'{fraction(sum(row["axes"]["support"] == "satisfied" for row in same), len(same))} pass legacy support.'),
    ]
    return fields, {
        "COHORT": box_rows[2][4],
        "BOX_TABLE": table("box-results", f"Fixed M4/OCR outputs on {len(fields)} dev fields",
                           ["Reference and criterion", "Pass", "Fail", "Unresolved", "Recovered bbox-only"], box_rows),
        "KEPT": transitions[True, True], "UNCHANGED_FAIL": transitions[False, False],
        "CONTROL_TABLE": table("controls", "Negative controls on saved source regions and claims",
                               ["Control", "Cases", "OCR evaluation outcome", "Diagnostic result"], control_rows),
    }


def review_values(dev, fields):
    selection = load(REVIEW / "selection.json")
    review = load(REVIEW / "full_source_review_20261108.json")
    random, disputed = (keyed(selection[key]) for key in ("random", "disputed"))
    accepted = {(row["document"], row["field"]) for row in fields if row["joint"]["ocr_strict"]}
    assert selection["split"] == review["split"] == "dev"
    assert random <= accepted and keyed(review["cases"]) == accepted | disputed
    candidate = load(REVIEW / "scoped_dev_v1.4_candidate.json")
    assert candidate["split"] == "dev" and {row["document"] for row in candidate["targets"]} <= dev
    predictions = load(REVIEW / "snapshot/predictions_M4_ocr_dev.json")
    assert predictions["configuration"]["split"] == "dev"
    assert {row["document"] for row in predictions["documents"]} == dev
    targets = {(row["document"], row["owner"], row["field"]) for row in candidate["targets"]}
    saved = {(row["document"], "product", field) for row in predictions["documents"] for field in row["fields"]}
    components = {row for row in targets if row[1] != "product"}
    assert targets - saved == components
    a03 = next(row for row in fields if (row["document"], row["field"]) == ("sds_01.pdf", "molecular_weight"))
    metric = a03["groups"][0]["targets"][0]["ocr_metrics"]
    assert a03["joint"]["ocr_strict"] and not a03["joint"]["native_strict"] and metric["ocr"]["coverage"] == 1.0
    return {
        "REVIEW_RANDOM": len(random), "PASSES": len(accepted), "REVIEW_DISPUTED": len(disputed),
        "REVIEW_OVERLAP": len(disputed & random), "REVIEW_TOTAL": len(keyed(review["cases"])),
        "A03_COVERAGE": f'{metric["native"]["coverage"]:.2%}', "TARGETS": len(targets),
        "COMPONENTS": len(components), "MATCHED": len(saved & targets),
    }


def strict(raw):
    raw = raw.strip()
    fence = chr(96) * 3
    if raw.startswith(fence) and raw.endswith(fence):
        raw = raw[3:-3].removeprefix("json").strip()
    try:
        record = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if (isinstance(record, dict) and set(record) == {"verdict", "evidence_owner", "reason"}
        and all(isinstance(value, str) and value.strip() for value in record.values())
        and record["verdict"] in LABELS):
        return record["verdict"]
    return None


def excerpt(case):
    return html.escape(json.dumps({k: case[k] for k in ("owner", "field", "claim", "citations")},
                                  indent=2, ensure_ascii=False))


def verifier_values(dev):
    closeout = load(LOG / "TASK-055/verifier-closeout.json")
    experiments = {}
    verifier_rows = []
    rule_cost = Counter()
    for tag, suffix in [("EXP-11", "sds-semantic-verification"), ("EXP-12", "frozen-verifier-transfer")]:
        path = FARIT / f"experiments/{tag}-{suffix}"
        inputs = {row["case_id"]: row for row in load(path / "cases.json")}
        assert {row["document"] for row in inputs.values()} <= dev
        references = load(path / "reference.json")
        primary = [row for row in references if row.get("context_mode", "standard") == "standard"]
        assert {row["case_id"] for row in references} == inputs.keys()
        experiments[tag] = (inputs, references, primary)
        saved_result = load(path / "results.json")
        predictions = saved_result["predictions"]
        for key in ("legacy", "rules"):
            rule_cost[key] += saved_result["cost"][key]["wall_s"]
        for key, label in METHODS.items():
            result = Counter((row["verdict"], predictions[key][row["case_id"]]["verdict"]) for row in primary)
            n_pos, n_neg = [sum(result[expected, verdict] for verdict in LABELS) for expected in LABELS[:2]]
            verifier_rows.append((f"{tag} · {label}", fraction(result["SUPPORTED", "SUPPORTED"], n_pos),
                                  fraction(result["UNSUPPORTED", "SUPPORTED"], n_neg),
                                  fraction(result["SUPPORTED", "UNSUPPORTED"], n_pos),
                                  f'{result["SUPPORTED", "REVIEW"]} / {result["UNSUPPORTED", "REVIEW"]}'))
    pilot_cases, pilot_refs, _ = experiments["EXP-11"]
    transfer_cases, transfer_refs, transfer_primary = experiments["EXP-12"]
    saved_rows = []
    for key, label in METHODS.items():
        exp11, exp12 = (closeout["experiments"][tag] for tag in ("EXP-11", "EXP-12"))
        groups = [exp11["saved_dispositions"][key]["correct_with_sufficient_citation"],
                  exp11["saved_dispositions"][key]["correct_with_insufficient_citation"],
                  exp12["saved_dispositions"][key]["correct_with_sufficient_citation"],
                  exp12["source_confirmed_saved_negative_dispositions"][key]]
        saved_rows.append((label, *(" / ".join(str(counts[v]) for v in LABELS) for counts in groups)))

    format_rows = []
    for title, path in [("Original", LOG / "TASK-052/qwen35_2b"), ("Compact JSON", LOG / "TASK-056"),
                        ("Indented JSON (post hoc)", LOG / "TASK-056/indented")]:
        responses = {r["case_id"]: load(path / "responses" / f'{r["case_id"]}.json') for r in transfer_refs}
        verdicts = {case_id: strict(response["raw_text"]) for case_id, response in responses.items()}
        matrix = Counter((r["verdict"], verdicts[r["case_id"]] or "REVIEW") for r in transfer_primary)
        counts = Counter(r["verdict"] for r in transfer_primary)
        format_rows.append((title, fraction(sum(v is not None for v in verdicts.values()), len(transfer_refs)),
                            fraction(matrix["SUPPORTED", "SUPPORTED"], counts["SUPPORTED"]),
                            fraction(matrix["SUPPORTED", "UNSUPPORTED"], counts["SUPPORTED"]),
                            fraction(matrix["UNSUPPORTED", "SUPPORTED"], counts["UNSUPPORTED"])))

    cost_rows = [(METHODS[key], 0, 0, 0, f"{seconds:.3f}") for key, seconds in rule_cost.items()]
    totals = [0.0, 0.0]
    for label, group, run_dirs in [
        ("Qwen3.5 2B · EXP-11 and EXP-12", 0, ["TASK-051/qwen35_2b", "TASK-052/qwen35_2b"]),
        ("Qwen2.5 7B · EXP-11 and EXP-12", 0, ["TASK-051/qwen25_7b", "TASK-052/qwen25_7b"]),
        ("Qwen3.5 2B · Compact JSON", 1, ["TASK-056"]),
        ("Qwen3.5 2B · Indented JSON", 1, ["TASK-056/indented"]),
    ]:
        completions = [load(LOG / name / "complete.json") for name in run_dirs]
        wall = sum(item["run_wall_s"] for item in completions)
        responses = [load(LOG / name / "responses" / f"{cid}.json")
                     for name, run in zip(run_dirs, completions) for cid in run["case_ids"]]
        totals[group] += wall
        cost_rows.append((label, len(responses), f'{sum(r["prompt_tokens"] for r in responses):,}',
                          f'{sum(r["generation_tokens"] for r in responses):,}', f"{wall:.1f}"))
    assert closeout["api_charges_usd"] == 0
    return {
        "MAIN_N": len(transfer_primary), "PILOT_N": len(pilot_refs),
        "CONTEXT_N": len(transfer_refs) - len(transfer_primary), "RULES_FALSE": verifier_rows[5][2],
        "VERIFIER_TABLE": table("verifier-results", "Verification verdicts on the main inputs",
                                ["Case set and method", "Supported pairs kept", "Unsupported pairs accepted",
                                 "Supported pairs rejected", "Review (supported / unsupported)"], verifier_rows),
        "SAVED_TABLE": table("saved-results", "Accept / reject / review on saved predictions",
                              ["Method", "EXP-11 · sufficient (7)", "EXP-11 · insufficient (4)",
                               "EXP-12 · sufficient (1)", "EXP-12 · clear insufficient (5)"], saved_rows),
        "FORMAT_TABLE": table("format-results", "Qwen3.5 format diagnostics",
                               ["Decoder", "Valid outputs (all requests)", "Supported kept (main)",
                                "Supported rejected (main)", "Unsupported accepted (main)"], format_rows),
        "COST_TABLE": table("cost-results", "Recorded local verification cost",
                             ["Run", "Generations", "Input tokens", "Output tokens", "Wall time (s)"], cost_rows),
        "ORIGINAL_TOTAL": f"{totals[0]:.1f}", "FORMAT_TOTAL": f"{totals[1]:.1f}",
        "PREP_TOTAL": f'{load(LOG / "TASK-051/prepare_timing.json")["common_build_and_rule_wall_s"] + load(LOG / "TASK-052/prepare_timing.json")["wall_s"]:.3f}',
        "A03_INPUT": excerpt(pilot_cases["A03"]), "A03_FORM_INPUT": excerpt(pilot_cases["A03-form"]),
        "CAS_INPUT": excerpt(transfer_cases["CAS-saved"]),
        "CAS_RAW": html.escape(load(LOG / "TASK-052/qwen35_2b/responses/CAS-saved.json")["raw_text"]),
        "CAS_INDENTED": html.escape(load(LOG / "TASK-056/indented/responses/CAS-saved.json")["raw_text"]),
    }


def main():
    with (ROOT / "data/manifest.csv").open() as file:
        dev = {row["document"] for row in csv.DictReader(file) if row["split"] == "dev"}
    fields, stats = geometry(dev)
    values = {
        **stats, **review_values(dev, fields), **verifier_values(dev),
        "STYLE": (HERE / "style.css").read_text(),
        "CLIP_FIG": png((RESULTS / "bbox_controls_figures_20261105/flash-point-controls.png").read_bytes()),
        "VOC_FIG": crop("sds_01.pdf", 4, ["Average molecular weight", "Volatile organic compounds",
                                       "this product has the following characteristics", "Not relevant"], dev),
        "MIXTURE_FIG": crop("sds_01.pdf", 1, ["Chemical description: Mixture of substances"], dev),
        "CAS_FIG": crop("sds_09.pdf", 3, ["sodium chloride", "Substance name", "CAS No.", "7647-14-5"], dev),
    }
    text = (HERE / "report.html").read_text()
    assert set(re.findall(r"@@([A-Z0-9_]+)@@", text)) == values.keys()
    report = re.sub(r"@@([A-Z0-9_]+)@@", lambda match: str(values[match[1]]), text)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(report, encoding="utf-8")
    print(OUT, hashlib.sha256(report.encode()).hexdigest())


if __name__ == "__main__":
    main()
