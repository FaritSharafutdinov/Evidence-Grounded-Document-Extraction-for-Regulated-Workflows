"""One incremental pass. Safe to schedule repeatedly from the repository root."""
import argparse
import datetime as dt
import fcntl
import json
import subprocess
import sys
import time

import feed
import research_state
from runner import atomic, LOG, ROOT


def sync(remote, retry):
    status = LOG / "status.json"
    old = json.loads(status.read_text()) if status.exists() else {}
    paused = not retry and old.get("retry_after",0) > time.time()
    state = {"started":dt.datetime.now().astimezone().isoformat(timespec="seconds"),
             "mode":"DeepSeek" if remote else "local","status":"running","model_calls":0,"sessions":[]}
    atomic(status,state)
    try:
        before = json.loads(feed.INDEX.read_text())
        state["rechecked"] = research_state.refresh()
        updated = 0
        if paused:
            state.update(retry_after=old["retry_after"], feed_error="retry pending")
        else:
            try:
                updated = feed.refresh(remote=remote,stats=state)
            except Exception as exc:
                state.update(retry_after=time.time()+3600, feed_error=str(exc)[:500])
        after = json.loads(feed.INDEX.read_text())
        changed = sorted(k for k in before["seen"].keys() | after["seen"].keys()
                         if before["seen"].get(k)!=after["seen"].get(k)
                         or before["cards"].get(k)!=after["cards"].get(k))
        state.update(count=updated, changed=changed)
        cmd = [sys.executable,"-B",str(feed.HERE/"build.py")]
        check = subprocess.run(cmd+["--check"],cwd=ROOT,capture_output=True,text=True)
        if check.returncode:
            if "Traceback" in check.stderr:
                raise RuntimeError(check.stderr[-800:])
            # Preserve the source review gate. Never accept or pin changes here.
            subprocess.run(cmd+["--offline"],cwd=ROOT,check=True)
            check = subprocess.run(cmd+["--check"],cwd=ROOT,capture_output=True,text=True)
        state.update(status="review" if check.returncode else "ok",details=check.stderr[:1600])
        if state.get("feed_error"):
            state["status"] = "feed_error"
            return 1
        return check.returncode
    except Exception as exc:
        state.update(status="error",error=str(exc)[:900],retry_after=time.time()+3600)
        raise
    finally:
        atomic(status,state)
        if state.get("changed") or state["status"] != old.get("status"):
            with (LOG/"history.jsonl").open("a") as out:
                print(json.dumps(state,ensure_ascii=False),file=out)
        print(json.dumps(state,ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--remote",action="store_true",help="Разрешить передачу словарных тем в OpenCode")
    parser.add_argument("--retry",action="store_true",help="Повторить после ошибки без часовой паузы")
    args = parser.parse_args()
    LOG.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (LOG/"sync.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        sys.exit(sync(args.remote,args.retry))
