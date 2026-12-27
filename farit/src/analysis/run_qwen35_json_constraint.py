"""Replay frozen EXP-12 prompts with a constrained structured decoder."""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import run_sds_semantic_verifier as base

ROOT = base.ROOT
EXP = ROOT / "farit/experiments/EXP-14-qwen35-json-constraint"
LOG = ROOT / "farit/logs/TASK-056"
OLD = ROOT / "farit/logs/TASK-052"
SOURCE = ROOT / "farit/experiments/EXP-12-frozen-verifier-transfer"
MODEL = "qwen35_2b"
LABELS = ("SUPPORTED", "UNSUPPORTED", "REVIEW")
START = (0, 0)
DONE = (7, 0)
LITERAL = {0: '{"verdict":"', 2: '","evidence_owner":"', 4: '","reason":"', 6: '"}'}
PREFIXES = {label[:i] for label in LABELS for i in range(len(label) + 1)}


def transition(state, piece):
    """The compact JSON schema with nonempty Unicode text fields."""
    stage, pos = state
    for char in piece:
        if stage in LITERAL:
            required = LITERAL[stage]
            if char != required[pos]:
                return None
            pos += 1
            if pos == len(required):
                stage += 1
                pos = "" if stage == 1 else 0
        elif stage == 1:
            if char == '"' and pos in LABELS:
                stage, pos = 2, 1
            else:
                pos += char
                if pos not in PREFIXES:
                    return None
        elif stage in (3, 5):
            if char == '"' and pos:
                stage, pos = stage + 1, 1
            elif char == '"' or char == "\\" or ord(char) < 32:
                return None
            else:
                pos = int(bool(pos) or not char.isspace())
        else:
            return None
    return stage, pos


def completion(state):
    """A valid suffix used only to bound the number of tokens needed to close."""
    stage, pos = state
    if stage == 7:
        return ""
    if stage in LITERAL:
        suffix = "" if stage == 6 else completion((stage + 1, "" if stage == 0 else 0))
        return LITERAL[stage][pos:] + suffix
    if stage == 1:
        label = min((label for label in LABELS if label.startswith(pos)), key=len)
        return label[len(pos):] + completion((2, 0))
    return ("" if pos else "?") + completion((stage + 1, 0))


def byte_level_pieces(snapshot):
    config = base.read(snapshot / "tokenizer.json")
    assert config["decoder"]["type"] == "ByteLevel" and config["model"]["type"] == "BPE"
    visible = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256))
    extras = [byte for byte in range(256) if byte not in visible]
    table = dict(zip(map(chr, visible), visible))
    table.update({chr(256 + i): byte for i, byte in enumerate(extras)})
    pieces = {}
    for encoded, idx in config["model"]["vocab"].items():
        try:
            piece = bytes(table[char] for char in encoded).decode("utf-8")
        except UnicodeDecodeError:
            continue
        if piece:
            pieces[idx] = piece
    return pieces


