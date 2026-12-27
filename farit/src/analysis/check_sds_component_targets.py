"""Materialize approved dev targets and test owner-specific reference alignment."""

from __future__ import annotations

import json
from collections import Counter, defaultdict

from check_sds_review_delta import DELTA, GOLD_NAME, REVIEW, ROOT, check, textlayer

OUT = ROOT / "farit/results/sds_accepted_review_20261107/scoped_dev_v1.4_candidate.json"
LOG = ROOT / "farit/logs/TASK-055"
IDENTIFIERS = {"product_cas_number", "chemical_formula", "molecular_weight"}


def materialize(delta, baseline):
    assert delta["split"] == "dev" and delta["pending_dependencies"] == {}
    changes = {(u["document"], u["field"]): u for u in delta["updates"]}
    assert len(changes) == len(delta["updates"]) and all(u["status"] == "approved" for u in changes.values())
    form_targets = {(u["document"], u["case"]): u["targets"][0]
                    for u in changes.values() if u["field"] == "substance_or_mixture"}
    targets = []
    for doc in baseline["documents"]:
        if doc["split"] != "dev":
            continue
        name = doc["document"]
        for field, old in doc["fields"].items():
            update = changes.get((name, field))
            if update is None:
                targets.append({"document": name, "owner": "product", "field": field,
                                "source": "v1.3", "annotation": old})
                continue
            for target in update["targets"]:
                annotation = {k: v for k, v in target.items() if k != "owner"}
                if premise := annotation.get("premise_case"):
                    annotation["evidence"] = form_targets[name, premise]["evidence"]
                targets.append({"document": name, "owner": target["owner"], "field": field,
                                "source": update["case"], "annotation": annotation})
    assert len({target_key(t) for t in targets}) == len(targets)
    assert {(r["document"], r["field"]) for r in targets if r["source"] != "v1.3"} == set(changes)
    return targets


def target_key(row):
    return row["document"], row["owner"], row["field"]


def bind_predictions(predictions, targets):
    """Keep unmatched submitted owners separate from missing requested owners."""
    expected = {target_key(target) for target in targets}
    submitted = {target_key(row): row for row in predictions}
    if len(submitted) != len(predictions):
        raise ValueError("Duplicate document/owner/field prediction.")
    return expected & submitted.keys(), expected - submitted.keys(), submitted.keys() - expected


def ref_key(quote, layer):
    text = quote.get("ocr_text", quote["text"]) if layer == "ocr" else quote["text"]
    return quote["page"], textlayer.normalize_for_search(text)[0]


def reference_alignment(target, citations, peers, layer):
    """Diagnostic against the annotated owner-specific reference fragments."""
    available = defaultdict(set)
    for peer in peers:
        for ref in peer["annotation"]["evidence"]:
            if ref.get("role") != "composition_header":
                available[ref_key(ref, layer)].add(peer["owner"])
    if not citations:
        return "no_citation"
    matches = [available.get(ref_key(c, layer), set()) for c in citations]
    if any(len(owners) == 1 and target["owner"] not in owners for owners in matches):
        return "wrong_owner"
    if any(owners != {target["owner"]} for owners in matches):
        return "review"
    return "matching_owner"


def main():
    check()
    delta = json.loads(DELTA.read_text())
    baseline = json.loads((REVIEW / "snapshot" / GOLD_NAME).read_text())
    targets = materialize(delta, baseline)
    cohorts = defaultdict(list)
    for row in targets:
        cohorts[row["document"], row["field"]].append(row)
    for doc in ("sds_09.pdf", "sds_18.pdf"):
        for field in IDENTIFIERS:
            assert {t["owner"] for t in cohorts[doc, field]} == set(delta["components"][doc])
        (form,) = cohorts[doc, "substance_or_mixture"]
        assert form["owner"] == "product" and form["annotation"]["value"] == "KIT"

    saved = json.loads((REVIEW / "snapshot/predictions_M4_ocr_dev.json").read_text())
    assert saved["configuration"]["split"] == "dev"
    dev = {r["document"] for r in targets}
    product_only = [{"document": d["document"], "owner": "product", "field": name}
                    for d in saved["documents"] if d["document"] in dev for name in d["fields"]]
    matched, missing, extra = bind_predictions(product_only, targets)
    assert all(owner != "product" for _, owner, _ in missing)
    assert all(owner == "product" for _, owner, _ in extra)
    probes = []
    for doc in ("sds_11.pdf", "sds_18.pdf"):
        peers = cohorts[doc, "flash_point"]
        assert len(peers) == 2
        assert len({(r["annotation"]["state"], r["annotation"]["value"]) for r in peers}) == 1
        for layer in ("native", "ocr"):
            source = textlayer.load(doc, layer)
            for target in peers:
                for cited in peers:
                    (ref,) = cited["annotation"]["evidence"]
                    page = source.page(ref["page"])
                    quote = ref.get("ocr_text", ref["text"]) if layer == "ocr" else ref["text"]
                    assert textlayer.occurs_on_page(page, quote), (doc, layer, ref)
                    observed = reference_alignment(target, [ref], peers, layer)
                    expected = "matching_owner" if target["owner"] == cited["owner"] else "wrong_owner"
                    assert observed == expected
                    probes.append({"document": doc, "layer": layer, "owner": target["owner"],
                                   "state": target["annotation"]["state"], "value": target["annotation"]["value"],
                                   "cited_owner": cited["owner"], "page": ref["page"], "quote": quote,
                                   "alignment": observed})

    candidate = {"status": "review_candidate", "split": "dev", "base_gold_sha256": delta["base_gold_sha256"],
                 "scope": "v1.3 product fields with the approved machine-readable delta applied",
                 "targets": targets}
    OUT.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + "\n")
    report = {"targets": len(targets), "states": dict(sorted(Counter(t["annotation"]["state"] for t in targets).items())),
              "unchanged_v1_3_targets": sum(t["source"] == "v1.3" for t in targets),
              "component_targets": sum(t["owner"] != "product" for t in targets),
              "saved_product_predictions": {"matched": len(matched), "missing": sorted(missing),
                                            "out_of_scope": sorted(extra)},
              "reference_alignment_controls": probes}
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / "scoped-target-check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"Materialized {len(targets)} dev targets and checked {len(probes)} owner-reference controls.")


if __name__ == "__main__":
    main()
