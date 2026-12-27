# EXP-12 — Frozen evidence verifier on different SDS documents

11 November 2026 · Completed development follow-up, independently recounted · [EXP-11 baseline](../EXP-11-sds-semantic-verification/README.md) · [Supervisor priority](../../steering/2026-11-05-note.md#follow-up-and-current-status)

## Why

The simple rules in EXP-11 matched all references on the cases that informed their design. This follow-up checks where those rules fail on other development documents and whether either contextual verifier handles the same cases better.

## Method

The experiment checks 26 inputs from seven dev PDFs outside EXP-11. The main comparison uses 22 cases with the EXP-11 context format. Six are unchanged M4/OCR predictions whose legacy support check passed and whose EXP-09 OCR-strict joint failed. One more is an unchanged joint pass. Seven controls use citations and answers grounded in frozen gold. The remaining eight main inputs probe ownership, field identity, definitions and qualifiers, including one valid ingredient CAS target and one valid component flash-point target. The positive and negative members of each pair can share text.

The last four inputs repeat one flash-point claim and citation on sds_09 page 6 with two requested owners and two context settings. The ordinary context includes the first four OCR lines of each of up to two previous pages. The added-context condition also includes the last seven lines of page 5. Both verifiers receive the same raw lines. Page 5 supplies the reagent heading for the property list continued on page 6.

```mermaid
flowchart LR
    A[Source-reviewed claims and OCR citations] --> B[EXP-11 context]
    A --> C[Page-continuation probe with extra raw lines]
    B --> D[Frozen rules and both models]
    C --> D
    D --> E[Compare verdicts, inspect reasons and record cost]
```

## Config

The EXP-11 rules and their evaluator dependencies were hashed before case selection. The system prompt is byte-identical to EXP-11. The main comparison uses unchanged lexical support and unchanged rules alongside local Qwen3.5-2B-MLX-4bit and Qwen2.5-7B-Instruct-4bit, with the same JSON parser, temperature 0, and 192-token limit. The model payload omits the source ID, reference labels and rationales. Named owners and the same component aliases are available to both arms. [Freeze ledger](../../logs/TASK-052/frozen_exp11.json) · [Exact input](cases.json) · [Reference decisions](reference.json)

## Results

| Method | Supported pairs kept / 10 | Unsupported pairs accepted / 12 | Supported pairs rejected / 10 | Review among supported / unsupported |
|---|---:|---:|---:|---:|
| Legacy support | 10 | 11 | 0 | 0 / 0 |
| Frozen EXP-11 rules | 9 | 8 | 0 | 1 / 2 |
| Qwen3.5 2B | 4 | 1 | 2 | 4 / 10 |
| Qwen2.5 7B | 10 | 11 | 0 | 0 / 0 |

Of the six selected saved errors, the rules accept five and send the cell supplier to review. Qwen2.5 7B accepts all six. Qwen3.5 2B rejects one and sends five to review. Its malformed responses account for 16 of the 26 inputs, including eight with a readable verdict that matches the reference. For example, the CAS response correctly attributes the number to sodium chloride while omitting the required owner field. A readable verdict can also have an incorrect explanation. [Case decisions](case_results.md) · [Raw format audit](../../logs/TASK-052/verification.json)

The rules identify the same-page NO₂-2 heading. They send both cell supplier controls to review because the product title has a prefix that the ownership matcher does not recognize. The lexical fallback accepts `Mixture identification` as a product name, accepts a flash-point claim citing the neighboring flammable-limits row, and accepts a generic definition as a product's form declaration. For KON-92, both rule methods already reject the exact `61 °C` claim by lexical value matching. Both models accept it even though the text says `more than 61°C`. [Cell controls](case_results.md#cell-source) · [Neighboring field](case_results.md#cip-flash-neighbor) · [Verbal lower bound](case_results.md#kon-point)

The 7B and legacy headline counts coincide. They reject different examples. The 7B model rejects the neighboring flammable-limits citation, while legacy support rejects the incorrect exact temperature. [Per-case comparisons](case_results.md)

| sds_09 p6 | Rules, correct owner / swapped owner | 2B, correct owner / swapped owner | 7B, correct owner / swapped owner |
|---|---|---|---|
| Ordinary previous-page header | Review / Review | Review / Reject | Reject / Accept |
| Add last seven lines of p5 | Accept / Reject | Review / Review | Accept / Accept |

The additional lines restore the heading `100 mL NO 2-1`. This resolves both rule decisions. The 7B model preserves the correct citation when the heading is present and continues to accept the swap. Legacy support accepts both owners in both conditions. [Continuation pair](case_results.md#reagent-continuation-same) · [Same pair with the page tail](case_results.md#reagent-tail-same)

| Method | Local generations | Input tokens | Output tokens | Wall time |
|---|---:|---:|---:|---:|
| Legacy support | 0 | 0 | 0 | 0.002 s |
| Frozen EXP-11 rules | 0 | 0 | 0 | 0.010 s |
| Qwen3.5 2B | 26 | 34,293 | 1,812 | 101.9 s |
| Qwen2.5 7B | 26 | 34,116 | 1,655 | 404.4 s |

Rule times sum evaluation on prepared inputs. Shared preparation and rule replay take about 0.122 s. Model time includes local weight loading, hashing and generation. Both runs together take 506.3 s with $0 in API charges. Electricity and reviewer time were unmetered. [Exact metrics](results.json) · [Setup time](../../logs/TASK-052/prepare_timing.json)

## Nuances

The six saved errors were selected from existing failures of joint evaluation. This tests whether semantic verification catches those selected cases. It does not give a rate for all M4 predictions or for its accepted outputs. The SDSs are disjoint from EXP-11 and come from the already examined dev split. Comparisons across the two experiments reflect different examples and case mixes.

The positive CAS diagnostic asks for the CAS of the explicitly named sodium chloride in the composition table. The negative uses the same claim value and citation for the whole refill pack. Both have an empty component-alias map. The frozen rules skip ownership detection in this situation. The owner distinction establishes that the citation is insufficient for the kit-level claim. The revised kit-level identifier policy remains open. The ingredient diagnostic uses the existing CAS field representation.

The original cell supplier error also carries an OCR punctuation difference in the company name. The source control and owner swap on page 3 keep the same quotation and company value. For the product-name cases the query includes the target owner. In REF it resembles the expected name. The experiment verifies the supplied claim and citation under known target scope.

## Verification

Independent checks cover all 26 OCR bindings, the original predictions and joint statuses, the seven gold-backed values, shared model payloads, the paired context change and the 52 raw outputs. The check recomputes every count and token total. Two independent source reviews check ownership and the primary references. The repository regression suite passed all 68 tests. [Independent recount](../../logs/TASK-052/verification.json) · [Critic review](../../steering/reviews/2026-11-11-critic-frozen-verifier-transfer.md)

## Decisions for Farit

- The continuation probe tests one concrete context change. The extra source lines were selected after locating the heading on page 5. It is a controlled input comparison and leaves the production context budget open.
- The CAS and battery controls preserve the distinctions already recorded in the human review. Their outcome concerns evidence scope and leaves the proposed dependent-field annotations for separate review.
- Any next iteration of the rules needs its own version and cases. EXP-12 provides examples of visible headings the frozen rules miss, and cases where detecting a lexical match is insufficient to establish a supported claim.

## Reproduce

Run from the repository root. Inference uses the pinned local snapshots and Metal. Scoring reuses the saved outputs.

```sh
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_verifier_transfer.py prepare
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_verifier_transfer.py run --model qwen35_2b
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_verifier_transfer.py run --model qwen25_7b
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/src/analysis/run_sds_verifier_transfer.py score
PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python farit/logs/TASK-052/verify.py
```