class SchemaDecoder:
    def __init__(self, mx, tokenizer, snapshot, max_tokens):
        import numpy as np

        self.mx = mx
        self.np = np
        self.max_tokens = max_tokens
        self.tokenizer = tokenizer
        self.eos = set(tokenizer.eos_token_ids)
        self.pieces = byte_level_pieces(snapshot)
        self.starts = defaultdict(list)
        for idx, piece in self.pieces.items():
            self.starts[piece[0]].append((idx, piece))
        self.edges = lru_cache(maxsize=None)(self._edges)
        self.close_tokens = lru_cache(maxsize=None)(self._close_tokens)
        self.masks = {}
        assert transition(START, completion(START)) == DONE
        for label in LABELS:
            valid = json.dumps({"verdict": label, "evidence_owner": "NO₂-1", "reason": "Example."},
                               ensure_ascii=False, separators=(",", ":"))
            assert transition(START, valid) == DONE
        assert transition(START, '{"verdict":"UNSUPUPPORTED"') is None

    def _edges(self, state):
        stage, pos = state
        if stage == 7:
            return {idx: DONE for idx in self.eos}
        if stage in LITERAL:
            candidates = self.starts[LITERAL[stage][pos]]
        elif stage == 1:
            firsts = {label[len(pos)] for label in LABELS if label.startswith(pos) and label != pos}
            if pos in LABELS:
                firsts.add('"')
            candidates = [item for first in firsts for item in self.starts[first]]
        else:
            candidates = self.pieces.items()
        return {idx: end for idx, piece in candidates if (end := transition(state, piece)) is not None}

    def _close_tokens(self, state):
        suffix = completion(state)
        if not suffix:
            return 0
        tokens = self.tokenizer.encode(suffix, add_special_tokens=False)
        assert "".join(self.pieces[token] for token in tokens) == suffix
        assert transition(state, suffix) == DONE
        return len(tokens)

    def mask(self, state, remaining, width):
        # Above the largest possible closing suffix the budget cannot affect the mask.
        budget = min(remaining, self.close_tokens(START) + 6)
        key = state, budget, width
        if key not in self.masks:
            ids = [idx for idx, dest in self.edges(state).items()
                   if idx < width and (state == DONE or self.close_tokens(dest) < budget)]
            if not ids:
                raise RuntimeError(f"No valid JSON continuation for {state} with {remaining} tokens.")
            allowed = self.np.zeros(width, dtype=self.np.bool_)
            allowed[ids] = True
            self.masks[key] = self.mx.array(allowed)
        return self.masks[key]

    def processor(self, prompt_tokens):
        state = START
        step = 0

        def restrict(tokens, logits):
            nonlocal state, step
            assert tokens.size == prompt_tokens + step
            if step:
                idx = tokens[-1].item()
                state = self.edges(state)[idx]
            remaining = self.max_tokens - step
            # The runtime may sample one token ahead after finishing the JSON.
            mask = self.mask(state, remaining, logits.shape[-1])
            step += 1
            return self.mx.where(mask, logits, -self.mx.inf)

        return restrict


def prepare():
    original = base.read(OLD / "protocol.json")
    for name, digest in original["artifacts"].items():
        assert base.sha(ROOT / name) == digest, name
    original_runtime = base.read(OLD / MODEL / "runtime.json")
    paths = [Path(__file__), OLD / "protocol.json", OLD / "requests.json", OLD / MODEL / "runtime.json",
             SOURCE / "reference.json", SOURCE / "results.json"]
    protocol = {"split": "dev", "model": original_runtime["model"], "snapshot": original_runtime["snapshot"],
                "temperature": original["temperature"], "max_tokens": original["max_tokens"],
                "intervention": "compact JSON decoding mask, verdict first, two nonempty text fields",
                "primary": "EXP-12 standard context, 22 fixed cases",
                "artifacts": {str(p.resolve().relative_to(ROOT)): base.sha(p) for p in paths}}
    base.save(LOG / "protocol.json", protocol, freeze=True)
    assert original["max_tokens"] == base.MAX_TOKENS and original["temperature"] == 0


def read_protocol():
    path = LOG / "protocol.json"
    protocol = base.read(path)
    for name, digest in protocol["artifacts"].items():
        assert base.sha(ROOT / name) == digest, name
    return protocol, base.sha(path)


