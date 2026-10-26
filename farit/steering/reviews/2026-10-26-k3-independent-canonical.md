# Independent K3 review — canonical battery + M6 + report state (2026-10-26)

Source: K3 (kimi-code session), independent of the opencode critic rounds 1–3 and of the Argon teardown. Target: commits a9ea255..4f49f34 (canonical S4+M6, S5/S6 recompute, state-anomaly, claims-gate, report-2026-10-23.md current working copy).

## Independent verification (recomputed from raw artifacts, not reports)

- **S4 battery: all 12 method×layer cells MATCH** the committed `s4_battery_goldv13.json` — recomputed from `farit/data/predictions/s4_*.json` with `sdsbench.evaluator` via `score_prediction_set`: joint, evidence-bearing joint, derived-slice joint, state and support axes, 0 mismatches (`/tmp` script, no repo writes).
- **S6 totals MATCH exactly**: 1236 calls / 3,951,500 prompt / 94,166 completion tokens / 386 cached — recomputed by summing `*.meta.json` `cost` objects.
- **S5: 24 cases, 12 unresolved** — ids [8,9,10,12,13,14,15,18,19,20,22,23] as in the report; taxonomy counts evidence 14 / reasoning 9 / values 1 (entity 0, annotations 0) match the JSON.
- Judge numbers, M6 routing coverage, and the state-anomaly transitions were read from artifacts but not independently recomputed.

## Findings

| # | Severity | Finding | Evidence | Suggested fix |
|---|---|---|---|---|
| K1 | **major (strategic)** | The **strong-LLM ceiling probe is still missing**. All six baselines are Qwen3.5-2B; §4's "neither simple family closes the gap → premise-aware grounding" does not test whether a frontier model with the same simple prompts closes it. This is the most likely reviewer objection and the decisive experiment for the M2 fork. | `report-2026-10-23.md` §2/§4; battery = one model per DEC-003/007 | Bounded probe: strongest available model, M1+M2 prompts, derived/hard subset only (49 derived + 24 S5 cases), same 7-axis scoring. Do this **before** any method design. |
| K2 | **major (strategic)** | The S5 residue is now **~2–3 unambiguous system-side cases**; the sample can no longer carry the thesis motivation alone. The stronger evidence is aggregate: derived slice n=49 (LLM 0–12.2% vs M4 44.9% native), multi_evidence (LLM 14–16% vs 67.3%). | `s5_cases.md` unresolved + report §3 decomposition; battery slices table | Frame §4 around aggregate slices + premise-role failure rates; keep the 24 cases as illustration, not as the gap estimate. |
| K3 | **major (process)** | After the split-semantics correction (locked 9 = previously-examined audit split, PROJECT_GUIDE §2.4) the project has **no untouched evaluation documents at all**. Annotation extension is no longer "thin for calibration" — it is a hard prerequisite for any final unbiased claim. | Argon teardown #3 + response; report §5–6 | Promote "fresh documents/annotations" from pending decision to **blocking decision** this week; without it the final audit is moot. |
| K4 | minor | M5 verifier is **degenerate as a verifier**: flips 60/124 M1-correct states, all to NOT_STATED (over-abstention). "Second passes don't help" is a statement about *this naive verifier*, not verification in general. Conversely it is a good motivating result for **calibrated** abstention. | `state_anomaly.md` native M1→M5: changed 60, →NOT_STATED 60 | One clause in report §3/§4; reuse as motivation for the abstention component. Stored M5 yes/no counts remain stale pending hub re-run (already disclosed in S6 notes). |
| K5 | minor | **M6 is the strongest new evidence for the vector and is under-used in the report**: routing keeps the gold page in 90–96% of instances (range across layers and any/all-page coverage), i.e. the model usually *has* the right text in context yet still fails to ground/derive (joint 17.9%, derived 6.1%). This supports "combines evidence incorrectly" and closes the "just retrieve better" answer better than the judge numbers. | `m6_routing_coverage.md`; battery M6 rows | Add one sentence to §4: for this router and model, the gap is mostly not explained by missing context (routing coverage 90–96%); interpretation/grounding remains the stronger hypothesis. |
| K6 | minor | 7B judge re-score (v2 + gold v1.3) is still owed and disclosed; until then avoid using "0.864 saturation" as a load-bearing motivation number. | Argon teardown response "still owed" | Keep disclosed; schedule the re-score or drop the number from motivation. |
| K7 | hygiene | Uncommitted working-tree changes: `farit/SPRINT.md` (judge speed withdrawal) and `farit/hub/README.md` (5→6 methods). The README battery-job line still says `M1..M5`. | `git diff` 2026-10-26 | Commit the two files; fix the remaining `M1..M5` → `M1..M6` in the battery-job description. |

## What held up

- Numbers discipline: three critic rounds + Argon teardown produced real corrections (entity bucket emptied, judge comparability scoped, residue decomposed, speed figures withdrawn); the claims-gate is wired to the actual supervisor-facing docs and passes.
- The canonical battery is internally consistent and independently reproducible (this review, 12/12 cells).
- M6 completes the supervisor's six-baseline list; its null grounding gain at 50% prompt cost is a genuinely informative negative result.

## Verdict

On track; the report is close to send-ready after K4/K5/K7 (small edits). Two strategic blockers before any method design: **K1 ceiling probe** and **K3 fresh-annotation decision**. K2 reframing recommended before sending.
