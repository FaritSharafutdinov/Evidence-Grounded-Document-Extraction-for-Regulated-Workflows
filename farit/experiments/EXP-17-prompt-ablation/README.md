# EXP-17 · M1 sensitivity to three prompt examples on 20 dev sheets

17 Dec 2026 · Completed local diagnostic · **MLX 4-bit (dev) only** · [A3](../../steering/2026-12-17-note.md) · [DEC-007](../../decisions/DEC-007-canonical-model-config.md)

## Why

Can a different example recover the five printed identifiers missed in EXP-16 without inducing incorrect product identifiers for mixtures?

## Method and configuration

```mermaid
flowchart LR
  D[20 dev sheets] --> T[Native and OCR rows]
  T --> A[Three M1 format examples]
  A --> R[Save prompt and raw completion]
  R --> V[Validate JSON and trace example echoes]
  R --> C[Standard M1 parser and conversion]
  C --> E[Paired S4 evaluation against dev gold v1.3]
```

[Runner](../../src/analysis/prompt_ablation.py) · [Examples](../../results/exp17_mlx/formats.json) · [Scorer](../../src/analysis/score_ablation.py). Apple M2, mlx-community/Qwen3.5-2B-MLX-4bit at 93760be4f1f69842a46bc13dbdc0f19e291392a3, mlx-lm 0.32.0, greedy, non-thinking, 3000 output tokens. Fresh P0 original MIXTURE example, P1 placeholders, P2 synthetic SUBSTANCE example. Same user text within each triple. No guided decoding. [Pilot](../../results/exp17_mlx/pilot.md) on 04/13/16/06/01 included once in full dev. 120 local calls, summed generation time 4711.5 s. Failed responses retained as errors.

## Results

Counts in each cell are native / OCR. SV requires state and value under the evaluator. Joint requires all applicable axes. [Full tables and paired changes](../../results/exp17_mlx/dev.md).

| Outcome | P0 | P1 | P2 |
|---|---:|---:|---:|
| SV on five target misses | 0 / 0 | 2 / 2 | 4 / 3 |
| Joint on those five | 0 / 0 | 1 / 0 | 1 / 0 |
| SV on four absent identifiers | 0 / 0 | 0 / 0 | 0 / 0 |
| SV on 19 explicit PRESENT conflicts from EXP-16 | 6 / 7 | 10 / 11 | 14 / 13 |
| SV on 42 mixture identifiers | 33 / 42 | 24 / 25 | 9 / 15 |
| SV on all 140 | 88 / 107 | 76 / 82 | 68 / 71 |
| Joint on all 140 | 25 / 15 | 25 / 12 | 27 / 13 |

Only the molecular weight on sds_04 passed joint among the five P2 native targets. On sds_13 P2 put Argon into the absent formula field. With OCR it returned product code 001004 as CAS. In raw P0/P2 pairs with extractable objects, the form switched from MIXTURE to SUBSTANCE on 11/17 native and 15/19 OCR sheets. Seven and ten of those switches respectively occurred on gold mixtures.

P2 improved answers on the selected conflicts but introduced new errors on mixtures. On native, 11 of 14 mixtures received a PRESENT product CAS under P2. Five matched a gold ingredient CAS and three equalled the synthetic marker. [Ownership audit](../../results/exp17_mlx/dev_mixtures.md). On sds_03 both layers retained all three synthetic identifiers. Across P2 completions a marker occurred in 12/20 native and 11/20 OCR responses, and survived as a product field value on 8 and 4 sheets respectively. [Parser audit](../../results/exp17_mlx/dev_repair.md).

## Nuances

P1 is a schematic example with placeholders outside the valid state and derivation enums and a direct citation shape. It produced out-of-vocabulary PRESENT form values in 12 native and 8 OCR responses. P2 changes form, state, derivation, evidence shape and literals together. This demonstrates sensitivity to the example bundle, without isolating the causal token. The dev mix favours N/A. Joint on mixture identifiers was zero for all arms. The historical bf16 M1 succeeded on sds_16 native, local P0 failed all three identifiers. Neither levels nor deltas should be transferred across backends.

## Verification

[Independent replay](../../logs/TASK-083/dev.txt) checks prompt rendering, hashes, token counts, conversion, all field axes and paired metrics using [this script](../../logs/TASK-083/verify.py). [Additional checks](../../logs/TASK-083/effects.md) cover conflicts, markers and owner matches. Across 120 generation attempts, 94 outputs were valid JSON and 11 passed LlmOutput without repair. The parser recovered 113 structured outputs in total and failed on 7. These are overlapping checks. The pilot contributes to the dev totals and supplies no independent confirmation. Restricting to sheets with all arms parsed preserves the SV ranking on native (81, 65, 53 of 112) and OCR (95, 76, 67 of 126). On the 19 conflicts the same restriction yields 5, 9, 12 of 17 on native and 6, 10, 13 of 18 on OCR. These are exploratory sensitivity analyses on paired inputs, with correlated fields. Raw requests remain local under farit/data/exp17_mlx.

## Decisions for Farit

Keep P0 as historical control. Test a schema-only instruction with explicit form constraints and no sample values, then isolate the influence of a single changed field. Replicate on [IDH bf16](../../logs/TASK-083/hub.md) before supervisor-facing S4 claims. No production prompt or gold changes.
