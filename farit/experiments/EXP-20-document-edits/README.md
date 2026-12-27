# EXP-20 · Synthetic value edits on three selected dev sheets

18 Dec 2026 · Local synthetic diagnostic · MLX 4-bit (dev) · [A4](../../steering/2026-12-17-note.md) · [Inputs](../../src/analysis/document_edits.py) · [Readout](../../src/analysis/score_edits.py) · [Pairs](../../results/exp20_mlx/pairs.md)

## Why and method

Does the answer track a printed value when the prompt stays fixed? We reused the EXP-16 failure examples (04, 13) and success example (16), native and OCR rows. This selection supports case comparisons only. In-memory edits only. Each original contains a unique molecular weight row. Change the digits, move that row to the top of page one, do both, remove the row, or change one unrelated date or postal digit. Separately replace all literal CAS occurrences where present. No CAS row on 13 OCR. All edits are synthetic, unsuitable as chemical reference information.

```mermaid
flowchart LR
 A[Fixed P0 or P2] --> B[Original and paired text edits]
 B --> C[Greedy M1 completion]
 C --> D[Target state and literal]
 C --> E[Does the quote contain the target on its cited page?]
```

Qwen3.5-2B MLX 4-bit, revision 93760be4f1f69842a46bc13dbdc0f19e291392a3, Apple M2, non-thinking, 3000 output tokens. Reused EXP-17 originals. 70 new core calls, 10 additional CAS and 16 additional mass calls, 2368.5 generation seconds. No gold or PDF edits. Score both endpoints jointly. Mass uses exact digits after stripping an optional unit. CAS uses literal equality. Direct quotes require the target literal and a whitespace-normalized substring on the stated page. This limited diagnostic does not use official joint scoring.

## Results

- P0 kept identifiers inapplicable on the original and changed rows. No correct mass pairs. P2 tracked all 3 mass replacements on each layer at the original position. Both answers had a matching direct quote on the cited page in 2/3 native and 1/3 OCR pairs. P2 also tracked CAS on 3/3 native and 2/2 eligible OCR pairs.
- Moving the row alone preserved numeric correctness on all three sheets under P2. Moving and editing gave 2/3 pairs per layer under the digit rule. On 04 the model wrote 137.0 for 137 and cited an unrelated ingredient row. Under decimal equality all three pairs pass numerically on both layers. The unrelated edit preserved the P2 mass numerically on all six inputs. On 16 OCR the unit disappeared, so only 2/3 OCR strings were identical.
- After deletion, P0 always returned NOT_APPLICABLE and P2 always returned PRESENT. Neither used NOT_STATED. P2 supplied numbers absent from the edited text. A response can track changed digits yet persist in answering when the row disappears.

All 70 new core outputs were recoverable by the standard parser. Only 40 were complete JSON documents. None passed the full raw LlmOutput check, with a premises issue in every extracted object. All comparisons use repaired fields. A numeric hit does not demonstrate schema compliance.

[Other fields](../../logs/TASK-086/collateral.md) changed in 6/35 P0 and 7/35 P2 edits. This counts any literal change in another parsed product state/value pair, excluding mass for the metadata control. Four P2 row deletions also changed the flash point response. The unrelated edit changed the P0 form response on 16 OCR. Removing a row tests the stated requirement to extract what is printed. The substance identity may still support a guess about a physical property.

## Exploratory follow-ups

[Marker by document](../../results/exp20_mlx/cross.md). With three CAS markers and five eligible sheet/layer combinations, P2 variants matched the original and edited CAS in 13/15 pairs. Both exceptions were 04 under marker B, where the model echoed B originally and returned the edited document value after substitution.

[Mass rotation](../../results/exp20_mlx/deletion.md) was added after observing a marker on 16. With the row present, no exact marker was returned across the three sheets, both layers and three prompt variants. With the row removed, 16 copied two of three markers on each layer. The third response was 28.01 g/mol. Sheets 04 and 13 supplied non-marker values. This follow-up is selected on the observed outcome.

## Nuances and verification

[Independent check](../../logs/TASK-086/check.txt) verifies paired edits and readouts from the archived texts. Physical inconsistency, memorized associations, formatting and location may influence responses. A row move changes context and page index. It does not test PDF rendering or OCR resilience. These few repeated sheets establish examples of behavior, not prevalence or an internal mechanism.

## Decisions for Farit

Repeat on IDH bf16 before generalization. Consider a blinded evaluation with new documents and nonchemical fields whose values can change independently. Do not treat correct pair tracking as evidence of safe abstention.
