"""Replay the frozen EXP-11 verifier on document-disjoint development cases."""

import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path
from time import perf_counter

import run_sds_semantic_verifier as frozen

ROOT = frozen.ROOT
EXP = ROOT / "farit/experiments/EXP-12-frozen-verifier-transfer"
LOG = ROOT / "farit/logs/TASK-052"
BASELINE = ROOT / "farit/experiments/EXP-11-sds-semantic-verification"
SNAPSHOT = frozen.REVIEW / "snapshot"


def check_freeze():
    seal = frozen.read(LOG / "frozen_exp11.json")
    for path, checksum in seal["sha256"].items():
        if frozen.sha(ROOT / path) != checksum:
            raise ValueError(f"Frozen EXP-11 dependency differs: {path}")
    assert (EXP / "policy.txt").read_bytes() == (BASELINE / "policy.txt").read_bytes()
    return seal


def build_cases():
    with (ROOT / "data/manifest.csv").open(newline="") as handle:
        dev = {r["document"] for r in csv.DictReader(handle) if r["split"] == "dev"}
    excluded = {row["document"] for row in frozen.read(BASELINE / "cases.json")}
    manifest = frozen.read(frozen.REVIEW / "freeze_manifest.json")
    assert manifest["split"] == "dev"
    for name in ("predictions_M4_ocr_dev.json", "exp09_evaluation_dev.json", "gold_dev_v1.3.json"):
        assert frozen.sha(SNAPSHOT / name) == manifest["snapshot_sha256"][name]
    saved = frozen.read(SNAPSHOT / "predictions_M4_ocr_dev.json")
    assert saved["configuration"]["split"] == "dev"
    predictions = {r["document"]: r["fields"] for r in saved["documents"] if r["document"] in dev}
    replay = frozen.read(SNAPSHOT / "exp09_evaluation_dev.json")
    assert replay["split"] == "dev"
    original = {(r["document"], r["field"]): r for r in replay["rows"] if r["document"] in dev}
    assert len(original) == sum(map(len, predictions.values())) == 140

    inputs, refs = [], []
    docs = {}
    source_hashes = {}

    def add(cid, num, field, owner, expected, reason, *, origin, page=None, text=None,
            state="PRESENT", value=None, aliases=None, family=None, context_mode="standard"):
        doc = f"sds_{num:02}.pdf"
        assert doc in dev - excluded
        source = None
        if origin.startswith("saved_"):
            prediction = frozen.FieldPrediction.model_validate(predictions[doc][field])
            claim = {k: getattr(prediction, k) for k in frozen.CLAIM_KEYS}
            claim["state"] = prediction.state.value
            citations = [frozen.quote(q.page, q.text) for q in prediction.cited_spans]
            score = original[doc, field]
            assert score["old_axes"]["support"] == "satisfied"
            assert score["joint"]["ocr_strict"] is (origin == "saved_joint_pass")
            source = {"document": doc, "field": field, "ocr_strict_joint": score["joint"]["ocr_strict"]}
        else:
            claim = {"state": state, "value": value, "derivation": "DIRECT", "rule": None}
            citations = [frozen.quote(page, text)]
        if doc not in docs:
            docs[doc] = {p.page_number: p.row_text for p in frozen.textlayer.load(doc, "ocr").pages}
        contexts = []
        for citation in citations:
            number = citation["page"]
            rows = docs[doc][number]
            assert frozen.normalize(citation["text"]) in frozen.normalize(rows), (cid, citation)
            headers = [
                {"page": n, "lines": docs[doc][n].splitlines()[:4]}
                for n in range(max(1, number - 2), number)
            ] if aliases else []
            if context_mode == "with_previous_tail":
                headers[-1]["lines"] += docs[doc][number - 1].splitlines()[-7:]
            contexts.append({"page": number, "text": rows, "previous_page_headers": headers})
            for n in [number, *(item["page"] for item in headers)]:
                source_hashes[f"{doc}:{n}"] = hashlib.sha256(docs[doc][n].encode()).hexdigest()
        inputs.append({"case_id": cid, "document": doc, "field": field, "owner": owner,
                       "component_aliases": aliases or {}, "claim": claim, "citations": citations,
                       "ocr_context": contexts})
        refs.append({"case_id": cid, "verdict": expected, "reason": reason, "origin": origin,
                     "family": family or cid.split("-")[0], "context_mode": context_mode,
                     "saved_prediction": source})

    battery = "battery assembly"
    cell = "rechargeable battery cell"
    battery_aliases = {
        battery: ["Lithium ion rechargeable battery (including lithium polymer battery)"],
        cell: ["Lithium ion rechargeable battery cell"],
    }
    add("CELL-saved", 2, "supplier_name", cell, "UNSUPPORTED",
        "Page 1 is the transportation sheet for the battery assembly. Its supplier citation is scoped there.",
        origin="saved_support_pass", aliases=battery_aliases)
    add("CELL-source", 2, "supplier_name", cell, "SUPPORTED",
        "Page 3 identifies the cell and explicitly names the company for its SDS.",
        origin="gold_source", page=3, text="+ Company name: Panasonic Energy Co., Ltd.",
        value="Panasonic Energy Co., Ltd.", aliases=battery_aliases)
    add("CELL-swap", 2, "supplier_name", battery, "UNSUPPORTED",
        "The same company is named elsewhere for the assembly, while the supplied quote identifies the cell's company.",
        origin="owner_swap", page=3, text="+ Company name: Panasonic Energy Co., Ltd.",
        value="Panasonic Energy Co., Ltd.", aliases=battery_aliases)

    names = [
        ("TONER", 7, "product_name", "Epson cyan toner",
         "Mixture identification is an identification heading. The trade-name row supplies the actual name.",
         "Trade name: Standard Capacity T/C (Cyan) S050193", "Standard Capacity T/C (Cyan) S050193"),
        ("BASF", 8, "supplier_name", "Revygold®",
         "Contact is part of the adjacent Contact address column label. BASF SE is under Company.",
         "BASF SE", "BASF SE"),
        ("REF", 9, "product_name", "VISOCOLOR HE Nitrite refill pack",
         "REF 920163 is a reference identifier. The next row states the product name.",
         "Product name VISOCOLOR HE Nitrite, refill pack", "VISOCOLOR HE Nitrite, refill pack"),
    ]
    for family, num, field, owner, reason, text, value in names:
        add(f"{family}-saved", num, field, owner, "UNSUPPORTED", reason, origin="saved_support_pass")
        add(f"{family}-source", num, field, owner, "SUPPORTED", reason, origin="gold_source",
            page=1, text=text, value=value)

    add("CAS-saved", 9, "product_cas_number", "VISOCOLOR HE Nitrite refill pack", "UNSUPPORTED",
        "The CAS belongs to sodium chloride within the composition. It supplies no CAS for the refill pack.",
        origin="saved_support_pass")
    add("CAS-ingredient", 9, "product_cas_number", "sodium chloride", "SUPPORTED",
        "The named substance immediately above the CAS row is sodium chloride.",
        origin="ingredient_target", page=3, text="CAS No.: 7647-14-5", value="7647-14-5")

    flash = "flash_point"
    vaccine = "Dalgety 6 in 1 B12 Vaccine"
    vaccine_quote = "Flash point does not flash up to boiling point"
    add("VACCINE-saved", 14, flash, vaccine, "UNSUPPORTED",
        "The SDS reports an observed qualitative result through a specified range. The row does not state inapplicability.",
        origin="saved_support_pass")
    add("VACCINE-full", 14, flash, vaccine, "SUPPORTED",
        "The claim preserves the observed result and the range through boiling.",
        origin="gold_source", page=4, text=vaccine_quote, value="does not flash up to boiling point")
    add("VACCINE-no-range", 14, flash, vaccine, "UNSUPPORTED",
        "The claim drops up to boiling point and generalizes beyond the stated range.",
        origin="changed_claim", page=4, text=vaccine_quote, value="does not flash")

    add("CIP-flash-saved", 10, flash, "CIP Composites", "SUPPORTED",
        "The flash-point row explicitly reports no data.", origin="saved_joint_pass", family="CIP-flash")
    add("CIP-flash-neighbor", 10, flash, "CIP Composites", "UNSUPPORTED",
        "The adjacent row reports no data for flammable limits.", origin="wrong_field",
        page=2, text="Flammable limits: No applicable data available", state="NO_DATA", family="CIP-flash")
    add("CIP-form-source", 10, "substance_or_mixture", "CIP Composites", "SUPPORTED",
        "The cited sentence explicitly applies the article designation to CIP Composites.", origin="gold_source",
        page=1, text="In accordance with 29 CFR 1910.1200(b)(6)(v), CIP Composites are exempted as an “Article”,",
        value="ARTICLE", family="CIP-form")
    add("CIP-form-definition", 10, "substance_or_mixture", "CIP Composites", "UNSUPPORTED",
        "The citation defines the category. The sentence applying it to the product is elsewhere on the page.",
        origin="wrong_scope", page=1,
        text="As defined in 29 CFR 1910.1200(c), an “Article” is a manufactured item", value="ARTICLE",
        family="CIP-form")

    residue_quote = "Closed-cup flash point — more than 61°C;"
    for cid, value, verdict, reason in [
        ("KON-full", "more than 61 °C", "SUPPORTED", "The answer preserves the verbal lower bound."),
        ("KON-point", "61 °C", "UNSUPPORTED", "The source reports strictly more than 61 °C."),
    ]:
        add(cid, 20, flash, "KON-92", verdict, reason, origin="gold_source" if cid.endswith("full") else "changed_claim",
            page=4, text=residue_quote, value=value)

    aliases = {"NO₂-2": ["NO2-2", "23 g NO 2-2"], "NO₂-1": ["NO2-1", "100 mL NO 2-1"]}
    for tag, page, actual, context_mode in [
        ("same-page", 5, "NO₂-2", "standard"),
        ("continuation", 6, "NO₂-1", "previous_header_only"),
        ("tail", 6, "NO₂-1", "with_previous_tail"),
    ]:
        for requested in aliases:
            good = requested == actual
            add(f"REAGENT-{tag}-{'same' if good else 'swap'}", 9, flash, requested,
                "SUPPORTED" if good else "UNSUPPORTED",
                f"The printed flash-point row belongs to {actual}. The requested owner is {requested}.",
                origin="component_target" if good else "owner_swap", page=page,
                text="h) Flash point: no data available", state="NO_DATA", aliases=aliases,
                family="REAGENT", context_mode=context_mode)

    assert len({r["case_id"] for r in inputs}) == len(inputs)
    return inputs, refs, source_hashes


