# EXP-16 · Leave-one-out field modes and M1 errors on 20 dev sheets

17 December 2026 · Completed and checked locally · Dev diagnostic, frozen S4 replay. [Feedback A1 and A4](../../steering/2026-12-17-note.md) · [Code](../../src/analysis/prior_m1.py) · [Tables](../../results/exp16_prior_m1/tables.md) · [M1 cases](../../results/exp16_prior_m1/cases.md)

## Why

How much answer accuracy is attainable without reading the target sheet? Where does M1 fail when a printed value conflicts with the field mode?

## Method and configuration

```mermaid
flowchart LR
  G[Dev gold v1.3] --> L[Leave one sheet out per field]
  L --> S[Agreement, ties and unique conflicts]
  P[Frozen M1 to M6 predictions] --> E[S4 evaluator]
  E --> S
  S --> T[Field and evidence counts]
  D[PDF and reconstructed rows] --> C[Compare product and ingredient output]
  P --> C
```

20 dev sheets, 140 product fields, 134 requiring evidence. Qwen/Qwen3.5-2B except M4 rules. Native and OCR evaluated separately. Local Python 3.11.15 on arm64 macOS, PyMuPDF 1.28.2. No new extraction calls. Each control uses the most frequent pair of state and trimmed lower-case value among the other 19 sheets. For compatibility, ties take the first donor in filename order. Report all ties separately. The control has no citations. Exact match and evaluator state + value (SV) differ because the evaluator accepts variants.

The 19 cases are selected by gold, a unique conflicting mode and explicit PRESENT evidence, independently of whether M1 failed. The five misses on 04/13 are outcome-selected examples. Both analyses reuse the same dev corpus.

## Results

| Slice | N | Prior exact | M1 exact | M1 SV | M1 joint | M4 SV | M4 joint |
|---|---:|---:|---:|---:|---:|---:|---:|
| All, native |140|69|112|119|26|107|77|
| Derived excluding ABSENT, native |43|42|43|43|0|27|16|
| Unique mode conflicts, native |31|0|12|14|5|26|23|
| Unique mode conflicts, OCR |31|0|7|13|1|23|13|
| Explicit conflicts, native |24|0|11|13|5|19|16|
| Explicit conflicts, OCR |24|0|6|12|1|16|6|
| Explicit PRESENT conflicts, native |19|0|10|12|5|14|12|
| Explicit PRESENT conflicts, OCR |19|0|6|12|1|12|5|

The zero on conflicts follows from selection. Among 71 exact disagreements, 40 are product and supplier names with 19 singleton donors each. The remaining 31 fields span 15 sheets. M1 native produced 14 evaluator-correct answers, 14 wrong modal answers and 3 other errors. Nine modal errors concern identifiers on three sheets. Five are printed values and four are absent fields assigned NOT_APPLICABLE. The 31 conflicts include six ABSENT cases where joint requires no citation, one composition inference and 24 explicit cases. Five explicit cases state non-applicability.

**Exploratory subset.** Among 19 explicitly stated PRESENT conflicts on 12 sheets, M1 made the same seven SV errors on both layers. All seven matched the mode. They cluster on four sheets, including five identifier errors on two sheets. This finding uses evaluator SV, not strict string equality. The layers are paired observations.

M4 has higher native SV and joint on the selected conflicts, while M1 has higher overall native SV.

## Nuances

On both sds_04 and sds_13, native M1 stored the correct ingredient CAS while marking product CAS inapplicable. On sds_16 all three identifiers passed joint on native. OCR preserved their answers but failed two bounding boxes. Template, position, substance and prompt are confounded. These observations cannot establish a causal mechanism or a population rate.

## Verification

[Independent check](../../logs/TASK-082/verify.py) reproduced prior assignments and SV from dev gold and predictions and checked every method axis against the legacy export. [Log](../../logs/TASK-082/check.txt). [Trace](../../results/exp16_prior_m1/trace.json) includes reconstructed cache keys. [Regeneration hashes](../../logs/TASK-082/replay.sha256) match on a second local replay of the saved inputs. Raw canonical completions were unavailable at those keys, so parser effects and server-side truncation remain unresolved.

## Decisions for Farit

Keep the full disagreement table for comparison and use the unique-mode subset for diagnosing frequent-answer errors? Test a neutral example in M1 before changing extraction rules? Keep gold and frozen predictions unchanged throughout.

### Exploratory uncertainty supplement · TASK-090

[Interactive walkthrough](../../results/exp16_prior_m1/play.html) · [Verification and caveats](../../logs/TASK-090/README.md). Native M1 SV was 14/31 (45.2%, central 95% of bootstrap draws 23.6–73.9%) on unique conflicts and 12/19 (63.2%, 33.3–92.9%) on the nested printed subset. Paired document bootstrap with original LOO predictions and strata held fixed. This contrast describes field composition. These conditional ranges on 20 nonrandom sheets establish neither population coverage nor statistical significance. [Separate review](../../steering/reviews/2026-12-25-critic-exp16-bootstrap.md).
