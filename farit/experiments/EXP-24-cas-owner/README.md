# EXP-24 · Can M5 distinguish an ingredient CAS from a product CAS?

25 December 2026 · Local dev diagnostic · [Feedback 3–4](../../steering/2026-12-17-note.md) · [Design](../../logs/TASK-097/design.md) · [Code](../../src/analysis/m5_probes.py) · [By sheet](../../results/exp23_24_mlx/cas.md)

## Why and method

A real quote can support a different entity. For every annotated ingredient with a CAS on a dev mixture whose product CAS is NOT_APPLICABLE, present that number as a product claim. Positive controls use every PRESENT product CAS. Gold defines target correctness. Short spans can leave ownership ambiguous. No gold label or separate product form field enters M5. Windows can contain explicit mixture cues.

```mermaid
flowchart LR
 A[49 ingredient rows on 11 mixtures + 3 substance controls] --> B[Annotated CAS span or native row window]
 B --> C[Original M5 or explicit ownership instruction]
 C --> D[Count Yes by target and sheet]
```

## Configuration

Qwen3.5-2B MLX 4-bit, revision 93760be4f1f69842a46bc13dbdc0f19e291392a3, Apple M2, greedy non-thinking, 200-token cap. First annotated span containing the CAS or up to two visual rows on each side of its first literal appearance on the cited native page. No fallback needed. 208 distinct requests, 116.7 generation seconds, 47,998 input and 208 output tokens. All verdicts parsed.

## Results

| Input | False Yes on ingredient claims | True Yes on products |
|---|---:|---:|
| Span | 49/49 | 3/3 |
| Span + ownership rule | 49/49 | 3/3 |
| Window | 49/49 | 3/3 |
| Window + ownership rule | 46/49 | 3/3 |

All native spans and windows occur on their cited pages and contain the proposed number. Both simple tests pass every claim. Only the combined change flipped three answers to No, one on 02 and two on 18. Every mixture still had a false acceptance. On 08 the wider window includes the ingredient name and 6.99 % content. M5 still answered Yes for 1417782-03-6 in every condition.

## Nuances and verification

[Post-hoc cross-check](../../src/analysis/cas_replay.py) on actual EXP-17/21 PRESENT product CAS outputs, pooled over prompts and layers, with repeated observations. Of 38 candidates, 9 were SV-correct. Six lacked citations and six received No. M5 released 26 including 8 correct. Adding page presence retained 18 including 4 correct. Of the 14 wrong survivors, 9 matched an annotated ingredient on four sheets. Seven came from mixtures 07, 08 and 09. Two came from article 17, outside the mixture-only probe. Matching alone cannot identify the model’s reasoning. P0 contributed no PRESENT claims. This is a conditional slice, with no estimate of production prevalence.

[After inspecting the survivors](../../results/exp23_24_mlx/survivors.md) we applied a simple string pattern. It filtered out the five other errors. All nine ingredient matches remained. The four SV-correct survivors are repetitions on 16. The same pattern alone retains 31 of 38 outputs, including all nine correct ones and 14 wrong ingredient matches. No registry check was performed.

[Independent check](../../logs/TASK-097/verify.py) reconstructs cases and requests from dev gold, checks answer hashes, native spans and raw verdicts and rescores the real candidates. The synthetic probes stress a known error mode. Multiple ingredients share documents, 14 come from 02 alone. Three positive controls cannot establish a safe release rate. The native window varies in length and may refer to another occurrence. [Explicit labels](../EXP-25-owner-swap/README.md) separate ambiguity from sensitivity to role wording.

## Decisions for Farit

Keep uncertain ownership in review. Test proposed changes against both false releases and withheld correct answers. No production policy changed.
