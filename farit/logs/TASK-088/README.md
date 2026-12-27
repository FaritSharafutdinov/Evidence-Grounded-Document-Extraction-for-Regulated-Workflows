# EXP-22 · reproduce the text order control

From the repository root, after EXP-20. Use the same offline local model and raw inputs.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
~/ds_env/bin/python -B farit/src/analysis/layout_probe.py --generate
~/ds_env/bin/python -B farit/logs/TASK-088/verify.py
```

Omit --generate to score archived outputs. Compare sequences, page and whitespace-delimited tokens. The physical page images were never changed.

[Optional IDH replication](idh/README.md) covers the exact M1 messages from EXP-17/18/20/22. Bundle with `~/ds_env/bin/python -B farit/src/analysis/bundle_controls.py`. The archive contains full dev text and is gitignored. The SHA-256 list in replay.sha256 covers the local re-scoring and regenerated output tables for EXP-18 through EXP-22, not fresh model inference.
