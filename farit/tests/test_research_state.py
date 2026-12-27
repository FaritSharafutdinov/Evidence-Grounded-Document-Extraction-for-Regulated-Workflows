"""Offline checks for incremental Explorer updates. No inference or external calls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/research_explorer"))
import research_state as rs


@pytest.fixture
def workspace(monkeypatch):
    with tempfile.TemporaryDirectory(dir=rs.BASE/'data') as directory:
        root=Path(directory).resolve()
        base=root/'farit'
        report=base/'experiments/EXP-99-test/README.md'
        report.parent.mkdir(parents=True)
        report.write_text('# EXP-99\n## Results\nFirst result')
        for k,v in dict(ROOT=root, BASE=base, LOG=base, CACHE=base/'registry.json').items():
            monkeypatch.setattr(rs,k,v)
        yield report


def test_new_report_change_failure_and_recovery(workspace,monkeypatch):
    calls=[]
    def audit(*args,**kwargs):
        calls.append(1)
        rs.atomic(rs.LOG/'local_claims.json',dict(claims=[],split={'ok':True},derived_issues=[],overclaim={}))
        return subprocess.CompletedProcess([],0,b'claims: 0',b'')
    monkeypatch.setattr(rs,'git_state',lambda:None)
    monkeypatch.setattr(rs.subprocess,'run',audit)
    assert rs.refresh() and not rs.refresh() and len(calls)==1
    old=rs.snapshot({})
    assert not old['stale'] and old['docs'][0]['node'] is None
    workspace.write_text('# EXP-99\n## Results\nRevised result')
    new=rs.snapshot({})
    assert new['stale'] and new['docs'][0]['hash']!=old['docs'][0]['hash']
    assert 'Revised' in new['docs'][0]['summary']
    monkeypatch.setattr(rs.subprocess,'run',lambda *a,**k: subprocess.CompletedProcess([],1,b'',b'no raw inputs'))
    assert rs.refresh() and rs.snapshot({})['error'] and rs.snapshot({})['stale']
    assert not rs.refresh()
    workspace.write_text('# EXP-99\n## Results\nRestored')
    monkeypatch.setattr(rs.subprocess,'run',audit)
    assert rs.refresh() and not rs.snapshot({})['stale']


def test_commit_and_working_tree(workspace):
    def git(*args):
        return subprocess.run(['git',*args],cwd=rs.ROOT,check=True,capture_output=True)
    git('init','-q')
    git('add','farit/experiments')
    git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','Initial')
    rel=workspace.relative_to(rs.ROOT).as_posix()
    first=rs.git_state()
    assert first['history'][rel]==[first['head']] and first['ahead'] is None
    workspace.write_text('modified')
    assert rel in rs.git_state()['dirty']
