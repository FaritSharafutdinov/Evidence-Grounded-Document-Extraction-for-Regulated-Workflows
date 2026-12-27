"""Offline dev replays. Bind selected numerical statements to verifier output."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
TASKS = {n: f"farit/logs/TASK-{n+66:03}/verify.py" for n in range(16, 23)}


def replay(script, *args):
    env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    env.pop("PYTHONOPTIMIZE", None)  # verifier assertions must run
    proc = subprocess.run([sys.executable, "-B", script, *args], cwd=ROOT,
                          text=True, capture_output=True, env=env, timeout=300)
    if proc.returncode:
        raise ValueError(f"{script} failed: {proc.stderr.strip().splitlines()[-1:]}")
    return proc.stdout


def headlines(n, log):
    def match(pattern):
        return re.search(pattern, log, re.M).groups()

    if n == 16:
        for i, stage in enumerate((2, 3)):
            low, high = match(rf"^{stage} \[\[([\d.]+), ([\d.]+)\]")
            yield f"{low}–{high}%"
        native = ast.literal_eval(match(r"^native (\{.*\})$")[0])
        yield f"Native M1 SV was {native['correct']}/{native['conflict']} "
        size, = match(r"on (\d+) explicit PRESENT conflicts")
        yield f"Among {size} explicitly stated PRESENT conflicts"
    elif n == 17:
        total, valid, strict, parsed = map(int, match(r"^formats (\d+) (\d+) (\d+) (\d+)$"))
        yield f"Across {total} generation attempts, {valid} outputs were valid JSON and {strict} passed LlmOutput without repair."
        yield f"recovered {parsed} structured outputs in total and failed on {total-parsed}."
        for metric, col in (("SV", 1), ("Joint", 2)):
            cells = []
            for arm in ("P0", "P1", "P2"):
                cells.append(" / ".join(match(rf"^{layer} {arm} all (\d+) (\d+) (\d+) ")[col]
                                        for layer in ("native", "ocr")))
            yield f"| {metric} on all 140 | " + " | ".join(cells) + " |"
    elif n == 18:
        a, b = [ast.literal_eval(match(rf"^{layer} CAS (\{{.*\}})$")[0]) for layer in ("native","ocr")]
        overlap, = match(r"^complete overlap (\d+)$")
        yield f"covered {a['object']}/{a['N']} native and {b['object']}/{b['N']} OCR sheets. Only {overlap} sheets were complete on both layers."
        yield f"On complete triples this is {a['own']}/{a['object']} and {b['own']}/{b['object']}."
    elif n == 19:
        for layer in ("native", "ocr"):
            d = ast.literal_eval(match(rf"^{layer} (\{{.*\}})$")[0])
            yield f"{d['yes','joint']}/{d['yes']} {layer if layer=='native' else 'OCR'}"
    elif n == 20:
        a, b = [match(rf"^P2 {layer} value (\d+) both hit (\d+) both anchored (\d+)$")
                for layer in ("native","ocr")]
        yield f"on the cited page in {a[2]}/{a[0]} native and {b[2]}/{b[0]} OCR pairs."
        yield f"P2 tracked all {int(a[1])} mass replacements on each layer" if a[1]==b[1] else "unequal mass counts"
    elif n == 21:
        total, no, yes, skipped = map(int, match(r"^marker totals (\d+) (\d+) (\d+) (\d+)$"))
        yield f"Only {total-skipped} of {total} retained marker fields reached M5. It rejected {no} and accepted {yes}."
    elif n == 22:
        rows, cols = [match(rf"^P2 ocr {layout} .*\nnumeric both (\d+)$")[0] for layout in ("rows","columns")]
        yield f"For OCR the result was {rows}/3 in rows and {cols}/3 in columns."


def probe_claims():
    script = "farit/logs/TASK-097/claims.py"
    try:
        values = json.loads(replay(script))
        if set(values) != {"23", "24", "25", "26", "27"}:
            raise ValueError("Incomplete probe ledger")
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        values = {}
        failure = str(exc)
    for n in range(23, 28):
        row = dict(id=f"EXP-{n}.headlines", source=script, scope="dev, separate MLX and frozen bf16" if n==27 else "dev, MLX 4-bit",
                   falsifier="Raw verification or registered README comparison fails",
                   status="ERROR", expect_str="successful replay", found={})
        try:
            if not values:
                raise ValueError(failure)
            report, = (ROOT / "farit/experiments").glob(f"EXP-{n}-*/README.md")
            body = report.read_text()
            fragments = values[str(n)]
            matched = sum(fragment in body for fragment in fragments)
            row.update(status="PASS" if matched == len(fragments) and fragments else "MISMATCH",
                       expect_str=" / ".join(fragments).replace("|", "¦"),
                       found={"README": f"{matched}/{len(fragments)} matched"})
        except (ValueError, OSError) as exc:
            row["found"] = {"error": str(exc)}
        yield row


def experiment_claims():
    for n, script in TASKS.items():
        row = dict(id=f"EXP-{n}.headlines", source=script, scope="dev, " + (
            "frozen bf16 replay" if n in (16,19) else "MLX 4-bit"),
            falsifier="Replay fails or a registered README statement changes.",
            status="ERROR", expect_str="successful replay", found={})
        try:
            args = ("--cross", "--deletion") if n == 20 else ()
            log = replay(script, *args)
            if n == 16:
                log += replay("farit/src/research_explorer/intervals.py", "--check")
            report, = (ROOT / "farit/experiments").glob(f"EXP-{n}-*/README.md")
            body = report.read_text()
            expected = list(headlines(n, log))
            missing = [s for s in expected if s not in body]
            row.update(status="MISMATCH" if missing else "PASS",
                       expect_str=" / ".join(expected).replace("|", "¦"),
                       found={"README": f"{len(expected)-len(missing)}/{len(expected)} matched"})
        except (ValueError, SyntaxError, AttributeError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
            row["found"] = {"error": str(exc).replace(str(ROOT), ".")}
        yield row


if __name__ == "__main__":
    results = list(experiment_claims())
    for item in results:
        print(item["id"], item["status"], item["found"])
    sys.exit(int(any(item["status"] != "PASS" for item in results)))
