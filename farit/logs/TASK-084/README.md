# EXP-18 · local replay

Run at repository root after EXP-17. Raw inputs and completions stay in farit/data/exp18_mlx and exp17_mlx. The output directories contain checksums and derived rows. Running the generator resumes only missing entries after validating existing records. No P0/P2 or release-policy modification.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
P=~/ds_env/bin/python
$P -B farit/src/analysis/controlled_ablation.py
$P -B farit/src/analysis/score_controlled.py
$P -B farit/src/analysis/rotation_view.py
$P -B farit/logs/TASK-084/verify.py
$P -B farit/logs/TASK-084/transitions.py
node farit/logs/TASK-084/check.cjs
```

[Verification output](verification.txt) · [Paired switches](transitions.md) · [Critique and response](../../steering/reviews/2026-12-18-critic-exp18.md).
