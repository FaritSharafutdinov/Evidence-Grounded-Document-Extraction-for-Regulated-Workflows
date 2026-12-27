# EXP-26 · Cross-model check of CAS ownership

25 December 2026 · Local dev diagnostic · [Feedback 3–4](../../steering/2026-12-17-note.md) · [Design](../../logs/TASK-097/followup.md) · [Runner](../../src/analysis/owner_transfer.py) · [Tables](../../results/exp26_mlx/transfer.md)

## Why and method

Does the contrast between real fragments and explicit role labels persist on another model? The real-fragment task uses constructed claims with actual evidence. The two-line task uses synthetic labels. Selection of the second model followed EXP-24. The subset for the synthetic task was fixed before either model ran EXP-25 inputs.

```mermaid
flowchart LR
 A[All 208 EXP-24 requests] --> C[Same system and user messages]
 B[88 EXP-25 requests at 11 sorted ranks] --> C
 C --> D[Reuse 2B and generate 7B]
 D --> E[Compare decisions on the same inputs]
```

## Configuration

Apple M2, local MLX 4-bit, Qwen2.5-7B-Instruct at c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed compared with cached Qwen3.5-2B from [EXP-24](../EXP-24-cas-owner/README.md) and [EXP-25](../EXP-25-owner-swap/README.md). Greedy non-thinking, cap 200 tokens. Each model uses its own chat template. Synthetic selection uses zero-based sorted ranks 0, 5, …, 50. 296 new requests, 656.01 generation seconds, 62,566 input and 296 output tokens. All parsed.

## Results

| Input | False Yes 2B | False Yes 7B | True Yes 2B | True Yes 7B |
|---|---:|---:|---:|---:|
| Span | 49/49 | 49/49 | 3/3 | 3/3 |
| Span + ownership rule | 49/49 | 49/49 | 3/3 | 3/3 |
| Window | 49/49 | 25/49 | 3/3 | 3/3 |
| Window + ownership rule | 46/49 | 14/49 | 3/3 | 1/3 |

On ingredient windows, 12 false Yes decisions changed to No and 1 changed from No to a false Yes. The latter was SDS 18, CAS 25686-28-6. These are paired changes on 7B when adding the ownership instruction.

On 7B the window alone left false acceptances on 8 of 11 mixtures. Adding the rule reduced that count to 6 but withheld the correct CAS on 04 and 13. Both controls have ingredient-list cues in their windows. The remaining positive on 16 has a CAS label near the product details. The association does not establish why the model rejected the other two.

Synthetic paired success requires Yes on product and No on ingredient for the same number in the same position. Each ID contributes both row orders.

| Instruction | 2B | 7B |
|---|---:|---:|
| Original | 16/22 | 19/22 |
| Ownership | 22/22 | 11/22 |

On 7B the aggregate hides a row-order effect. The last column requires both pairs for the same ID to pass.

| 7B instruction | Target first | Target second | All pairs | IDs passing both orders |
|---|---:|---:|---:|---:|
| Original | 8/11 | 11/11 | 19/22 | 8/11 |
| Ownership | 0/11 | 11/11 | 11/22 | 0/11 |

With the ownership rule, every target-first pair received No twice. The model rejected the valid product claim along with the invalid ingredient claim. This result is specific to the two-line template and selected identifiers.

## Nuances and verification

[Independent check](../../logs/TASK-097/verify_transfer.py) matches raw request content, verdicts and model configuration. [Sheet counts](../../logs/TASK-097/sheets.txt) · [Matched outcomes](../../logs/TASK-097/transfer.txt). A prompt alone cannot supply absent context. Ingredient rows share sheets. Three positives provide little information about false rejection rates. Model generation, architecture, tokenizer and template differ, so parameter count alone cannot explain this comparison. The synthetic subset is deterministic and small.

## Decisions for Farit

Retain the window-only variant as a research comparison. The combined variant needs explicit positive controls for pure substances described in composition tables. No default release rule is justified by these data.
