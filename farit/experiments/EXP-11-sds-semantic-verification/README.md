# EXP-11 — SDS evidence verification on reviewed cases

11 November 2026 · Completed dev pilot, independently recounted · [Supervisor priority](../../steering/2026-11-05-note.md#follow-up-and-current-status)

## Why

Can simple checks for ownership and qualifications catch the evidence errors found in the reviewed SDS predictions while keeping sufficiently supported answers? Does a contextual verifier make better decisions when it receives the same claim, citation, source context, and policy?

## Method

Each input specifies the target owner, field, unchanged claim to verify, and cited text. Both new methods receive the same OCR page. For the component controls, they also receive component names and aliases, plus the first four lines of up to two previous OCR pages. Context resolves what the cited text refers to and whether a qualifier was cut off. A fact elsewhere on the page cannot replace missing evidence in the citation.

```mermaid
flowchart LR
  A[Claim, citation and OCR context] --> B[Simple rules]
  A --> C[Contextual JSON verifier]
  P[Shared pilot policy] --> B
  P --> C
  B --> D[Compare with source-reviewed decisions]
  C --> D
  D --> E[Acceptance, rejection, review and cost]
```

The inputs are 28 cases across nine dev PDFs. Eleven are unchanged M4/OCR predictions from the 73 EXP-09 OCR-strict passes. Four of the eleven have insufficient citations under the reviewed policy. Three of those four share the same `3.1 N/A` quotation in sds_12. The remaining inputs are six alternative citations or proofs, four correct component targets, and seven constructed negative controls. The positive references come from the recorded human decisions and five AI-reviewed saved examples with an additional source check. The component swaps are controlled probes under the approved per-component target. The kit-level records from the frozen run are outside those probes.

## Config

- **Simple rules** use scope headings and aliases, a guard for a qualifier cut off on the same line, comparison operators, the direct-form rule, and the scoped 100 wt% composition rule. Remaining checks reuse the lexical support implementation.
- **Contextual models** use local Qwen3.5-2B-MLX-4bit and Qwen2.5-7B-Instruct-4bit at temperature 0 and up to 192 generated tokens. The prompt requests a JSON verdict, cited owner and reason. The 2B model uses the non-thinking template. The parser accepts plain or fenced JSON. Missing or invalid fields go to review.
- **Legacy support** is a reference for the old support axis. It reads the citation and claim. The main comparison uses the two methods that both receive the OCR context. Box geometry and retrieval are outside the verification experiment.

The [policy](policy.txt), [inputs](cases.json), [reference decisions](reference.json), and [protocol hashes](../../logs/TASK-051/protocol.json) were saved before generation. Reference decisions and review IDs are absent from the model payload. The [original human review](../../results/sds_accepted_review_20261107/full_review_20261108.md#human-evidence-judgments) records the source judgments and policy decisions used here.

## Results

| Method | Unsupported accepted / 11 | Supported pairs kept / 17 | Supported pairs rejected / 17 | Review among supported / unsupported |
|---|---:|---:|---:|---:|
| Legacy support | 9 | 16 | 0 | 1 / 1 |
| Simple rules | 0 | 17 | 0 | 0 / 0 |
| Qwen3.5 2B | 3 | 8 | 5 | 4 / 4 |
| Qwen2.5 7B | 7 | 12 | 5 | 0 / 1 |

On the 11 saved predictions, legacy support accepts all four insufficient citations and all seven sufficient ones. The simple rules reject all four and retain all seven. The 2B model accepts none of the four, rejects one and sends three to review. It retains four of seven supported pairs. The 7B model accepts two of the four, rejects one and sends one to review. It retains all seven supported pairs. [Case decisions and source pages](case_results.md) · [Counts and cost](results.json)

Both models accept the two Part A/B swaps in sds_18, where the value and citation text are identical across the components. The rules attach each citation to the preceding component title. In the R05 control with the 100 wt% row removed from the evidence, 7B cites that row from the surrounding OCR text and accepts the shortened proof. It also uses the omitted DOT qualification from the page to accept the clipped A12 quote. [R10 swap](case_results.md#r10-1-swap) · [R05 premise removal](case_results.md#r05-qualifier-only) · [A12 clipped condition](case_results.md#a12-no-condition)

The 2B model omits the owner field in five responses. A post-run check that reads only the verdict in those five recovers three matching decisions and reveals two further false rejections. The 7B model returns the answer state `NOT_APPLICABLE` as a verdict once. All 56 generations stop normally within the token cap. The primary scores keep the frozen JSON requirement. [Raw-format checks](../../logs/TASK-051/verification.json)

| Method | Local generations | Input tokens | Output tokens | Wall time |
|---|---:|---:|---:|---:|
| Legacy support | 0 | 0 | 0 | 0.002 s |
| Simple rules | 0 | 0 | 0 | 0.012 s |
| Qwen3.5 2B | 28 | 33,772 | 2,254 | 103.0 s |
| Qwen2.5 7B | 28 | 33,654 | 1,848 | 311.9 s |

Rule times sum evaluations on prepared inputs. Model times cover local loading, weight hashing and generation with cached weights, plus response writes. Common input preparation and both rule runs took 0.184 s. The two model runs took 414.9 s in total and incurred $0 in API charges. Local electricity and reviewer time were unmetered. [Rule and setup timing](../../logs/TASK-051/prepare_timing.json) · [2B runtime](../../logs/TASK-051/qwen35_2b/runtime.json) · [7B runtime](../../logs/TASK-051/qwen25_7b/runtime.json)

## Nuances

The rules were designed from these reviewed cases. The prompt describes the same decisions, including the treatment of a bare `3.1 N/A` and the scoped 100 wt% row. The comparison tests implementation and policy following on known dev examples. Component inventories are supplied, so finding the components in a new document remains a separate problem. Paired controls and repeated citations are dependent observations.

The preservation denominator is the set of supported claim–citation pairs. The four unsupported saved citations have correct state and value under the review decisions. A verifier can withhold acceptance and keep their proposed answer available for review or evidence repair. Every method in this pilot leaves the input answer intact. Successful evidence repair and end-to-end answer preservation require a separate measurement.

The scores use verdicts. Explanations can disagree with the verdict or miss the decisive issue. For the clipped A12 quote, 2B reaches the expected rejection while incorrectly claiming that the quoted state contradicts the answer state. [A12 explanations](case_results.md#a12-no-condition)

## Verification

The independent check rejoined the saved predictions to the 73 frozen EXP-09 passes, bound all 29 cited fragments to OCR, verified the exact model payload and component counterfactuals, parsed raw outputs and recomputed the count matrices and token totals. The case audit separately checked source passages and reference provenance. For A03, the raw page places the quoted row under VOC before Section 9. Legacy support accepts it, the rules and 2B reject it, and 7B returns an invalid verdict. The repository suite passed all 68 tests. [Independent recount](../../logs/TASK-051/verification.json) · [Critic review](../../steering/reviews/2026-11-11-critic-sds-semantic-verifier.md)

## Decisions for Farit

- The pilot counts a direct citation that cuts off the DOT condition as insufficient even when a separate page independently supports the answer. The original A12 decision covers the full quotation.
- The simple rules use the supplied component aliases and visible headings. A follow-up can test whether the same rules work when the heading varies or the owner has to be recovered from a longer section.
- The result supports keeping the simple rules as the comparison baseline. A claim about their coverage, or about a residual that requires a contextual model, needs a new source-reviewed set with the rules frozen before selection.
- The existing review delta holds the proposed dependent-field targets. Global gold integration and bbox policy are separate decisions.

## Reproduce

Run from the repository root. Model runs use the pinned cached snapshots and local Metal access. The scoring step replays the saved raw responses.

```sh
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_semantic_verifier.py prepare
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_semantic_verifier.py run --model qwen35_2b
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_semantic_verifier.py run --model qwen25_7b
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_semantic_verifier.py score
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/logs/TASK-051/verify.py
```
