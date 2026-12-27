# EXP-09 — same-layer references and bbox negative controls

Development experiment completed 5 November 2026. [Supervisor item 1](../../steering/2026-10-30-note.md) · [Case and control data](../../results/bbox_negative_controls_20261105.json) · [Independent verification](../../logs/TASK-042/verification.json).

## Why

EXP-08 recovered 30 of 31 M4/OCR bbox-only failures and deferred repeated text. This follow-up resolves occurrences from source position and measures how fixed bbox criteria handle controlled clipping, excessive area, removed negations and wrong-component citations.

## Method and configuration

Source data are frozen M4 native/OCR predictions and the 20 dev SDS documents, with 140 product-field instances. Project each gold target to exact OCR-text occurrences on its annotated page, then require exactly one occurrence overlapping the native gold position. Log candidates before scoring predictions. Repeated text is resolved only when the position distinguishes the occurrences. Preserve alternatives, premise-group minima and legacy citation selection. Other evaluation axes retain their original definitions.

```mermaid
flowchart LR
  A[Frozen dev gold] --> B[Exact OCR text and native-position mapping]
  P[Saved M4 predictions] --> C[Paired replay of fixed criteria]
  B --> C
  B --> D[Controlled source-region perturbations]
  D --> E[Geometry and full-answer checks]
  C --> R[Case-level results and limitations]
  E --> R
```

Four criteria were specified in TASK-042 before running the comparison.

| Criterion | Reference | Acceptance rule |
|---|---|---|
| Native strict | Native | Coverage ≥ 0.8 and IoU ≥ 0.5 |
| Native relaxed | Native | Coverage ≥ 0.5 and IoU ≥ 0.5 |
| OCR strict | OCR | Coverage ≥ 0.8 and IoU ≥ 0.5 |
| OCR token guard | OCR | OCR strict plus ≥ 0.8 area coverage of every OCR token in the gold fragment |

A source region is one distinct OCR document/page/character interval. Multiple fields can reuse it. Geometry controls use 106 mapped regions. Positive controls are the complete OCR reference and a padded box that contains it. Negative clips exclude an entire left-edge or right-edge token. Oversized boxes contain the reference and exceed twice its area. Two single-token regions cannot produce a nonempty edge-token clip and are excluded from each clipping direction.

Local CPU execution with saved artifacts. New model calls are zero. Run from the repository root with `~/ds_env/bin/python farit/src/analysis/run_bbox_negative_controls.py`.

## Results

### Saved M4 outputs

| Criterion | Joint pass / fail / unresolved, all 140 fields | Pass among the original 31 bbox-only cases |
|---|---:|---:|
| Native strict | 43 / 97 / 0 | 0 / 31 |
| Native relaxed | 73 / 67 / 0 | 30 / 31 |
| OCR strict | 73 / 66 / 1 | 31 / 31 |
| OCR token guard | 72 / 67 / 1 | 30 / 31 |

For OCR strict, 31 original failures become passes and 42 original passes remain passes. One original pass remains unresolved due to the spacing difference `Molecular Weight : N/A` versus `Molecular Weight :N/A` in sds_02. The remaining 66 original failures still fail.

All 31 bbox-only cases pass after position-based disambiguation. The previous unresolved sds_05 product-name case has two native gold alternatives and two identical OCR strings at different positions. Each native gold box overlaps exactly one OCR occurrence. The header citation from M4 matches one permitted alternative.

### Controlled geometry acceptance

Numbers below are accepted controls. A clipped control omits part of the selected gold region. Its semantic sufficiency can depend on the omitted words.

| Control | Count | Native strict | Native relaxed | OCR strict | OCR token guard |
|---|---:|---:|---:|---:|---:|
| Complete reference | 106 | 66 | 105 | 106 | 106 |
| Padded complete reference | 106 | 103 | 106 | 106 | 106 |
| Entire left-edge token excluded | 104 | 16 | 88 | 76 | 0 |
| Entire right-edge token excluded | 104 | 16 | 94 | 79 | 0 |
| Oversized region | 106 | 0 | 0 | 0 | 0 |

