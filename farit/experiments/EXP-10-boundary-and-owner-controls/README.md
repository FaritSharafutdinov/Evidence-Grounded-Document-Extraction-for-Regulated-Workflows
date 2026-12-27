# EXP-10 — adjacent-field boxes and same-page ownership controls

Development replay, 7 November 2026. [Supervisor item 1](../../steering/2026-11-05-note.md) · [Source-page viewer](../../results/exp10_boundary_and_owner_controls_20261107.html) · [Case data](../../results/bbox_boundary_owner_controls_20261107.json) · [Verification](../../logs/TASK-045/verification.json).

## Why

Farit identified two limits of EXP-09. Its oversized boxes fully contained gold and exceeded twice its area, which guarantees OCR IoU below 0.5. Its two ownership swaps used separate pages of a single kit. This follow-up tests extra text close to the IoU cutoff and ownership on a shared page.

## Method and configuration

Use only verified EXP-09 development reference regions and cached OCR words. Inspect adjacent source rows and select 11 clear examples of separate labeled fields around the area cutoff. For each, take the smallest box enclosing the gold region and the entire neighboring row. Keep the same quote and the four EXP-09 bbox criteria. When possible, also expand the original box to the same area with zero increase in overlap with any OCR word. The 11 cases were selected after an exploratory source/area scan. They form a diagnostic set, not a prevalence sample.

For ownership, build explicit local targets from source headings and ingredient rows. Each group pairs two questions with two possible citations. Keep the requested state/value and change the cited row. Run the existing evaluator with OCR references for the requested scope. The CAS controls test the CAS printed in an ingredient entry or for a named substance.

```mermaid
flowchart LR
    A[Frozen EXP-09 regions] --> B[Enclose gold plus adjacent row]
    B --> C[Replay four bbox criteria]
    B --> D[Match area using whitespace when available]
    E[Named source headings and rows] --> F[Correct-owner and swapped citations]
    F --> G[Evaluate fixed claim against scoped reference]
    C --> H[Case-level results and source views]
    D --> H
    G --> H
```

Local CPU using saved artifacts and the existing rule evaluator. New model calls are zero. Run from the repository root with `~/ds_env/bin/python farit/src/analysis/run_bbox_boundary_owner_controls.py`.

## Results

| Criterion | Adjacent-field boxes pass | Fail | Unresolved |
|---|---:|---:|---:|
| Native strict | 2 | 9 | 0 |
| Native relaxed | 2 | 9 | 0 |
| OCR strict | 6 | 5 | 0 |
| OCR token guard | 6 | 5 | 0 |

All 11 boxes contain the full OCR reference and a separate row, with area ratios about 1.68–2.24. The six accepted examples include a supplier box that also captures product use and flash-point boxes that also capture boiling or evaporation. The OCR token guard preserves the same six passes because all reference words are still covered.

Three cases admit a same-area extension into whitespace. In `sds_14 / supplier_name`, the neighboring-field expansion also covers `Relevant identified uses Vaccine`. Its OCR coverage is 100% and IoU is about 0.594. The whitespace counterpart has the same scores. Both pass OCR strict. Equal area scores cannot express which additional text was captured.

| New same-page owner control | Source | Wrong-owner swaps | Support pass on swaps | Scoped joint pass on swaps |
|---|---|---:|---:|---:|
| Same flash-point state, different component | sds_11 p5 | 2 | 2 | 0 |
| Same CAS, identical quoted value, separate component rows | sds_11 p2 | 2 | 2 | 0 |
| Different CAS, separately named substances | sds_09 p3 | 2 | 0 | 0 |

All six correct-owner comparisons pass joint. All six swaps match the correct page and preserve the requested value/state. In both identical-CAS swaps, span and support also pass. Bbox is the sole failed axis, since the quote points to the other component's row. The different-CAS controls are easier: the saved support rule can reject the wrong value in the cited text.

## Nuances

The geometry results concern precision of localization. Capturing a separate row does not make the original statement false. A policy on tolerable context and critical content is still needed before adopting a scorer. The selected expansions share pages and reference regions. They illustrate a failure mode and do not estimate its prevalence.

The owner controls add six swaps in three groups over two documents to the original two swaps in sds_18. Reciprocal swaps reuse evidence. Scope-specific targets are constructed for the experiment and do not adjudicate kit-level gold. With the correct target supplied, localization rejects these swaps. Determining the correct owner from an unscoped citation is a separate verification problem.

## Verification

The independent verifier binds all source regions and owner quotations, recomputes geometry and token arithmetic, checks the matched padding and reconciles the result counts. The viewer shows page excerpts and per-axis decisions. See TASK-045 for reproducibility and focused review.

## Decisions for Farit

The 11 adjacent rows were selected for clear separate fields near the cutoff. Matched whitespace controls were retained wherever the fixed search found them. The same-page owner contracts follow the source labels. They preserve claim values when swapping evidence. A production context tolerance and any change to kit-level annotation policy remain open.
