"""Manage the per-login macOS Explorer job without writing to ~/Library."""
import argparse
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

from runner import ROOT, LOG

LABEL = "local.farit.research-explorer"
DOMAIN = f"gui/{os.getuid()}"
PLIST = LOG / (LABEL+".plist")


def main(action):
    if action == "stop":
        subprocess.run(["launchctl","bootout",DOMAIN+"/"+LABEL],check=True)
    elif action == "status":
        subprocess.run(["launchctl","print",DOMAIN+"/"+LABEL],check=True)
    else:
        LOG.mkdir(mode=0o700,parents=True,exist_ok=True)
        binary = shutil.which("opencode")
        if not binary:
            raise SystemExit("OpenCode CLI не найден")
        env = dict(HOME=str(Path.home()), PATH=str(Path(binary).parent)+":/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin")
        job = dict(Label=LABEL,WorkingDirectory=str(ROOT),RunAtLoad=True,StartInterval=600,
                   EnvironmentVariables=env,ProcessType="Background",
                   ProgramArguments=[sys.executable,"-B",str(Path(__file__).with_name("sync.py")),"--remote"],
                   StandardOutPath=str(LOG/"schedule.log"),StandardErrorPath=str(LOG/"errors.log"))
        PLIST.write_bytes(plistlib.dumps(job))
        subprocess.run(["launchctl","bootstrap",DOMAIN,str(PLIST)],check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=("start","stop","status"))
    main(parser.parse_args().action)