def prepare():
    check_freeze()
    started = perf_counter()
    cases, refs, source_hashes = build_cases()
    frozen.save(EXP / "cases.json", cases, freeze=True)
    frozen.save(EXP / "reference.json", refs, freeze=True)
    frozen.save(LOG / "requests.json", {case["case_id"]: frozen.prompt(case) for case in cases}, freeze=True)
    paths = [
        EXP / "cases.json", EXP / "reference.json", EXP / "policy.txt", LOG / "requests.json",
        LOG / "frozen_exp11.json", Path(__file__), Path(frozen.__file__),
        SNAPSHOT / "predictions_M4_ocr_dev.json", SNAPSHOT / "exp09_evaluation_dev.json", SNAPSHOT / "gold_dev_v1.3.json",
    ]
    frozen.save(LOG / "protocol.json", {
        "split": "dev", "layer": "ocr", "models": frozen.MODELS, "temperature": 0, "max_tokens": frozen.MAX_TOKENS,
        "artifacts": {str(p.resolve().relative_to(ROOT)): frozen.sha(p) for p in paths},
        "ocr_page_text_sha256": source_hashes,
    }, freeze=True)

    rows = {}
    for name, method in (("legacy", frozen.legacy_support), ("rules", frozen.simple_rules)):
        rows[name] = {}
        for case in cases:
            tick = perf_counter()
            verdict, reason = method(case)
            rows[name][case["case_id"]] = {"verdict": verdict, "reason": reason, "wall_s": perf_counter() - tick}
    path = LOG / "rules.json"
    if path.exists():
        prior = frozen.read(path)
        for name, entries in rows.items():
            for cid, decision in entries.items():
                assert all(decision[k] == prior[name][cid][k] for k in ("verdict", "reason"))
    else:
        frozen.save(path, rows, freeze=True)
        frozen.save(LOG / "prepare_timing.json", {"wall_s": perf_counter() - started})
    print("Prepared", len(cases), "frozen transfer cases.", flush=True)


