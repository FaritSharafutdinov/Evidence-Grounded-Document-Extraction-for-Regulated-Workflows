# EXP-21 · local M5

From the repository root with saved EXP-17 generations, use plan to count calls without inference. Generate fills only missing local M5 records. Replay reads this archive and fails if a request is missing. Generation cost is for unique requests only.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
P=~/ds_env/bin/python
$P -B farit/src/analysis/m5_after_prompts.py plan
$P -B farit/src/analysis/m5_after_prompts.py generate
$P -B farit/src/analysis/m5_after_prompts.py replay
$P -B farit/src/analysis/m5_page_check.py
$P -B farit/logs/TASK-087/verify.py
```

The check compares all spans against the actual text on the indicated page. Both raw marker checks and page checks operate locally.
