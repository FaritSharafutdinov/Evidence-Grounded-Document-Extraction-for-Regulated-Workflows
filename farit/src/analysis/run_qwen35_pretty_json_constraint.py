"""Sensitivity replay with the original run's observed JSON indentation."""

import argparse
import json
from pathlib import Path

import run_qwen35_json_constraint as engine

LOG = engine.LOG / "indented"
RESULTS = engine.EXP / "indented"
ORIGINAL_DECODER = engine.SchemaDecoder
INDENTED = {0: '{\n  "verdict": "', 2: '",\n  "evidence_owner": "',
            4: '",\n  "reason": "', 6: '"\n}'}


class IndentedDecoder(ORIGINAL_DECODER):
    def __init__(self, mx, tokenizer, snapshot, max_tokens):
        super().__init__(mx, tokenizer, snapshot, max_tokens)
        engine.LITERAL = INDENTED
        for verdict in engine.LABELS:
            sample = json.dumps({"verdict": verdict, "evidence_owner": "NO₂-1", "reason": "Example."},
                                ensure_ascii=False, indent=2)
            assert engine.transition(engine.START, sample) == engine.DONE
            state = (1, "")
            for idx in tokenizer.encode(verdict, add_special_tokens=False):
                state = self.edges(state)[idx]
            assert state == (1, verdict)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("prepare", "run", "score"))
    args = cli.parse_args()
    compact, _ = engine.read_protocol()
    paths = dict(compact["artifacts"])
    paths[str(Path(__file__).resolve().relative_to(engine.ROOT))] = engine.base.sha(Path(__file__))
    paths[str((engine.EXP / "results.json").relative_to(engine.ROOT))] = engine.base.sha(engine.EXP / "results.json")
    engine.LOG = LOG
    engine.EXP = RESULTS
    engine.SchemaDecoder = IndentedDecoder
    if args.stage == "prepare":
        engine.base.save(LOG / "protocol.json", {
            **compact,
            "intervention": "same constrained fields, conventional two-space indentation as observed in original completions",
            "analysis_status": "secondary diagnostic after compact decoding accepted every input",
            "artifacts": paths,
        }, freeze=True)
    elif args.stage == "run":
        engine.run()
    else:
        engine.score()


if __name__ == "__main__":
    main()
