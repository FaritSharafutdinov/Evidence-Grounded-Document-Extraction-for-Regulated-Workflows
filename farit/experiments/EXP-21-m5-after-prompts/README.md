# EXP-21 · M5 verdicts on exact markers retained after EXP-17

18 Dec 2026 · Completed MLX 4-bit (dev) diagnostic · [A3](../../steering/2026-12-17-note.md) · [Code](../../src/analysis/m5_after_prompts.py) · [All marker cases](../../results/exp21_mlx/tables.md)

## Why and method

A marker can survive M1 conversion. Test how often unchanged M5 rejects one, skips it, or accepts it. Count exact marker values in product fields after M1 conversion. Use the EXP-19 review policy on the same verdicts.

```mermaid
flowchart LR
 M[EXP-17 M1 outputs] --> C[Cited claims]
 C --> V[M5 Yes or No]
 M --> S[Skipped or unparsed]
 V --> A[Original erasure and separate review channel]
 S --> A
 A --> P[Additional page check]
```

All 20 dev documents, native/OCR, 3 M1 prompts, 840 fields. 728 M5 requests including duplicates, 432 distinct local generations, 191 seconds summed. Qwen3.5-2B MLX 4-bit at 93760be4f1f69842a46bc13dbdc0f19e291392a3 on Apple M2, non-thinking greedy, 200 tokens. Exact request caching across documents, methods and layers when M5 sees the same text. Of 120 M1 attempts, 113 were parsed. Seven failures account for 49 missing fields and remain unanswered.

## Results

Only 13 of 26 retained marker fields reached M5. It rejected 12 and accepted 1. P2 left 16 exact marker values on native and 10 on OCR. On native M5 rejected 11 and skipped 5 lacking evidence. On OCR it rejected 1, skipped 8 lacking evidence, and accepted 1. Original M5 retains unverifiable claims without citations. Review routing withholds those, but still accepts the positive verdict. The counts concern fields, not independent samples.

On sds_19 OCR the answer and its claimed quote both read 987.65 g/mol. M5 answered Yes. This text is absent from the source layer. M5 was shown the offered quote, with page number 1 but without the page text. A positive verdict here measures agreement with an invented quote.

## Exploratory control and limits

[Page presence check](../../results/exp21_mlx/page_check.md) added after discovering this case. Requiring all cited spans on their stated pages removed the last marker from the proposed automatic channel. For P2 OCR it routed 17 extra fields to review including 6 correct answers. Applied separately to EXP-19 bf16, it held 8 additional native and 10 OCR answers, all SV-correct. No held answer was joint-correct, in part because the evaluator uses the same occurrence test. This is not an independent proof of semantic support. P0/P1/P2 changes affect which fields are available to verify.

## Verification and decisions for Farit

[Independent check](../../logs/TASK-087/check.txt) verifies the verdicts against the raw request archive and recomputes the original policy and page matches. [Replay instructions](../../logs/TASK-087/README.md). Decide whether missing page matches should always force review. Escalating a claim preserves the answer for inspection and does not establish source absence. No changes were made to the original S4 tables or serving policy.
