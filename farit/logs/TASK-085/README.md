# EXP-19 · policy replay

From repository root, no inference.

```sh
~/ds_env/bin/python -B farit/src/analysis/replay_m5.py
~/ds_env/bin/python -B farit/logs/TASK-085/verify.py
~/ds_env/bin/python -B -m pytest -p no:cacheprovider farit/tests/test_m5_review.py -q
```

The candidate in decisions.json is never substituted for an automatic decision. A positive verdict is only a simulated routing criterion. No document is cleared for real-world release. [Checks](check.txt) · [Critique and response](../../steering/reviews/2026-12-18-critic-exp19.md).
