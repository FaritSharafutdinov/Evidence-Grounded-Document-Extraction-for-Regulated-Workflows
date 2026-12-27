# EXP-17 · optional canonical replication

The local MLX run is a development check. For replication use an allocated IDH A100 MIG session with the existing DEC-007 vLLM 0.19.1 environment, a local bf16 Qwen/Qwen3.5-2B server on 127.0.0.1:8000, non-thinking and a context of 32768. Record the actual 40-character snapshot commit as REVISION, the vLLM launch command, hardware and environment separately. The runner records the supplied revision and cannot infer the loaded precision or prove the server revision. Never mix snapshots or reuse a previous run directory with different settings.

From the repository root with its Python dependencies and these analysis scripts available in the hub environment, use that environment's Python.

```sh
python -B farit/src/analysis/ablation_hub.py --revision "$REVISION" --pilot
python -B farit/src/analysis/score_ablation.py --scope pilot --hub-revision "$REVISION"
python -B farit/src/analysis/ablation_hub.py --revision "$REVISION"
python -B farit/src/analysis/score_ablation.py --scope dev --hub-revision "$REVISION"
```

Pilot and full dev share completed identical requests. Inspect each finish reason and strict schema pass, compare P0 with the stored canonical M1 by field, and investigate discrepancies before interpretation. Save both farit/data/exp17_bf16 and farit/results/exp17_bf16 before ending the booking. These paths are separate from exp17_mlx. The hub driver sends the nested LlmOutput schema for every arm and fails on a rejected request. It has no unconstrained retry. No live hub run is implied by these instructions.
