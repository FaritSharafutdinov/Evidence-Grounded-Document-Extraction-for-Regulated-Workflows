# Claims audit (pre-send gate)

- artifact-backed claims: **41**
- non-PASS: **0**
- split semantics ok: **True**
- derived artifacts fresh: **True**

EXP-16–27 checks cover selected README statements only. The local replays require private dev inputs. See [replay instructions](../logs/TASK-096/README.md) and [M5 probes](../logs/TASK-097/README.md).

## Ledger

| claim | status | expected | found | source | scope |
| --- | --- | ---: | --- | --- | --- |
| S4.M1.native | PASS | 18.6 | state=18.6, report=18.6 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M1.ocr | PASS | 11.4 | state=11.4, report=11.4 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M2.native | PASS | 21.4 | state=21.4, report=21.4 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M2.ocr | PASS | 9.3 | state=9.3, report=9.3 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M3.native | PASS | 18.6 | state=18.6, report=18.6 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M3.ocr | PASS | 12.1 | state=12.1, report=12.1 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M4.native | PASS | 55.0 | state=55.0, report=55.0 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M4.ocr | PASS | 30.7 | state=30.7, report=30.7 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M5.native | PASS | 20.7 | state=20.7, report=20.7 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M5.ocr | PASS | 15.7 | state=15.7, report=15.7 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M6.native | PASS | 17.9 | state=17.9, report=17.9 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S4.M6.ocr | PASS | 8.6 | state=8.6, report=8.6 | s4_battery_goldv13.json | dev, n=140, gold v1.3 |
| S5.evidence | PASS | 14 | state=14, report=14 | s5_cases.json | 24 cases (18 hard + 6 control), gold v1.3 |
| S5.reasoning | PASS | 9 | state=9, report=9 | s5_cases.json | 24 cases (18 hard + 6 control), gold v1.3 |
| S5.values | PASS | 1 | state=1, report=1 | s5_cases.json | 24 cases (18 hard + 6 control), gold v1.3 |
| S5.entity attribution | PASS | 0 | state=0, report=0 | s5_cases.json | 24 cases (18 hard + 6 control), gold v1.3 |
| S5.unresolved | PASS | 12 | state=12, report=12 | s5_cases.json | solved_by requires joint on both layers |
| cost.s4_calls | PASS | 1236 | state=1236, report=1236 | cost_accounting.json | S4 battery, 12 cells |
| corpus.field_instances | PASS | 203 | state=203 | corpus_stats.json | all 29 documents |
| corpus.fragments | PASS | 274 | state=274 | corpus_stats.json | all 29 documents (evidence + premise) |
| corpus.ge2_fragments | PASS | 71 | state=71 | corpus_stats.json (evidence_set_sizes) | all 29 documents, instances needing >=2 fragments |
| corpus.ontology | PASS | 51 | state=51 | corpus_stats.json | all 29 documents, derived fields |
| corpus.composition_implied | PASS | 4 | state=4 | corpus_stats.json | all 29 documents, derived fields |
| corpus.dev_instances | PASS | 140 | report=140 | gold_evidence.jsonl | dev, non-ingredient (evaluator n) |
| corpus.dev_included | PASS | 134 | state=134 | gold_evidence.jsonl (judge inclusion rule) | dev, non-ingredient, evidence_set present, state != NOT_STATED |
| contract.m1_docs | PASS | 17 | state=17 | s4_battery_goldv13.json | M1 pass (both layers), canonical hub bf16 |
| contract.m1_native | PASS | 87 | state=87 | s4_battery_goldv13.json | M1 native violations |
| contract.m1_ocr | PASS | 86 | state=86 | s4_battery_goldv13.json | M1 ocr violations |
| cost.hub_judge_calls | PASS | 2698 | cost=2698, state=2698, report=2698 | cost_accounting.json | hub 2B judge, both layers |
| EXP-16.headlines | PASS | 23.6–73.9% / 33.3–92.9% / Native M1 SV was 14/31  / Among 19 explicitly stated PRESENT conflicts | README=4/4 matched | farit/logs/TASK-082/verify.py | dev, frozen bf16 replay |
| EXP-17.headlines | PASS | Across 120 generation attempts, 94 outputs were valid JSON and 11 passed LlmOutput without repair. / recovered 113 structured outputs in total and failed on 7. / ¦ SV on all 140 ¦ 88 / 107 ¦ 76 / 82 ¦ 68 / 71 ¦ / ¦ Joint on all 140 ¦ 25 / 15 ¦ 25 / 12 ¦ 27 / 13 ¦ | README=4/4 matched | farit/logs/TASK-083/verify.py | dev, MLX 4-bit |
| EXP-18.headlines | PASS | covered 17/20 native and 17/20 OCR sheets. Only 15 sheets were complete on both layers. / On complete triples this is 2/17 and 4/17. | README=2/2 matched | farit/logs/TASK-084/verify.py | dev, MLX 4-bit |
| EXP-19.headlines | PASS | 24/67 native / 16/66 OCR | README=2/2 matched | farit/logs/TASK-085/verify.py | dev, frozen bf16 replay |
| EXP-20.headlines | PASS | on the cited page in 2/3 native and 1/3 OCR pairs. / P2 tracked all 3 mass replacements on each layer | README=2/2 matched | farit/logs/TASK-086/verify.py | dev, MLX 4-bit |
| EXP-21.headlines | PASS | Only 13 of 26 retained marker fields reached M5. It rejected 12 and accepted 1. | README=1/1 matched | farit/logs/TASK-087/verify.py | dev, MLX 4-bit |
| EXP-22.headlines | PASS | For OCR the result was 3/3 in rows and 2/3 in columns. | README=1/1 matched | farit/logs/TASK-088/verify.py | dev, MLX 4-bit |
| EXP-23.headlines | PASS | ¦ Product, same sheet ¦ 20/20 ¦ 20/20 ¦ / ¦ Product, other name ¦ 34/380 ¦ 0/380 ¦ / ¦ Supplier, same sheet ¦ 20/20 ¦ 19/20 ¦ / ¦ Supplier, other name ¦ 33/380 ¦ 0/380 ¦ / Of 214 SV-correct outputs, M5 accepted 213, substring matching retained 199, and their intersection retained 198. | README=5/5 matched | farit/logs/TASK-097/claims.py | dev, MLX 4-bit |
| EXP-24.headlines | PASS | ¦ Span ¦ 49/49 ¦ 3/3 ¦ / ¦ Span + ownership rule ¦ 49/49 ¦ 3/3 ¦ / ¦ Window ¦ 49/49 ¦ 3/3 ¦ / ¦ Window + ownership rule ¦ 46/49 ¦ 3/3 ¦ / Adding page presence retained 18 including 4 correct. | README=5/5 matched | farit/logs/TASK-097/claims.py | dev, MLX 4-bit |
| EXP-25.headlines | PASS | ¦ Original ¦ 51/51 ¦ 17/51 ¦ 68/102 ¦ 17/51 ¦ / ¦ Ownership ¦ 51/51 ¦ 51/51 ¦ 102/102 ¦ 51/51 ¦ | README=2/2 matched | farit/logs/TASK-097/claims.py | dev, MLX 4-bit |
| EXP-26.headlines | PASS | ¦ Span ¦ 49/49 ¦ 49/49 ¦ 3/3 ¦ 3/3 ¦ / ¦ Span + ownership rule ¦ 49/49 ¦ 49/49 ¦ 3/3 ¦ 3/3 ¦ / ¦ Window ¦ 49/49 ¦ 25/49 ¦ 3/3 ¦ 3/3 ¦ / ¦ Window + ownership rule ¦ 46/49 ¦ 14/49 ¦ 3/3 ¦ 1/3 ¦ / ¦ Original ¦ 16/22 ¦ 19/22 ¦ / ¦ Ownership ¦ 22/22 ¦ 11/22 ¦ / On ingredient windows, 12 false Yes decisions changed to No and 1 changed from No to a false Yes. / ¦ Original ¦ 8/11 ¦ 11/11 ¦ 19/22 ¦ 8/11 ¦ / ¦ Ownership ¦ 0/11 ¦ 11/11 ¦ 11/22 ¦ 0/11 ¦ | README=9/9 matched | farit/logs/TASK-097/claims.py | dev, MLX 4-bit |
| EXP-27.headlines | PASS | ¦ P0 ¦ 56 ¦ 51 ¦ 43 ¦ 8 ¦ 6 ¦ / ¦ P1 ¦ 67 ¦ 58 ¦ 49 ¦ 9 ¦ 5 ¦ / ¦ P2 ¦ 79 ¦ 63 ¦ 51 ¦ 12 ¦ 6 ¦ / ¦ Frozen bf16 ¦ 67 ¦ 59 ¦ 50 ¦ 9 ¦ 7 ¦ | README=4/4 matched | farit/logs/TASK-097/claims.py | dev, separate MLX and frozen bf16 |