OCR strict accepts 155 of 208 whole-token clipping controls. Native relaxed accepts 182. The token guard rejects all 208 by its definition, because the controls remove a gold token. This construction demonstrates the mechanism and does not establish its semantic validity or superiority.

![Original and clipped flash-point source regions](../../results/bbox_controls_figures_20261105/flash-point-controls.png)

In the illustrated sds_07 flash-point row, the clipped boxes retain about 91.0% and 84.9% of reference area while excluding a whole word. Both pass OCR strict and fail the token guard.

### The token guard also rejects a sufficient shorter citation

For sds_12 supplier_name, M4 quotes the heading and `Westland Horticulture Ltd` but omits the section number `1.3`. OCR coverage is about 93.0%. OCR strict accepts it. The guard rejects it because the omitted number has zero coverage. Source inspection supports accepting this shorter supplier citation.

![Supplier citation omits the section number](../../results/bbox_controls_figures_20261105/supplier-section-number.png)

This counterexample motivates distinguishing essential content from annotation context before adopting a token-completeness criterion.

### Text deletion and entity ownership

- Fourteen negation-deletion perturbations were made on 13 originally passing field outputs, using 12 distinct source text alterations. Each retains the original bbox and removes one complete `not`, `no` or `without` word. All 14 still pass bbox and all 14 fail full joint through support/verbatim checks. These tests probe citation fidelity. Depending on context, deletion can alter either the main assertion or a subsidiary statement.
- Four owner-control pairs use sds_18 Part A and Part B, whose SDS sections begin at PDF pages 3 and 15. Their flash-point citations on pages 8 and 19 contain the same value. A control requesting Part A must cite Part A, and conversely for Part B. The two same-owner pairs pass. The two cross-owner pairs fail component-scoped localization while their lexical support checks pass.
- The existing kit-level gold accepts all four owner pairs because pages 8 and 19 are alternatives there. The two control contracts explicitly request a component. They expose what an owner restriction adds. Adoption of a kit-level applicability policy remains open under supervisor item 2.

## Interpretation and remaining scope

Same-layer references resolve the original 31-case bbox discrepancy under the stated projection policy. Reference correction alone permits whole-word clipping controls. Threshold relaxation also permits many clips. Strict completeness of every gold token protects against those clips and rejects a sufficient shorter citation. The current evidence therefore supports keeping source-position mapping and continuing work on content-sensitive bbox validity.

The control suite is deterministic and development-only. Positive controls reuse the OCR geometry that constructed the reference, so they measure compatibility with that layer. Control counts share regions and documents. They estimate neither natural error prevalence nor independently adjudicated semantic accuracy. Wrong-owner controls cover two directed swaps within one kit, both on different PDF pages. Broader same-page owner errors, physical image-glyph clipping and altered OCR transcripts require further review. A production scoring criterion remains open.

## Verification

The independent verifier recalculates rectangle areas and IoU, validates source-driven occurrence selection and replays the original evaluator on a copied projected gold. It matches every original M4/OCR axis vector against the saved inspector, reproduces the 140-field replay, and checks all 526 geometry controls. Source-page spot-checks cover clipping, the omitted section number and the component identifiers. Detailed proof is stored in TASK-042. The focused critic and regression status are recorded there.

Reproduce verification with `~/ds_env/bin/python farit/src/analysis/verify_bbox_negative_controls.py`. Recreate illustrations with `~/ds_env/bin/python farit/src/analysis/plot_bbox_negative_controls.py`.

## Decisions for Farit

The experiment uses an exact-text and positional mapping rule, a fixed relaxed threshold comparator and an every-gold-token guard as a diagnostic candidate. It introduces explicit component-scoped control questions for Part A/B. Geometry controls treat removal of a complete selected gold token as clipping, with separate discussion of whether that token is semantically necessary. A final rule for essential content and a kit-level field policy still need to be agreed.