def run():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import mlx.core as mx
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler

    protocol, digest = read_protocol()
    original = base.read(OLD / MODEL / "runtime.json")
    snapshot = Path.home() / f".cache/huggingface/hub/models--{protocol['model'].replace('/', '--')}/snapshots/{protocol['snapshot']}"
    started = perf_counter()
    for group in ("weights_sha256", "configs_sha256"):
        assert all(base.sha(snapshot / name) == sha for name, sha in original[group].items())
    model, tokenizer = load(str(snapshot), tokenizer_config={"trust_remote_code": False})
    decoder = SchemaDecoder(mx, tokenizer, snapshot, protocol["max_tokens"])
    setup = perf_counter() - started
    requests = base.read(OLD / "requests.json")
    mx.random.seed(0)
    for cid, messages in requests.items():
        path = LOG / "responses" / f"{cid}.json"
        if path.exists():
            assert base.read(path)["protocol_sha256"] == digest
            continue
        rendered = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        previous = base.read(OLD / MODEL / "responses" / f"{cid}.json")
        import hashlib
        prompt_hash = hashlib.sha256(rendered.encode()).hexdigest()
        assert prompt_hash == previous["rendered_prompt_sha256"]
        size = len(tokenizer.encode(rendered, add_special_tokens=tokenizer.bos_token is None or not rendered.startswith(tokenizer.bos_token)))
        assert size == previous["prompt_tokens"]
        tick = perf_counter()
        pieces = []
        for chunk in stream_generate(model, tokenizer, prompt=rendered, max_tokens=protocol["max_tokens"],
                                     sampler=make_sampler(temp=0), logits_processors=[decoder.processor(size)]):
            pieces.append(chunk.text)
        raw = "".join(pieces)
        parsed = base.parse_response(raw)
        base.save(path, {"case_id": cid, "raw_text": raw, "parsed": parsed, "protocol_sha256": digest,
                         "prompt_sha256": prompt_hash, "prompt_tokens": chunk.prompt_tokens,
                         "generation_tokens": chunk.generation_tokens, "finish_reason": chunk.finish_reason,
                         "wall_s": perf_counter() - tick}, freeze=True)
        print(cid, parsed["verdict"], chunk.finish_reason, flush=True)
        mx.clear_cache()
    base.save(LOG / "complete.json", {"case_ids": list(requests), "protocol_sha256": digest,
                                      "setup_wall_s": setup, "run_wall_s": perf_counter() - started}, freeze=True)


def score():
    protocol, digest = read_protocol()
    refs = base.read(SOURCE / "reference.json")
    old = base.read(SOURCE / "results.json")
    complete = base.read(LOG / "complete.json")
    assert complete["case_ids"] == [r["case_id"] for r in refs] and complete["protocol_sha256"] == digest
    rows = [base.read(LOG / "responses" / f"{ref['case_id']}.json") for ref in refs]
    for row in rows:
        assert row["protocol_sha256"] == digest and row["parsed"] == base.parse_response(row["raw_text"])
        assert row["generation_tokens"] <= protocol["max_tokens"]
    before = old["predictions"][MODEL]
    after = {row["case_id"]: row["parsed"] for row in rows}
    groups = {"standard": [r for r in refs if r["context_mode"] == "standard"],
              "saved_clear_errors": [r for r in refs if r["origin"] == "saved_support_pass" and r["case_id"] != "REF-saved"],
              "continuation": [r for r in refs if r["context_mode"] != "standard"]}
    matrices = {}
    for name, subset in groups.items():
        matrices[name] = {}
        for label, method in (("unconstrained", before), ("constrained", after)):
            pairs = Counter((r["verdict"], method[r["case_id"]]["verdict"]) for r in subset)
            matrices[name][label] = {
                e: {v: pairs[e, v] for v in LABELS} for e in LABELS[:2]
            }
    assert matrices["standard"]["unconstrained"] == old["counts"][MODEL]["standard"]
    transitions = [{"case_id": r["case_id"], "context_mode": r["context_mode"], "reference": r["verdict"],
                    "before": before[r["case_id"]], "after": after[r["case_id"]]} for r in refs]
    cost = {"calls": len(rows), "prompt_tokens": sum(r["prompt_tokens"] for r in rows),
            "generation_tokens": sum(r["generation_tokens"] for r in rows),
            "run_wall_s": complete["run_wall_s"], "setup_wall_s": complete["setup_wall_s"],
            "invalid_output": sum(r["parsed"]["parse"] == "invalid" for r in rows), "api_charges_usd": 0}
    base.save(EXP / "results.json", {"matrices": matrices, "rows": transitions, "cost": cost,
                                    "original_cost": old["cost"][MODEL], "protocol_sha256": digest})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("prepare", "run", "score"))
    args = cli.parse_args()
    {"prepare": prepare, "run": run, "score": score}[args.stage]()