## Overclaim language (advisory — each line needs evidence or reword)

_none_

## Split semantics

- forbidden phrases present: none
- required phrases present: ['audit split', 'previously examined']

## Derived-artifact freshness

_all derived artifacts match the canonical battery_

## Falsifiers (what would break each claim)

- **S4.M1.native** — rerun evaluate_battery.py changes the joint rate
- **S4.M1.ocr** — rerun evaluate_battery.py changes the joint rate
- **S4.M2.native** — rerun evaluate_battery.py changes the joint rate
- **S4.M2.ocr** — rerun evaluate_battery.py changes the joint rate
- **S4.M3.native** — rerun evaluate_battery.py changes the joint rate
- **S4.M3.ocr** — rerun evaluate_battery.py changes the joint rate
- **S4.M4.native** — rerun evaluate_battery.py changes the joint rate
- **S4.M4.ocr** — rerun evaluate_battery.py changes the joint rate
- **S4.M5.native** — rerun evaluate_battery.py changes the joint rate
- **S4.M5.ocr** — rerun evaluate_battery.py changes the joint rate
- **S4.M6.native** — rerun evaluate_battery.py changes the joint rate
- **S4.M6.ocr** — rerun evaluate_battery.py changes the joint rate
- **S5.evidence** — resampling or reclassification changes the count
- **S5.reasoning** — resampling or reclassification changes the count
- **S5.values** — resampling or reclassification changes the count
- **S5.entity attribution** — resampling or reclassification changes the count
- **S5.unresolved** — a simple method passing on both layers changes the count
- **cost.s4_calls** — a rerun with a different method set changes the call count
- **corpus.field_instances** — a corpus rebuild changes the instance count
- **corpus.fragments** — a gold edit changes the fragment count
- **corpus.ge2_fragments** — a gold edit changes the completeness distribution
- **corpus.ontology** — a gold edit changes the derivation mix
- **corpus.composition_implied** — a gold edit changes the derivation mix
- **corpus.dev_instances** — a gold edit changes the instance count
- **corpus.dev_included** — a gold or inclusion-rule edit changes the count
- **contract.m1_docs** — a prompt/schema change alters it
- **contract.m1_native** — same
- **contract.m1_ocr** — same
- **cost.hub_judge_calls** — a judge rerun changes the call count
- **EXP-16.headlines** — Replay fails or a registered README statement changes.
- **EXP-17.headlines** — Replay fails or a registered README statement changes.
- **EXP-18.headlines** — Replay fails or a registered README statement changes.
- **EXP-19.headlines** — Replay fails or a registered README statement changes.
- **EXP-20.headlines** — Replay fails or a registered README statement changes.
- **EXP-21.headlines** — Replay fails or a registered README statement changes.
- **EXP-22.headlines** — Replay fails or a registered README statement changes.
- **EXP-23.headlines** — Raw verification or registered README comparison fails
- **EXP-24.headlines** — Raw verification or registered README comparison fails
- **EXP-25.headlines** — Raw verification or registered README comparison fails
- **EXP-26.headlines** — Raw verification or registered README comparison fails
- **EXP-27.headlines** — Raw verification or registered README comparison fails
