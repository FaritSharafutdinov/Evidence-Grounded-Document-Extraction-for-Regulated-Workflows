# EXP-14 — JSON-constrained Qwen3.5 verifier

12 November 2026 · Verified development comparison · [Original EXP-12](../EXP-12-frozen-verifier-transfer/README.md) · [Parser-only replay](../EXP-13-verifier-comparison-closeout/README.md)

## Why

Does Qwen3.5 preserve more supported pairs when it can always emit the required response structure? The original strict parser routed several malformed answers to review, so the unconstrained run combines verification errors and output format errors.

## Method and configuration

```mermaid
flowchart LR
  A[Frozen EXP-12 requests] --> B[Original greedy decoding]
  A --> C[Greedy decoding inside the JSON schema]
  B --> D[Same strict parser]
  C --> D
  D --> E[Compare verdicts and costs]
```

Replay every EXP-12 request with the same local Qwen3.5-2B-MLX-4bit snapshot, unchanged system prompt and user payload, non-thinking template, temperature 0 and 192-token limit. Check each rendered prompt against the original hash. The main set has 22 cases. Four page-continuation requests are shown separately.

The decoder masks tokens to a JSON template with `verdict` first, then `evidence_owner` and `reason`. All three verdicts are allowed. The model fills both text fields with nonempty printable text. The template uses fixed punctuation and excludes quotes and backslashes inside free strings. It is applied to every request without the answer key or evidence labels. The original strict parser scores the new raw responses. This intervention can change the token path and the verdict even when the prompt is byte-identical.

The compact template was fixed before the new generations. After it accepted every pair, a secondary run used the same keys and decoder with two-space indentation. The start of all original outputs used this indentation. Both runs are reported. The secondary run tests sensitivity to serialization on the same cases.

## Results

| Qwen3.5 2B decoder | Valid JSON across all inputs | Supported kept | Supported rejected | Unsupported accepted | Review among supported / unsupported |
|---|---:|---:|---:|---:|---:|
| Original greedy | 10/26 | 4/10 | 2/10 | 1/12 | 4 / 10 |
| Compact constrained | 26/26 | 10/10 | 0/10 | 12/12 | 0 / 0 |
| Indented constrained, secondary | 26/26 | 5/10 | 5/10 | 1/12 | 0 / 1 |

The compact decoder accepts every pair. Both decoders allow all three verdicts, as checked with full token paths. In the indented run, all 19 recognizable verdicts in the original raw JSON stay the same. The seven malformed `UNSUPUPPORTED` labels become `UNSUPPORTED`. The response contract passes for every case. This restores explicit decisions for the five clear saved errors, all of which the indented model rejects. Several explanations still confuse the field or the role of the text. [Compact decisions](results.json) · [Indented decisions](indented/results.json)

The indented model rejects both supported page-continuation pairs and both swaps. It does so both with the ordinary context and with the extra heading. These rejection decisions do not demonstrate successful attribution. The unchanged exact-temperature error for KON-92 and the rejection of a valid company citation in CELL-source are examples of errors with valid JSON.

| Decoder | Calls | Input tokens | Output tokens | Wall time |
|---|---:|---:|---:|---:|
| Original greedy | 26 | 34,293 | 1,812 | 101.9 s |
| Compact constrained | 26 | 34,293 | 1,668 | 100.5 s |
| Indented constrained | 26 | 34,293 | 1,951 | 100.3 s |

The two new runs used 52 local generations and took 200.9 s combined. Wall time includes loading, hashing and local generation. API charges were $0.

## Verification

Both arms match all 26 rendered prompt hashes and token counts from EXP-12. All 52 constrained completions stop within the original cap and pass the same strict parser. Both cost ledgers and all verdict tables were recomputed from raw files. The repository regression suite passed all 68 tests. [Compact recount](../../logs/TASK-056/verification.json) · [Indented recount](../../logs/TASK-056/indented/verification.json) · [Reachable verdicts](../../logs/TASK-056/allowed-labels.json)

## Decisions for Farit

- Constrained JSON is a separately reported method configuration. The original EXP-12 results remain available.
- EXP-13 read a valid verdict from old outputs. EXP-14 changes generation. The two checks answer different questions.
- This is a paired replay of selected dev inputs. A successful JSON parse establishes format compliance. Ownership and explanation quality require source checks.
- The indented result exposes false rejection after recovering the missing decisions. The compact result shows that a serialization choice can alter judgments even with the same inputs and schema. The secondary arm was chosen after observing the compact result, so any subsequent comparison on new cases should fix the serialization in advance.

## Reproduce

Run from the repository root with `PYTHONDONTWRITEBYTECODE=1 ~/ds_env/bin/python`. Use `score` with `farit/src/analysis/run_qwen35_json_constraint.py` for compact JSON and `farit/src/analysis/run_qwen35_pretty_json_constraint.py` for indented JSON to replay the saved outputs. For a fresh run ledger, `prepare` pins the inputs and `run` uses the cached snapshot and local Metal. Verification is `farit/logs/TASK-056/verify.py`, with `--indented` for the secondary run.