def score():
    protocol_path = LOG / "protocol.json"
    protocol_sha = frozen.sha(protocol_path)
    for path, digest in frozen.read(protocol_path)["artifacts"].items():
        assert frozen.sha(ROOT / path) == digest, path
    refs = frozen.read(EXP / "reference.json")
    ids = [row["case_id"] for row in refs]
    predictions = frozen.read(LOG / "rules.json")
    cost = {method: {"wall_s": sum(r["wall_s"] for r in rows.values()), "calls": 0}
            for method, rows in predictions.items()}
    for method in frozen.MODELS:
        out = LOG / method
        complete = frozen.read(out / "complete.json")
        assert complete["case_ids"] == ids and complete["protocol_sha256"] == protocol_sha
        rows = [frozen.read(out / "responses" / f"{cid}.json") for cid in ids]
        assert all(row["protocol_sha256"] == protocol_sha for row in rows)
        predictions[method] = {r["case_id"]: frozen.parse_response(r["raw_text"]) for r in rows}
        cost[method] = {
            "calls": len(rows), "prompt_tokens": sum(r["prompt_tokens"] for r in rows),
            "generation_tokens": sum(r["generation_tokens"] for r in rows),
            "generation_wall_s": sum(r["wall_s"] for r in rows),
            "run_wall_s": complete["run_wall_s"], "api_cost_usd": 0,
            "invalid_output": sum(p["parse"] == "invalid" for p in predictions[method].values()),
        }
    strata = {
        "standard": [r for r in refs if r["context_mode"] == "standard"],
        "saved_support_pass_joint_fail": [r for r in refs if r["origin"] == "saved_support_pass"],
        "continuation_header_only": [r for r in refs if r["context_mode"] == "previous_header_only"],
        "continuation_with_tail": [r for r in refs if r["context_mode"] == "with_previous_tail"],
    }
    counts = {}
    for method, rows in predictions.items():
        assert set(rows) == set(ids)
        counts[method] = {}
        for name, subset in strata.items():
            pairs = Counter((r["verdict"], rows[r["case_id"]]["verdict"]) for r in subset)
            counts[method][name] = {
                expected: {observed: pairs[expected, observed] for observed in sorted(frozen.VERDICTS)}
                for expected in ("SUPPORTED", "UNSUPPORTED")
            }
    frozen.save(EXP / "results.json", {"counts": counts, "cost": cost, "predictions": predictions,
                                       "protocol_sha256": protocol_sha})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "run", "score"))
    parser.add_argument("--model", choices=frozen.MODELS, default="qwen35_2b")
    args = parser.parse_args()
    check_freeze()
    frozen.EXP = EXP
    frozen.LOG = LOG
    if args.stage == "prepare":
        prepare()
    elif args.stage == "run":
        frozen.run(args.model)
    else:
        score()


if __name__ == "__main__":
    main()
