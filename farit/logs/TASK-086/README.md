# EXP-20 · local synthetic diagnostics

Run from the root after EXP-17/18. All input variants live under farit/data/exp20_mlx. The documents and gold are never rewritten. The paired comparison uses the submitted text sections, not PDF coordinates.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
P=~/ds_env/bin/python
$P -B farit/src/analysis/document_edits.py
$P -B farit/src/analysis/score_edits.py
$P -B farit/src/analysis/crossed_cas.py --generate
$P -B farit/src/analysis/deletion_rotation.py --generate
$P -B farit/logs/TASK-086/verify.py --cross --deletion
```

[Checks](check.txt). The matched-position condition tests the same row moved to a different index and page. Numeric equality and textual equality are reported separately for the trailing zero on sds_04. The ten crossed CAS generations and sixteen additional mass generations are exploratory. The earlier reference generations are reused and excluded from new compute.

Run `~/ds_env/bin/python -B farit/logs/TASK-086/collateral.py` for the non-target changes and schema audit.
