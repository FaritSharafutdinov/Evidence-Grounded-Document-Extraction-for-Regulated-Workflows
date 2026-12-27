# EXP-07 — TAC scope/qualification development smoke

**Status:** completed, raw-backed; verification and review scope below. **Date:** 2026-11-01.
**Code:** `farit/src/analysis/tac_local_smoke.py`. **Report:** `farit/results/tac_local_smoke_20261101.md`. **Evidence:** `farit/logs/TASK-034/`.

## Why

Following the supervisor's bounded external-dataset scoping request and Farit's authorization to continue autonomously, test whether the proposed TAC supplied-anchor task is operational. No new-method or cross-domain-performance hypothesis is treated as established.

## Method

```mermaid
flowchart LR
 A[TAC training inputs: supplied reaction] --> B[Anchor-only paragraph and markers]
 B --> C[Frozen zero-shot v1]
 C --> D[Cached local MLX4bit: raw output]
 D --> E[Later gold scoring and case readback]
 D --> F[Post-v1 enum clarification v2]
 F --> G[Same training cases: second raw run]
 G --> E
```

## Config

Qwen3.5-2B MLX 4bit snapshot93760be4…, Apple GPU; MLX0.32.3/mlx-lm0.32.0, temp0/seed0/nonthinking/max1200. Ten purpose-selected training anchors in five correlated documents; full-section/native-offset task narrowed to provided paragraph and typed qualifier texts. DEC-007: development only, not canonical hub bf16. No SDS inference or TAC test evaluation.

## Results

v1: 7/10 valid schema, 3/10 exact typed-text matches, 1 length-stop. v2: 7/10 valid schema, 5/10 matches, 3 length-stops. All v1 matches are empty-link controls; v2 adds the serious modifier and the remaining empty control. v2 was developed after viewing v1 on the same training cases: no independent gain claim.

## Nuances

Schema failures, repetition/truncation, native-inventory granularity and content omissions coexist. Quote presence is not correct attachment. Twenty fresh local calls: 10022 input / 5596 generated tokens, all failures counted. Timing is reported as observed local cost, not comparative efficiency. No model/API purchases or downloads. A schema-constrained bf16 handoff is prepared but has no results.

## Verification

Frozen request hashes, source-input hash, model weight hash, raw outputs and finish/usage stored. Gold is first read in the later scoring phase. Independent recount is recorded in TASK-034; focused review: `farit/steering/reviews/2026-11-01-critic-tac-smoke.md`. Legacy suite:68 passed. No fresh-generation determinism claim.

## Decisions for Farit

- Autonomously used cached MLX4bit for a bounded smoke because no canonical endpoint was configured locally; no replacement of canonical SDS results.
- Narrowed the operational task to supplied-anchor paragraph/typed quotes to avoid absolute-character counting as the main failure source. This does not validate full-section extraction.
- Preserved v1 and separately tested one global enum clarification as v2; no further prompt search. Interpret both as development observations.
- Kept alias and disputed-negation cases outside this run. Domain/gold-policy decisions remain open. No complex method, external send, or infrastructure booking was performed.
