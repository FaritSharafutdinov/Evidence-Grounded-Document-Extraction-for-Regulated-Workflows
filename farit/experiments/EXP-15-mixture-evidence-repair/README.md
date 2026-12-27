# EXP-15 — Recovering a missing product-form proof

12 December 2026 · Exploratory dev replay, verified · [Run](../../src/analysis/repair_mixture_evidence.py) · [Per-case outputs](results.json) · [Independent check](../../logs/TASK-074/verify.py)

## Why

[EXP-13](../EXP-13-verifier-comparison-closeout/README.md) found four saved M4 answers with correct state and value but insufficient citations. Can a simple search recover a reviewed alternative without changing the owner, field, state or value? This follow-up extends the [October research direction](../../steering/2026-10-30-note.md) and [DEC-009](../../decisions/DEC-009-sds-review-and-evaluation-policy.md).

## Method and configuration

Replayed all 18 saved M4/OCR cases in EXP-11 and EXP-12, excluding constructed inputs and alternative proofs from the input cohort. The frozen simple rules gate the search. Only unsupported or review cases asserting MIXTURE or an inapplicable identifier can receive a suggestion. The first matching alternative row wins. Candidate retrieval has no access to verdict labels, reference quotations or page numbers of the desired alternatives. The narrow patterns were designed **after inspecting these documents and alternatives**.

~~~mermaid
flowchart LR
  A[Saved answer] --> B{Frozen rules}
  B -->|Supported| C[Keep]
  B -->|Review or unsupported| D{Eligible claim}
  D -->|Yes| E[Search OCR rows]
  D -->|No| F[Leave for review]
  E --> G[Compare to reviewed alternatives]
~~~

Local Python CPU run on existing dev OCR, zero model calls. Compare the first legacy mixture cue across the document with a narrower declaration search on either the cited page or all pages. The latter requires a chemical description, a line starting with “This mixture”, a material classification or “Mixture of substances”. The endpoint is exact agreement with a reviewed alternative on page, text, derivation and rule. Bbox and full joint accuracy are outside this endpoint.

## Results

| Saved EXP-11 case | Original citation | Whole-document declaration search |
|---|---|---|
| A03 · molecular weight | [p4](../../../documents/sds_01.pdf#page=4) · Average molecular weight: Not relevant (VOC) | [p1](../../../documents/sds_01.pdf#page=1) · Chemical description: Mixture of substances |
| A36, A33, A34 · form, formula, molecular weight | [p1](../../../documents/sds_12.pdf#page=1) · 3.1 N/A | [p9](../../../documents/sds_12.pdf#page=9) · This mixture is classified in accordance with Regulation 1272/2008. |

Same-page search returned no proposals. Full-document search recovered the reviewed proof for all four fields in **two documents**. A03 required changing DIRECT to DERIVED with `identifier_undefined_for_form`. The first legacy cue returned different spans on both documents, including a potentially useful p2 statement about the mixture in sds_12. These alternatives remain ungraded.

All eight supported originals stayed intact because the gate accepted them. No EXP-12 answer received a replacement. Of its six saved unsupported cases, five passed the gate and one supplier case reached review outside the search scope. These counts retain the pilot's policy-sensitive REF case.

## Nuances and controls

Separately, we probed every dev document with a hypothetical product-level MIXTURE claim, bypassing the gate. The [candidate v1.4](../../results/sds_accepted_review_20261107/scoped_dev_v1.4_candidate.json) lists 11 mixtures. The broad cue returned a row for all 11 plus two kits and one substance. The narrow search returned a row for 5 of 11 mixtures and zero of the other nine. These are form-label comparisons only. A matching category can hide poor evidence. In sds_20 the broad cue describes vapours mixing with air. In sds_13 generic glove guidance mentions mixtures despite a substance target.

## Verification

The [recount](../../logs/TASK-074/verification.txt) rejoins every saved input to the frozen M4 snapshot and historical rule verdicts, locates each replacement in OCR and compares it with a supported EXP-11 record. The original cases informed both the gate and search. Generalization remains open.

## Decisions for Farit

Treat these results as a feasibility check. Keep proposals separate from accepted answers. Before expanding, freeze the patterns and have a reviewer assess alternative spans without seeing which method produced them. Include cases where the original checker accepts weak evidence, since a rejection-only trigger misses these cases.
