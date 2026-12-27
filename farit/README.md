# SDS extraction · research index

**Current milestone · EXP-16–27.** [Download the interactive report](https://raw.githubusercontent.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/farit_dev/farit/results/SDS-follow-up/SDS_Research_Update_EXP16-27.html) and open the saved HTML in a browser. For an online text review, follow the experiment links below.

The extractor responded to both document edits and prompt examples. We retained the original prompt for comparison because the alternative lost correct answers on mixtures. We also tested preserving unsupported candidates for review. A real quote can still identify the wrong entity. These are development-set findings. New generation tests used local 4-bit models. Stored server predictions are separate.

| Question and decision | Reports | Evidence | Snapshot |
|---|---|---|---|
| Which boundaries and verifier assumptions need controls? | [07](experiments/EXP-07-tac-scope-dev-smoke/README.md) · [08](experiments/EXP-08-modality-consistent-bbox/README.md) · [09](experiments/EXP-09-bbox-negative-controls/README.md) · [10](experiments/EXP-10-boundary-and-owner-controls/README.md) · [11](experiments/EXP-11-sds-semantic-verification/README.md) · [12](experiments/EXP-12-frozen-verifier-transfer/README.md) · [13](experiments/EXP-13-verifier-comparison-closeout/README.md) · [14](experiments/EXP-14-qwen35-json-constraint/README.md) · [15](experiments/EXP-15-mixture-evidence-repair/README.md) | [Inspect](experiments) | [8b136fe](https://github.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/commit/8b136fe65cfdd90daf6d0bd258b10bb2d5626f31) |
| Can frequent answers explain success? Compare fixed examples before changing defaults. | [16](experiments/EXP-16-prior-m1/README.md) · [17](experiments/EXP-17-prompt-ablation/README.md) · [18](experiments/EXP-18-controlled-ablation/README.md) | [Inspect](results/exp18_mlx/rotation.md) | [b6a42a0](https://github.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/commit/b6a42a088ebe4db909dcc7782571655e4f8220c4) |
| Can we preserve unsupported candidates and test document sensitivity? | [19](experiments/EXP-19-m5-review/README.md) · [20](experiments/EXP-20-document-edits/README.md) · [21](experiments/EXP-21-m5-after-prompts/README.md) · [22](experiments/EXP-22-text-layout/README.md) | [Inspect](results/exp20_mlx/pairs.md) | [b6a42a0](https://github.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/commit/b6a42a088ebe4db909dcc7782571655e4f8220c4) |
| Does support transfer between names, ingredients and models? Separate real fragments from synthetic role swaps. | [23](experiments/EXP-23-crossed-evidence/README.md) · [24](experiments/EXP-24-cas-owner/README.md) · [25](experiments/EXP-25-owner-swap/README.md) · [26](experiments/EXP-26-owner-transfer/README.md) | [Inspect](results/exp26_mlx/transfer.md) | [4a8a807](https://github.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/commit/4a8a807b7074356d15471cb7fe49057fdcb9324f) |
| Does text order preserve table columns? Keep both orders under review. | [27](experiments/EXP-27-page-orders/README.md) | [Inspect](results/exp27_orders/tables.md) | [4a8a807](https://github.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/commit/4a8a807b7074356d15471cb7fe49057fdcb9324f) |

**Next local tests.** Measure repeatability on identical inputs. Compare CAS verification with and without explicit table headers, tracking false acceptances and false rejections separately. Server replication remains pending.

**Traceability.** These grouped commits are retrospective snapshots. The reports carry experiment dates. See [analysis code](src/analysis), [registered checks](results/claims_audit.md), [verification notes](logs/TASK-097/README.md) and [report builder](logs/delivery27/build.py). Private correspondence, working notes, full local model caches and handoff archives are excluded. Some internal links and regeneration tools require those local inputs. The standalone report includes its own evidence browser and JSON exports.

---

# Farit's Research: Complete Evidence Retrieval under Reading Budgets

## Research Question
How to find the COMPLETE set of evidence for SDS fields under limited reading budgets?

## Structure
- `src/retrieval/` - Retrieval models (BM25, dense, etc.)
- `src/evaluation/` - Evidence-specific metrics
- `src/budget/` - Budget management
- `experiments/` - Experiment configurations
- `notebooks/` - Analysis notebooks
- `results/` - Output tables and figures

## Dependencies
See `requirements.txt` for additional requirements.

## Workflow
1. Use `notebooks/` for data exploration and analysis
2. Use `src/` for reusable modules
3. Use `experiments/` for specific experiment runs
4. Save results to `results/`
