# TASK-083 · MLX 4-bit (dev)

From the repository root, run the pilot first. The full command reuses identical completed requests by checking the configuration, rendered token template hash, messages and response checksum. Preserve farit/data/exp17_mlx locally. No cache entries from the historical S4 run are reused. The snapshot is pinned in the runner. Do not mix the separate IDH and MLX results.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
P=~/ds_env/bin/python
$P -B farit/src/analysis/prompt_ablation.py --pilot
$P -B farit/src/analysis/prompt_ablation.py
for scope in pilot dev; do
  $P -B farit/src/analysis/score_ablation.py --scope "$scope"
  $P -B farit/src/analysis/report_ablation.py "$scope"
  $P -B farit/src/analysis/ablation_audit.py "$scope"
  $P -B farit/src/analysis/ablation_mixtures.py "$scope"
  $P -B farit/logs/TASK-083/verify.py "$scope"
done
$P -B farit/logs/TASK-083/check_effects.py
shasum -a 256 -c farit/logs/TASK-083/replay.sha256
$P -B -m pytest -p no:cacheprovider tests/ farit/tests/test_prompt_ablation.py farit/tests/test_prompt_schema_alignment.py -q
node farit/logs/TASK-083/check.cjs
```

The checksum comparison covers re-scoring and regenerated primary tables on the same saved responses. Fresh Metal generations have not been tested for determinism. Output length is a re-encoding of decoded text and can differ slightly from the decoding step count. The seven unparsed outputs end near the limit. The strict check uses JSON parsing followed by LlmOutput validation before standard repair. It does not enforce the semantics of each value.

The matched-document, ingredient overlap and paired form-switch analyses were added during review. A P2 example marker was absent from every input sheet text. The three markers were inserted in the format example only. The matched subset does not estimate an unconditional effect. The experiment is exploratory and has no independent test set.
