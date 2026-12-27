# IDH · M1 paired controls

Private local bundle. Includes full dev SDS text and synthetic variations. Do not publish, send to a supervisor or submit to an external model API. No answers, gold or credentials are required. The bundle reproduces input messages and the requested schema. It does not contain model weights or start a server.

Extract at the root of the approved IDH research checkout. Validate offline with the environment Python. For inference start the DEC-007 bf16 server locally on the hub and supply its actual snapshot commit. Keep launch logs and GPU details. The script checks reported model ID, requires vLLM 0.19.1 and refuses unconstrained fallbacks. It cannot infer weight precision or revision from the model ID alone.

```sh
python -B farit/data/idh_controls/replay_controls.py --stage all
python -B farit/data/idh_controls/replay_controls.py --run --stage pilot --revision "$REVISION"
python -B farit/data/idh_controls/replay_controls.py --run --stage all --revision "$REVISION"
```

Pilot runs the original EXP-17 subset, 30 requests. Inspect the returned finish reasons, strict validation, literals and P0 agreement with frozen S4 before continuing. All includes the pilot once and four deliberate P2 repeats. Output is stored in farit/data/idh_controls/results under the revision. Return these outputs for separate scoring. Never pool bf16 with MLX. M5 needs to be run on the new predictions, not on the old MLX answers. EXP-19 remains an offline replay of existing canonical verdicts. Only offline validation has been run locally.
