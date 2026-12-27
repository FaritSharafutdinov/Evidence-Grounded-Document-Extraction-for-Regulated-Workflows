"""One visible OpenCode session per request. Keep the actual input and final reply."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "farit/data/explorer-runs"
MODEL = "opencode/deepseek-v4.1-flash-free"


def atomic(path, value):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(f.name, path)


def invoke(config, title, prompt):
    LOG.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    name = stamp[:19].replace(":", "-") + "-" + uuid.uuid4().hex[:6]
    path = LOG / (name + ".json")
    run = dict(start=stamp, title=title, model=MODEL, prompt=prompt, status="running")
    atomic(path, run)
    print(f"{title} · {path}", flush=True)
    try:
        with tempfile.TemporaryDirectory(dir=LOG) as tmp:
            directory = Path(tmp) / "opencode"
            directory.mkdir()
            atomic(directory / "opencode.json", config)
            env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "XDG_CONFIG_HOME": tmp,
                   "OPENCODE_DISABLE_PROJECT_CONFIG":"1", "OPENCODE_DISABLE_CLAUDE_CODE":"1",
                   "OPENCODE_DISABLE_DEFAULT_PLUGINS":"1", "OPENCODE_DISABLE_EXTERNAL_SKILLS":"1",
                   "OPENCODE_DISABLE_AGENTS_MD":"1"}
            proc = subprocess.run(["opencode", "--standalone", "run", "--format", "json",
                                   "--agent", "kg-index", "--model", MODEL, "--title", title, prompt],
                                  env=env, cwd=ROOT, capture_output=True, text=True, timeout=100)
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
        sessions = {e["sessionID"] for e in events if e.get("sessionID")}
        if len(sessions) == 1:
            run["session"] = sessions.pop()
            print("opencode -s", run["session"], flush=True)
        run["reply"] = "".join(e["part"]["text"] for e in events if e["type"]=="text").strip()
        errors = [e["error"].get("type") for e in events if e["type"]=="error"]
        if proc.returncode or errors or any(e["type"].startswith("tool") for e in events):
            raise ValueError(f"OpenCode: {errors or 'запрос отклонён'}")
        if not re.fullmatch(r"ses_[a-zA-Z0-9]+", run.get("session","")):
            raise ValueError("Нет ID сессии")
        finish, = [e["part"] for e in events if e["type"]=="step_finish"]
        run.update(cost=finish.get("cost"), tokens=finish.get("tokens"))
        if run["cost"] != 0:
            raise ValueError("Не подтверждена нулевая стоимость")
        answer = run["reply"]
        if answer.startswith("```json") and answer.endswith("```"):
            answer = answer[7:-3].strip()
        result = json.loads(answer)
        run["status"] = "received"
        return result, run
    except Exception as exc:
        run.update(status="error", error=str(exc)[:300])
        raise
    finally:
        atomic(path, run)
