"""Validate the dev review delta against the frozen snapshot and source text."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from sdsbench import derivation, evaluator, textlayer  # noqa: E402
from sdsbench.annotations import Derivation  # noqa: E402
from sdsbench.ontology import FieldState, ProductForm  # noqa: E402
from sdsbench.schema import EvidenceSpan, FieldPrediction  # noqa: E402

REVIEW = ROOT / "farit/results/sds_accepted_review_20261107"
DELTA = REVIEW / "gold_v1.4_review_delta.json"
GOLD_NAME = "gold_dev_v1.3.json"
KIT_RULE = "kit_from_separately_stored_reagents"
RESIDUE_RULE = "mixture_from_residue_composition"


def supports_refill_pack_inference(evidence: list[dict]) -> bool:
    inventory = next((quote["page"] for quote in evidence
                      if quote["text"].casefold().endswith("refill pack")), None)
    reagents = set()
    for quote in evidence:
        if quote["page"] == inventory:
            match = re.fullmatch(r"1\s*x\s*\d+\s*(?:ml|g)\s+(NO\s*2\s*-\s*\d+)", quote["text"], re.I)
            if match:
                reagents.add("".join(match[1].casefold().split()))
    separation = "in the original package all parts/all reagents are safety and separated stored."
    return len(reagents) >= 2 and any(
        quote["text"].casefold() == separation for quote in evidence
    )


def supports_residue_composition(evidence: list[dict]) -> bool:
    source = {(quote["page"], quote["text"]) for quote in evidence}
    required = {
        (3, "Petrochemical Stillage Residue KON-92 produced from residuals of"),
        (3, "butyl alcohols, butyl aldehydes, 2-ethylhexanol, 2-ethylhexanoic acid,"),
        (3, "ethylene-propylene copolymer and ethyl benzene"),
        (4, "Petrochemical Stillage Residues, including 100"),
        (4, "2-ethylhexanol+, %, NMT JO"),
    }
    return required <= source and any(
        quote["page"] == 4
        and quote["text"] == "2-ethylhexanol+, %, NMT JO"
        and quote.get("printed_text") == "2-ethylhexanol+, %, NMT 10"
        for quote in evidence
    )


def component_position(rows: str, start: int, names: list[str]) -> int:
    positions = []
    for name in names:
        normalized, _ = textlayer.normalize_for_search(name)
        positions.append(start if rows.startswith(normalized, start) else rows.rfind(normalized, 0, start))
    return max(positions)


def check(path: Path = DELTA) -> dict:
    if not __debug__:
        raise RuntimeError("Run this check with assertions enabled.")
    delta = json.loads(path.read_text())
    manifest = json.loads((REVIEW / "freeze_manifest.json").read_text())
    assert delta["split"] == manifest["split"] == "dev"
    assert delta["status"] == "review_only"
    pending_dependencies = delta["pending_dependencies"]
    assert isinstance(pending_dependencies, dict)
    frozen = (REVIEW / "snapshot" / GOLD_NAME).read_bytes()
    assert hashlib.sha256(frozen).hexdigest() == manifest["snapshot_sha256"][GOLD_NAME]
    assert delta["base_gold_sha256"] == manifest["snapshot_sha256"][GOLD_NAME]
    with (ROOT / "data/manifest.csv").open(newline="") as handle:
        dev = {row["document"] for row in csv.DictReader(handle) if row["split"] == "dev"}
    assert dev == {f"sds_{i:02}.pdf" for i in range(1, 21)}
    baseline = {row["document"]: row["fields"] for row in json.loads(frozen)["documents"]
                if row["split"] == "dev"}
    assert set(baseline) == dev
    assert sum(map(len, baseline.values())) == 140
    for document, fields in pending_dependencies.items():
        assert document in dev and fields and set(fields) <= baseline[document].keys()

    forms = set(delta["product_form_values"])
    assert forms == {form.value for form in ProductForm} | {"KIT"}
    baseline_keys = set()
    records = Counter()
    citations = []
    ontology_checks = []
    assert delta["updates"]
    approved_fields = {(update["document"], update["field"]) for update in delta["updates"]
                       if update["status"] == "approved"}
    assert not any((document, field) in approved_fields
                   for document, fields in pending_dependencies.items() for field in fields)
    approved_forms = {(update["document"], update["case"]): update["targets"][0]
                      for update in delta["updates"]
                      if update["status"] == "approved" and update["field"] == "substance_or_mixture"}
    for update in delta["updates"]:
        document, field, status = update["document"], update["field"], update["status"]
        key = (document, field)
        assert document in dev and field in baseline[document], key
        assert key not in baseline_keys and status in ("approved", "proposed"), key
        baseline_keys.add(key)
        targets = update["targets"]
        owners = {target["owner"] for target in targets}
        assert targets and len(targets) == len(owners) and all(owners), key
        assert owners == {"product"} or "product" not in owners, key
        if "product" not in owners or (field == "flash_point" and document in delta["components"]):
            assert owners == set(delta["components"][document]), key
        if field == "substance_or_mixture":
            form = update["product_form"]
            assert owners == {"product"} and form in forms, key
            assert form == (targets[0]["value"] or "UNDETERMINED"), key
            prior_form = baseline[document][field]
            if (form, targets[0].get("rule")) != (prior_form["value"], prior_form["rule"]):
                pending = set(pending_dependencies.get(document, ()))
                for dependent, old in baseline[document].items():
                    if old["rule"] == derivation.RULE_IDENTIFIER_UNDEFINED:
                        assert dependent in pending or (document, dependent) in approved_fields, (key, dependent)
        for target in targets:
            state = FieldState(target["state"])
            kind = target["derivation"]
            value = target["value"]
            evidence = target["evidence"]
            premise_case = target.get("premise_case")
            assert (isinstance(value, str) and bool(value.strip()) if state is FieldState.PRESENT
                    else value is None), key
            assert bool(evidence or premise_case) == state.requires_evidence, key
            if kind == "DERIVED":
                assert not premise_case, key
                assert field == "substance_or_mixture" and value == "KIT", key
                assert target["rule"] == KIT_RULE and supports_refill_pack_inference(evidence), key
            elif kind == Derivation.COMPOSITION_IMPLIED.value:
                assert not premise_case, key
                assert (document, field, value) == ("sds_20.pdf", "substance_or_mixture", "MIXTURE"), key
                assert target["rule"] == RESIDUE_RULE and supports_residue_composition(evidence), key
            elif kind == Derivation.ONTOLOGY.value:
                rule = target["rule"]
                assert rule == derivation.RULE_IDENTIFIER_UNDEFINED and derivation.rule_applies(rule, field, state), key
                if premise_case:
                    assert not evidence and target["owner"] == "product", key
                    form_target = approved_forms.get((document, premise_case))
                    assert form_target is not None and form_target["state"] == FieldState.PRESENT.value, key
                    form = form_target["value"]
                    premises = form_target["evidence"]
                else:
                    form = target["premise_form"]
                    premises = evidence
                assert form in (ProductForm.MIXTURE.value, ProductForm.ARTICLE.value), key
                legacy = derivation.check_rule(rule, field, state, value, [quote["text"] for quote in premises])
                ontology_checks.append({"case": update["case"], "field": field, "owner": target["owner"],
                                        "legacy_support": legacy.status, "note": legacy.note})
            else:
                assert not premise_case, key
                assert kind == (Derivation.EXPLICIT if evidence else Derivation.ABSENT).value, key
                assert "rule" not in target, key
            records[status] += 1
            for quote in evidence:
                span = EvidenceSpan(page=quote["page"], text=quote["text"])
                ocr_text = quote.get("ocr_text", span.text)
                assert "".join(span.text.split()) == "".join(ocr_text.split()), key
                binding = {}
                for layer, phrase in ((textlayer.NATIVE, span.text), (textlayer.OCR, ocr_text)):
                    page = textlayer.load(document, layer).page(span.page)
                    binding[layer] = page is not None and textlayer.occurs_on_page(page, phrase)
                assert binding[textlayer.NATIVE], (key, target["owner"], quote)
                if quote.get("role") == "composition_header":
                    assert kind == Derivation.ONTOLOGY.value, key
                    assert derivation.PremiseRole.COMPOSITION_HEADER in derivation.premise_roles(span.text), key
                    assert any(ref["page"] == span.page and ref.get("role") != "composition_header"
                               for ref in evidence), key
                elif target["owner"] != "product":
                    native = textlayer.load(document, textlayer.NATIVE).page(span.page)
                    rows, _ = textlayer.normalize_for_search(native.row_text)
                    phrase, _ = textlayer.normalize_for_search(span.text)
                    start = rows.index(phrase)
                    aliases = delta.get("component_aliases", {}).get(document, {})
                    positions = {owner: component_position(rows, start, [owner, *aliases.get(owner, [])])
                                 for owner in owners}
                    closest = max(positions, key=positions.__getitem__)
                    assert closest == target["owner"] and positions[closest] >= 0, (key, positions)
                if kind == Derivation.EXPLICIT.value:
                    if field == "substance_or_mixture" and value == "KIT":
                        normalized = " ".join(span.text.casefold().split())
                        assert normalized.startswith("this product is a kit or a multipart product"), key
                    else:
                        prediction = FieldPrediction(state=state, value=value, evidence=span)
                        support, note = evaluator._support_status(field, prediction, [span], True)
                        assert support == evaluator.SATISFIED, (key, target["owner"], note)
                citations.append({"case": update["case"], "owner": target["owner"],
                                  "page": quote["page"], **binding})
    return {"split": "dev", "status": delta["status"], "baseline_fields": 140,
            "reviewed_baseline_fields": len(baseline_keys),
            "target_records_by_status": dict(records), "citations": citations, "ontology_checks": ontology_checks}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2, ensure_ascii=False))
