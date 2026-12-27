# EXP-27 · Which page representation accepts the citation?

25 December 2026 · Offline dev diagnostic · [Feedback 3–4](../../steering/2026-12-17-note.md) · [Plan](../../logs/TASK-097/followup.md) · [Code](../../src/analysis/page_orders.py) · [All layers](../../results/exp27_orders/tables.md) · [Source examples](../../results/explorer_probes.html#orders)

## Why and method

Inspection of SDS 20, page 1, during EXP-24 exposed a false adjacency across columns. The page check accepts a span if its normalized text occurs in either reading order or reconstructed visual rows. What changes if we require both representations? This is a post-hoc sensitivity check.

```mermaid
flowchart LR
 M[EXP-21 automatic candidates] --> S[Each cited span on its own page]
 S --> A[Reading order]
 S --> B[Visual rows]
 A --> C[Classify candidate by successful orders]
 B --> C
 C --> D[Count affected fields and SV]
```

## Configuration

No new inference. All seven product fields eligible. 415 simulated automatic releases from local MLX 4-bit across P0/P1/P2 plus 133 from the separate EXP-19 frozen bf16 replay. Native and OCR evaluated separately. A candidate passes one order if every cited span passes that order. A mixed candidate needs different orders for different spans. No use of joint as an independent validation signal.

## Results

Native candidates. Held means additional review relative to the per-span union.

| Series | M5 releases | Either | Both | Held | SV-correct held |
|---|---:|---:|---:|---:|---:|
| P0 | 56 | 51 | 43 | 8 | 6 |
| P1 | 67 | 58 | 49 | 9 | 5 |
| P2 | 79 | 63 | 51 | 12 | 6 |
| Frozen bf16 | 67 | 59 | 50 | 9 | 7 |

On native P2, 11 candidates passed only visual rows and one passed only reading order. None required mixing orders across spans. On OCR the two policies agreed for every simulated release here. This does not establish order invariance on other data.

## Nuances and verification

On [20, page 1](../../../documents/sds_20.pdf#page=1) the ingredient table places 104-76-7 under CAS and 203-234-3 under EC. Row reconstruction yields “104-76-7 CAS No. 203-234-3 EC No.” The P1 and P2 native outputs cite “CAS No. 203-234-3” and return the EC number as product CAS. Even the actual CAS belongs to the ingredient. Frozen bf16 has the same premise for a different answer, NOT_APPLICABLE, which is SV-correct but unsupported by that fragment alone. [12, page 1](../../../documents/sds_12.pdf#page=1) also has a rows-only match for an EC number in P2. These examples were selected after inspection. Order sensitivity alone does not establish semantic error.

[Independent check](../../logs/TASK-097/verify_orders.py) rebuilds the eligible set, forces the existing occurrence test to use each representation individually and rescores SV. [Log](../../logs/TASK-097/orders.txt). Repeated fields on the same document are correlated.

## Decisions for Farit

Keep order disagreement as a review signal for table cells. Do not equate it with source absence or use it as an automatic rejection criterion. A future check should preserve column headers and row ownership together.
