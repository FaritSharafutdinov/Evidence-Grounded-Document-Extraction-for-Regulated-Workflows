# EXP-13 — Verifier comparison for supervisor priority 3

12 November 2026 · Verified replay of EXP-11 and EXP-12 · [Requested comparison](../../steering/2026-11-05-note.md#follow-up-and-current-status)

## Why and method

Can inexpensive owner and qualifier rules detect source-confirmed evidence errors while preserving correctly supported answers? Does a contextual verifier improve that trade-off on the same inputs?

```mermaid
flowchart LR
  A[Fixed claim, citation and OCR context] --> B[Simple rules]
  A --> C[Contextual JSON verifier]
  B --> D[Compare with source-reviewed verdict]
  C --> D
  D --> E[False acceptance, preservation, rejection and cost]
```

EXP-11 used the cases that informed the simple rules. EXP-12 reused the rules and model prompt on different dev SDSs. Both compared support decisions for the same claim, citation and OCR context. The legacy support axis provides the lexical reference. The contextual arms used local Qwen3.5-2B-MLX-4bit and Qwen2.5-7B-Instruct-4bit. The rules and original model outputs are fixed for this replay. [EXP-11](../EXP-11-sds-semantic-verification/README.md) · [EXP-12](../EXP-12-frozen-verifier-transfer/README.md)

## Results on the main inputs

| Set and method | Supported pairs kept | Unsupported pairs accepted | Supported pairs rejected | Review among supported / unsupported |
|---|---:|---:|---:|---:|
| EXP-11 · legacy support | 16/17 | 9/11 | 0/17 | 1 / 1 |
| EXP-11 · simple rules | 17/17 | 0/11 | 0/17 | 0 / 0 |
| EXP-11 · Qwen3.5 2B | 8/17 | 3/11 | 5/17 | 4 / 4 |
| EXP-11 · Qwen2.5 7B | 12/17 | 7/11 | 5/17 | 0 / 1 |
| EXP-12 · legacy support | 10/10 | 11/12 | 0/10 | 0 / 0 |
| EXP-12 · simple rules | 9/10 | 8/12 | 0/10 | 1 / 2 |
| EXP-12 · Qwen3.5 2B | 4/10 | 1/12 | 2/10 | 4 / 10 |
| EXP-12 · Qwen2.5 7B | 10/10 | 11/12 | 0/10 | 0 / 0 |

In EXP-12 the 7B model and legacy support have the same headline counts. They catch different errors. The 2B model accepts fewer bad pairs and passes fewer sufficient ones. These counts describe purpose-selected cases from previously examined dev documents.

## What happened to the saved M4 answers

Each cell below is **accept / reject / review**. The positive cohort has matching state and value and a sufficient citation. The negative cohort contains source-confirmed insufficiency. EXP-11's four insufficient citations accompany correct answers and come from two source families. EXP-12's five clear cases already failed the previous full evaluation. The REF case remains in the original EXP-12 main table and is outside the clear-case subtotal because the accepted scope of `product_name` can affect its label. [Per-claim cohort membership](../../logs/TASK-055/verifier-closeout.json)

| Method | EXP-11 · sufficient saved answers (7) | EXP-11 · correct answers with bad citations (4) | EXP-12 · sufficient saved answer (1) | EXP-12 · source-confirmed errors (5) |
|---|---:|---:|---:|---:|
| Legacy support | 7 / 0 / 0 | 4 / 0 / 0 | 1 / 0 / 0 | 5 / 0 / 0 |
| Simple rules | 7 / 0 / 0 | 0 / 4 / 0 | 1 / 0 / 0 | 4 / 0 / 1 |
| Qwen3.5 2B | 4 / 2 / 1 | 0 / 1 / 3 | 0 / 0 / 1 | 0 / 1 / 4 |
| Qwen2.5 7B | 7 / 0 / 0 | 2 / 1 / 1 | 1 / 0 / 0 | 5 / 0 / 0 |

For the four correct answers with insufficient citations, rejection is a decision about the evidence. The original claim stays available for review or replacement of its evidence. The comparison measures accepted supported pairs and gives the disposition of correct answers with bad citations. It does not measure recovery after evidence repair.

Reading only a valid verdict from the already generated JSON changes the EXP-12 2B result from 4/10 to 5/10 supported pairs kept, and from 2/10 to 3/10 supported pairs rejected. Incorrect acceptance remains 1/12. Explicit rejection of unsupported pairs rises from 1/12 to 8/12 as several malformed outputs move out of review. The strict table above preserves the original contract. This sensitivity isolates parsing of the existing output.

## Cost

| Method | Local model generations | Input tokens | Output tokens | Recorded wall time |
|---|---:|---:|---:|---:|
| Legacy support | 0 | 0 | 0 | 0.004 s |
| Simple rules | 0 | 0 | 0 | 0.021 s |
| Qwen3.5 2B | 54 | 68,065 | 4,066 | 204.9 s |
| Qwen2.5 7B | 54 | 67,770 | 3,503 | 716.3 s |

Cost covers the full original runs, including the four EXP-12 continuation inputs. Rule times sum evaluation on prepared inputs. Model times include load, hashing and generation on the local machine. The 108 generations took 921.2 s and incurred $0 in API charges. This replay made zero model calls. Electricity and annotation time were unmetered. [Original costs and replay](../../logs/TASK-055/verifier-closeout.json)

## Component targets

The approved machine-readable delta applied to the frozen dev v1.3 product fields yields 149 targets, including 18 component targets. Binding the saved M4 outputs by document, owner and field matches 131 product targets. The 18 component targets have no matching saved prediction. Nine obsolete product-scope outputs stay outside the target set. This is prediction coverage for the candidate, independent of joint accuracy.

For sds_11 and sds_18, the same flash-point state and value can be attached to either owner. In 16 layer-specific reference controls, the check matches all eight correct-owner citations and rejects all eight swaps. The lookup matches page and normalized quote against approved references by owner. This tests scoped alignment for known references. New quotations require a separate owner check. [Candidate targets](../../results/sds_accepted_review_20261107/scoped_dev_v1.4_candidate.json) · [Exact controls](../../logs/TASK-055/scoped-target-check.json)

## Verification

The replay checks frozen input hashes, reads all raw JSON responses, recomputes both tables and rejoins saved claims to their state and value axes. A separate scoped check verifies owner keys, resolves same-document proof references and checks native and OCR owner controls.

## Decisions for Farit

The third priority has a bounded result. The simple rules are effective on the cases that informed them and have gaps on other dev SDSs. Neither tested contextual configuration demonstrates an improvement over the rules on both preservation and incorrect acceptance in EXP-12. These results support retaining simple rules as a comparison and measuring evidence repair separately. A full revised benchmark needs owner-scoped extractor outputs and a final localization criterion. [Approved evaluation policy](../../decisions/DEC-009-sds-review-and-evaluation-policy.md)

The replay uses the original pilot verdicts. In the pilot, `UNSUPPORTED` means the evidence is insufficient, including a bare `3.1 N/A`. DEC-009 specifies `undecidable` and review for a bare cue when scoring a future run. REF stays visible in the original EXP-12 table and outside the subtotal of source-confirmed saved errors.
