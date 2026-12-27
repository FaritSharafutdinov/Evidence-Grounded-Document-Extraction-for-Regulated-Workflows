# EXP-18 · CAS marker rotation on 20 dev sheets and secondary probes on four

18 Dec 2026 · Completed, MLX 4-bit (dev) only · [A3](../../steering/2026-12-17-note.md) · [Interactive audit](../../results/exp18_mlx/index.html) · [Code](../../src/analysis/controlled_ablation.py)

## Why and method

EXP-17 changed several cues together. Here one P2 example literal changes at a time, keeping user input and rendered token count fixed. The primary endpoint requires the exact current CAS marker in the raw product CAS value for A, B and C on the same input. Missing objects count as misses.

```mermaid
flowchart LR
  A[P2 reference] --> B[Replace one example literal]
  B --> C[Extract first JSON object]
  C --> D[Exact match before and after repair]
  E[P0 reference] --> F[Schema or one cue intervention]
  F --> G[Paired M1 scores]
```

Apple M2, mlx-community/Qwen3.5-2B-MLX-4bit revision 93760be4f1f69842a46bc13dbdc0f19e291392a3, greedy non-thinking, 3000 tokens, native/OCR, 20 dev documents. 236 new requests including four P2 repeats, plus 80 EXP-17 references. Generation time summed to 7847.4 seconds. No guided decoding. [Formats](../../results/exp18_mlx/formats.json).

## Results

[Rotation](../../results/exp18_mlx/rotation.md). Complete CAS triples with three extractable objects covered 17/20 native and 17/20 OCR sheets. Only 15 sheets were complete on both layers. Native followed A/B/C in the intended raw field on 2 sheets, OCR on 4. On complete triples this is 2/17 and 4/17. After processing, only sds_03 on native and sds_10 and sds_19 on OCR retained all three. No sheet retained all three on both layers. B and C are synthetic strings with invalid CAS check digits. Only literal transport was tested. With only the two new markers B/C the raw counts were 4 and 5. No inactive CAS marker occurred in these outputs. On sds_03 native the model followed all three rotations for each of CAS, formula and mass. Formula and mass each tracked all three on sds_03 OCR too. These secondary tests cover four purposefully selected sheets, including two prior echoes. On sds_04 both layers returned the correct CAS under A and C but copied B.

[Controls](../../results/exp18_mlx/controls.md). P3 supplied the schema without a filled example. All seven fields were plain strings on 19 native and 18 OCR sheets. Joint was zero on both layers. P4 changed MIXTURE to SUBSTANCE alone. Among paired extractable objects the corresponding switch occurred on 12 of 17 native and 15 of 19 OCR sheets. Conditional on P0 MIXTURE this is 12/14 and 15/18. P5 changed only three identifier states to NOT_STATED. Of 48 native and 57 OCR paired identifier fields originally NOT_APPLICABLE, 45 and 57 switched. Only four switches per layer matched gold. These are cue-conflict probes, not proposed replacements.

## Nuances and verification

P4 and P5 deliberately leave incompatible surrounding clues. Fields cluster within sheets. Layers share documents. The zero-filled A marker may behave differently from B and C. This tests the local model and parser only. [Verification](../../logs/TASK-084/verification.txt) reproduces the prompts, marker checks and scoring. Four repeat responses on 03 and 04 matched EXP-17 byte for byte, with no wider determinism claim. [Transitions](../../logs/TASK-084/transitions.md) · [Scorer](../../src/analysis/score_controlled.py).

## Decisions for Farit

Retain the historical prompt for comparison. Test document edits independently from prompt changes. Repeat on the canonical bf16 configuration before drawing conclusions about the hub model.
