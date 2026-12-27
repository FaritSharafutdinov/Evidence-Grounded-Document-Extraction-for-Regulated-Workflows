# EXP-08 — OCR bbox scoring against OCR references

Development diagnostic, 4 November 2026. [Supervisor feedback, item 1](../../steering/2026-10-30-note.md). [Case results](../../results/m4_modality_consistent_bbox_20261104.json) · [Verification and controls](../../logs/TASK-041/verification.json)

## Why

M4 sometimes covers the intended source text with a tighter OCR box than the native reference. This comparison measures the effect of switching only the reference box to the OCR layer.

## Method

For each frozen gold target, search its annotated page for the gold text in OCR. Require exactly one occurrence after the repository's normal search normalization and positive overlap with the native anchor. The search uses the gold text and native position independently of the prediction. Cases with missing or repeated matches can yield an unresolved bbox result. An unresolved alternative matters only when it could change whether a required evidence group passes. Keep the legacy citation ordering, evidence groups and thresholds (coverage ≥ 0.8 and IoU ≥ 0.5). Carry over all other axes from the original scoring.

```mermaid
flowchart LR
  G[Frozen gold target] --> O[Project to the OCR page]
  O --> V[Check text match and native position]
  V --> B[Score saved OCR prediction against OCR box]
  P[Saved M4 OCR prediction] --> B
  P --> N[Score against native gold box]
  B --> C[Pair verdicts by document and field]
  N --> C
```

M4 (rules-v4), 140 product-field instances on dev. Local CPU replay from saved native/OCR predictions. Zero new inference calls. Run from the repo root with `~/ds_env/bin/python farit/src/analysis/check_modality_consistent_bbox.py`.

## Results

| Cohort or outcome | Count |
|---|---:|
| Native strict pass, OCR strict fail under original scoring | 35 |
| Of these, only OCR bbox fails | 31 |
| Of those 31, OCR joint passes with the projected reference | 30 |
| Of those 31, OCR joint remains unresolved | 1 |
| All M4/OCR, original joint pass | 43 / 140 |
| All M4/OCR, projected reference | 72 pass, 66 fail, 2 unresolved |

Across all fields, 42 originally passing outputs still pass. One originally passing output is now unresolved. Thirty originally failing outputs pass, one is unresolved, and 66 still fail. Across field-target slots, 162 projections mapped, 24 had no exact match and four had repeated exact matches. These are slot counts, with possible reuse across fields.

## Nuances

- `sds_05 / product_name` is the unresolved case in the 31. Page 1 repeats the product name. Each OCR occurrence overlaps a different native gold alternative and M4 cites the header occurrence. The automatic policy defers repeated matches.
- `sds_02 / molecular_weight` is the formerly passing case now unresolved. Gold has `Molecular Weight : N/A` and OCR has `Molecular Weight :N/A`. The exact-match gate defers this whitespace variant.
- The OCR references and M4/OCR boxes use the same OCR token geometry. A passing result measures compatibility with this projection. Independent review of whether the source evidence justifies each answer remains open.
- On `sds_07 / flash_point`, coverage and IoU both move from about 0.681 to 1.0. Using the projected reference, a half-width clip and a half-page oversized box fail bbox. Removing `Not` while keeping the same box passes bbox and fails support. This smoke check covers three perturbations on one case. The broader control set, including wrong-entity citations, and comparison of alternative criteria remain open.

## Verification

Replayed the legacy evaluator with the projected boxes on a copy of the dev gold. With unknown references counted pessimistically, the replay matches the reported verdicts. All 140 original OCR axis vectors match the prior inspector. All mapped boxes agree with its separately saved exact OCR anchors. The control traces and source hashes are saved. The repository regression suite passed all 68 tests.

## Decisions for Farit

This pilot uses M4 only, an exact and unique text match plus overlap with the native anchor, and an explicit unresolved category. The first comparison keeps legacy thresholds fixed. Any production scoring policy would need the broader negative-control evaluation.
