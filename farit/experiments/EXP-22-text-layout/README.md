# EXP-22 · Row and column text on three previously examined dev sheets

18 Dec 2026 · MLX 4-bit (dev) · [A4](../../steering/2026-12-17-note.md) · [Code](../../src/analysis/layout_probe.py) · [All pairs](../../results/exp22_mlx/tables.md)

## Why and method

Moving a property to page one in EXP-20 changed context and page index together. Here the page and words stay fixed. Convert the mass row and preceding property into a header line and value line separated by tabs. Test original and edited mass with P0 and P2. These synthetic probes do not alter original files.

```mermaid
flowchart LR
 R[Two property rows] --> C[Headers then values]
 R --> M[Matched EXP-20 reference]
 C --> N[New completion]
 M --> E[Numeric pair and quote checks]
 N --> E
```

Qwen3.5-2B MLX 4-bit revision 93760be4f1f69842a46bc13dbdc0f19e291392a3, Apple M2, non-thinking greedy, 3000 tokens. Three selected dev sheets (04, 13, 16), native and OCR texts. 24 new calls, 567.1 generation seconds. Same [numeric and citation readout](../../src/analysis/score_edits.py) as EXP-20 with decimal equality for mass.

## Results

P2 tracked both numbers in 3/3 native pairs in each format. For OCR the result was 3/3 in rows and 2/3 in columns. The entire difference in paired numeric tracking comes from 04 OCR. On 04 OCR the edited row yielded 137. In columns the answer became 102.03 with a quote identifying the ingredient on page one. P0 never tracked both endpoints. All 24 new responses were parsed.

For P2, both values and direct quotes on the right page passed in 2/3 native row pairs and 1/3 column pairs. OCR had 1/3 in each format. Matching a quote does not ensure the label and number belong together. The only passing column pair per layer came from sds_16. All four of its column quotes include the adjacent formula. That alone does not establish a citation error. Exact state/value in another field changed on two inputs, flash point for 13 native P2 original and product form for 16 OCR P0 edited. A string change need not be an accuracy loss.

## Nuances and verification

[Independent verification](../../logs/TASK-088/check.txt) confirms two adjacent lines changed per input, their transposition, unchanged word multiset, prompt hashes and paired counts. Reordering also changes delimiters, adjacency and tokenization. Twelve input lengths stayed fixed, eight increased by one token and four decreased by one. Effects are descriptive for these inputs. No PDF rerender or new OCR was performed. These repeated local probes do not estimate the effect across unseen layouts.

## Decisions for Farit

If extending to new sheets, randomize order and separately vary row delimiters. Keep the synthetic text tests distinct from evaluations of visual layout or OCR accuracy.
