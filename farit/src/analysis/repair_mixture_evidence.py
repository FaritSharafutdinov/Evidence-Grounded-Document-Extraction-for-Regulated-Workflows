"""Exploratory EXP-15. Search full dev OCR for a replacement product-form proof."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sdsbench import ontology, textlayer
from farit.src.analysis.run_sds_semantic_verifier import simple_rules

FARIT = ROOT / "farit"
REVIEW = FARIT / "results/sds_accepted_review_20261107"
OUTPUT = FARIT / "experiments/EXP-15-mixture-evidence-repair/results.json"
DECLARATION = re.compile(
    r"^(?:chemical description:\s*mixture\b|this mixture\b|"
    r"this material is (?:defined|regulated) as a mixture\b|mixture of substances\b)", re.I
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def search(document):
    hits = []
    for page in textlayer.load(document, "ocr").pages:
        for index, row in enumerate(textlayer.rows(page), 1):
            if ontology.classify_form_cue(row.text) != ontology.ProductForm.MIXTURE:
                continue
            hits.append(dict(page=page.page_number, row=index, text=row.text,
                             bbox=textlayer.union_bbox([token.bbox for token in row.tokens]),
                             declaration=bool(DECLARATION.match(row.text))))
    return hits


def propose(case, hits, mode):
    if simple_rules(case)[0] == "SUPPORTED":
        return None
    claim = case["claim"]
    field = case["field"]
    if field == "substance_or_mixture" and (claim["state"], claim["value"]) == ("PRESENT", "MIXTURE"):
        proof = dict(derivation="DIRECT", rule=None)
    elif field in {"product_cas_number", "chemical_formula", "molecular_weight"} and (
            claim["state"], claim["value"]) == ("NOT_APPLICABLE", None):
        proof = dict(derivation="DERIVED", rule="identifier_undefined_for_form")
    else:
        return None
    for row in hits:
        citation = dict(page=row["page"], text=row["text"])
        if citation in case["citations"]:
            continue
        if mode != "first_cue" and not row["declaration"]:
            continue
        if mode == "same_page" and row["page"] not in {c["page"] for c in case["citations"]}:
            continue
        return dict(claim={**claim, **proof}, citations=[citation], row=row["row"], bbox=row["bbox"])
    return None


def main():
    with (ROOT / "data/manifest.csv").open() as handle:
        dev = {r["document"] for r in csv.DictReader(handle) if r["split"] == "dev"}
    hits = {doc: search(doc) for doc in sorted(dev)}
    modes = ["first_cue", "same_page", "full_document"]
    rows = []
    for number in (11, 12):
        folder = next((FARIT / "experiments").glob(f"EXP-{number}-*"))
        cases = load(folder / "cases.json")
        assert all(c["document"] in dev for c in cases)
        # Generate candidates before joining the historical verdicts or alternative proofs.
        proposals = {c["case_id"]: {m: propose(c, hits[c["document"]], m) for m in modes}
                     for c in cases}
        refs = {r["case_id"]: r for r in load(folder / "reference.json")}
        for case in cases:
            key = case["case_id"]
            ref = refs[key]
            if not ref["origin"].startswith("saved"):
                continue
            record = {k: case[k] for k in ("case_id", "document", "field", "owner", "claim", "citations")}
            record.update(experiment=number, reference=ref["verdict"], gate=simple_rules(case)[0])
            record["proposals"] = proposals[key]
            for candidate in proposals[key].values():
                if candidate:
                    candidate["reviewed_matches"] = [
                        other["case_id"] for other in cases if
                        refs[other["case_id"]]["verdict"] == "SUPPORTED" and
                        all(case[k] == other[k] for k in ("document", "field", "owner")) and
                        all(candidate[k] == other[k] for k in ("claim", "citations"))]
            rows.append(record)

    candidate = load(REVIEW / "scoped_dev_v1.4_candidate.json")
    assert candidate["split"] == "dev"
    forms = {r["document"]: r["annotation"]["value"] or r["annotation"]["state"]
             for r in candidate["targets"] if r["owner"] == "product" and r["field"] == "substance_or_mixture"}
    assert set(forms) == dev
    stress = []
    for doc, matches in hits.items():
        stress.append(dict(document=doc, candidate_form=forms[doc],
                           first_cue=next(iter(matches), None),
                           full_document=next((m for m in matches if m["declaration"]), None)))
    output = dict(split="dev", saved=rows, synthetic_mixture_probe=stress)
    OUTPUT.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print("Saved", Counter((r["experiment"],r["reference"],r["gate"]) for r in rows))
    for mode in modes:
        print(mode, [(r["case_id"],r["proposals"][mode]["reviewed_matches"])
                     for r in rows if r["proposals"][mode]])
        if mode != "same_page":
            print("Probe", Counter(r["candidate_form"] for r in stress if r[mode]))


if __name__ == "__main__":
    main()
