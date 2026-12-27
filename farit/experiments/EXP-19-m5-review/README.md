# EXP-19 · Keep the answer when evidence fails

18 Dec 2026 · Completed offline policy comparison · [Feedback A2](../../steering/2026-12-17-note.md) · [Policy](../../src/extraction/m5_review.py) · [Replay](../../src/analysis/replay_m5.py) · [Review queue](../../results/exp19_m5_review/tables.md)

## Why and method

Does the original M5 conflate citation rejection with source absence? We compared releasing all M1 answers, original M5, and a separate review policy. A positive verdict on a cited claim with nonblank spans qualifies it for the simulated automatic channel. Other candidates remain available for review. Missing, skipped, error and unparsed cases have separate statuses. No gold enters routing.

```mermaid
flowchart LR
 M[Canonical M1 candidates] --> V[Reconstruct M5 decisions]
 C[Call records and M5 output] --> V
 V --> Y[Yes with citation]
 V --> R[Review with candidate intact]
 Y --> E[Evaluate coverage and accuracy]
 R --> E
```

Qwen/Qwen3.5-2B bf16, frozen canonical S4, dev v1.3, 20 documents and 140 product fields per layer. Python 3.11 on Apple M2, no new inference. We recovered decisions from called field IDs, equality of stored predictions and M5 rejection rationales. Raw verifier completions are unavailable in this replay. The original [M5 prompt](../../src/extraction/methods.py#L825) uses the claim, page number and offered quote. As in EXP-21, it has no independent view of the page text. Each layer has 139 calls and one skipped field.

## Results

SV means state and value under the evaluator. Joint requires every applicable axis.

| Layer | M1 SV | Original M5 SV | Automatic fields | Automatic SV | Automatic joint | Review fields | Correct SV held | Joint held |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Native |119|66|67|61|24|73|58|2|
| OCR |118|67|66|61|16|74|57|0|

Original M5 lost 58 correct native answers and gained 5 by predicting absence. OCR lost 57 and gained 6. Preserving all candidates reproduces M1 by construction. The correct answers held for review are not credited as released. No reviewer success rate is assumed. The simulated automatic channel still contains 6 native and 5 OCR answer errors. A positive verifier verdict does not guarantee correct localization.

Every one of the 20 sheets on each layer has a field in review. Conditional joint among proposed releases is 24/67 native and 16/66 OCR, giving 24/140 and 16/140 across all inputs. On both layers four proposed releases pass support despite a wrong answer. All original M5 gains come from ABSENT cases. The revised policy protects against erasure but cannot resolve those cases by itself.

## Nuances and verification

On native sds_10 flash_point the rejected M1 candidate passes every axis. Conversely, sds_01 product_name passed the verifier while failing span and bbox. M5 is a support classifier, and these checks measure different properties. [Independent verification](../../logs/TASK-085/verify.py) compares raw predictions, the call ledger and the earlier axis export. [Checks](../../logs/TASK-085/check.txt) · [Decisions](../../results/exp19_m5_review/decisions.json). The original pipeline remains unchanged.

## Decisions for Farit

Consider retaining claim and evidence verdict separately as the default. Do not treat Yes as sufficient for automatic release. Measure review effort and error tolerance before selecting a release policy.
