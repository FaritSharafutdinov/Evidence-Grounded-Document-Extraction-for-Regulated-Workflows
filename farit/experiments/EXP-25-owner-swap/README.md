# EXP-25 · M5 on synthetic product and ingredient labels

25 December 2026 · Local dev diagnostic · [Feedback 3–4](../../steering/2026-12-17-note.md) · [Follow-up design](../../logs/TASK-097/followup.md) · [Code](../../src/analysis/owner_swap.py) · [All outcomes](../../results/exp25_mlx/pairs.md)

## Why and method

A short citation in EXP-24 may be ambiguous. Can the verifier use an explicit owner label when both numbers are present? This follow-up was specified after seeing early EXP-24 outputs. It tests a constructed text operation. The labels make no chemical assertions.

```mermaid
flowchart LR
 A[51 distinct CAS strings from EXP-24] --> B[Pair with cyclic successor, sorted strings]
 B --> C[Target number first or last]
 C --> D[Swap the two labels, keep numbers fixed]
 D --> E[Original or ownership instruction]
 E --> F[Require both Yes on product and No on ingredient]
```

## Configuration

Qwen3.5-2B MLX 4-bit, revision 93760be4f1f69842a46bc13dbdc0f19e291392a3, Apple M2, greedy non-thinking, 200-token cap. Page 1 for every synthetic quote. 408 unique calls, 231.32 generation seconds, 80,400 input and 408 output tokens, all parsed. No new documents. Pairing is deterministic and uses each number as a distractor once per condition.

## Results

| Prompt | Target first | Target second | All pairs | IDs passing both orders |
|---|---:|---:|---:|---:|
| Original | 51/51 | 17/51 | 68/102 | 17/51 |
| Ownership | 51/51 | 51/51 | 102/102 | 51/51 |

All 34 failed pairs received Yes twice. For example, the original prompt accepted 101-68-8 as product with “Product CAS: 104-76-7” followed by “Ingredient CAS: 101-68-8”. Reversing the rows yielded No for this claim. The explicit rule also gave No with the original row order. Literal inclusion always returns Yes and passes zero pairs. Reading the number after the exact product label solves every pair by construction.

## Nuances and verification

[Independent reconstruction](../../logs/TASK-097/verify.py) rebuilt the full crossing and verified raw verdicts. [Log](../../logs/TASK-097/verification.txt). Under this exact template, changing order also changes which label appears last and which number is closer to the question. A general recency mechanism is unproven. The rule contains several clauses. The extra wording and length are confounded. The same rule on short ingredient spans in EXP-24 left 49/49 false acceptances intact. Synthetic label following does not establish reliable source interpretation.

## Decisions for Farit

Keep the paired role test as a regression check. Before considering a prompt change, require gains on real cases with clear and ambiguous ownership and adequate positive controls.
