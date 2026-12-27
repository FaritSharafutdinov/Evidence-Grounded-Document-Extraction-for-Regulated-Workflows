# EXP-23 · M5 on crossed names and intact citations

25 December 2026 · Local dev diagnostic · [Feedback 3–4](../../steering/2026-12-17-note.md) · [Plan](../../logs/TASK-097/design.md) · [Runner](../../src/analysis/m5_probes.py) · [Matrices](../../results/exp23_24_mlx/names.md)

## Why and method

Does the verifier detect a wrong answer paired with a real quote? Does a simple substring check help on naturally occurring errors? The second question followed the first result.

```mermaid
flowchart LR
 G[20 dev SDSs] --> V[Every gold value]
 G --> Q[First annotated span per sheet]
 V --> M[Cross within each field]
 Q --> M
 M --> A[M5 and substring test]
 Q --> T[Reassign intact pairs to other sheets]
 T --> P[Page check with unchanged M5 input]
```

## Configuration

Product and supplier names separately. Qwen3.5-2B MLX 4-bit, revision 93760be4f1f69842a46bc13dbdc0f19e291392a3, Apple M2, greedy non-thinking, 200-token cap. 800 distinct requests, 352.03 generation seconds, 128,780 input and 800 output tokens. All parsed. The literal baseline uses case-folded whitespace-normalized substrings. Labels follow the dev annotation and donor identity. Repeated names and quotes induce dependence.

## Results

| Claim and quote | M5 Yes | Literal match |
|---|---:|---:|
| Product, same sheet | 20/20 | 20/20 |
| Product, other name | 34/380 | 0/380 |
| Supplier, same sheet | 20/20 | 19/20 |
| Supplier, other name | 33/380 | 0/380 |

M5 accepted Revygold with “PRODUCT NAME: R-134a”. Thirteen distinct quotes (six product and seven supplier) account for the mismatches. All 67 accepted mismatched pairs pass the native page test on their source sheets. Conversely, assigning an intact pair to each of the 19 other sheets leaves the M5 input identical. Page presence retained 0/760 such assignments per layer, versus 40/40 native and 38/40 OCR on the intended sheets. This is a deterministic check reusing 40 decisions.

## Nuances and verification

[Post-hoc replay](../../results/exp23_24_mlx/name_replay.md) on 226 PRESENT names from EXP-17, pooled over layers and prompts. Of 214 SV-correct outputs, M5 accepted 213, substring matching retained 199, and their intersection retained 198. All three kept all 12 SV errors. These concentrate on three sheets. On 02 the prediction follows the product name on page 1 while gold follows the cell name on page 3, 08 joins a supplier and contact, and 17 adds a part number. An SV disagreement need not be an invented quote. Repeated outputs are not independent error cases. A fixed synthetic crossing tests a different problem from these boundary and selection errors.

[Independent raw checks](../../logs/TASK-097/verify.py) · [Name replay verification](../../logs/TASK-097/verify_names.py) · [Concentration](../../logs/TASK-097/patterns.py). First spans can omit qualifiers or alternative evidence. No inference about general error rates or the canonical model.

## Decisions for Farit

Keep the substring check as a diagnostic. In this replay adding it to M5 withholds 15 more SV-correct outputs and removes zero SV errors. Investigate answer boundaries and alternative valid names before using lexical rejection.
