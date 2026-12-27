"""Local Explorer projections. No network, staging, publishing or source approval."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from runner import ROOT, LOG, atomic

BASE = ROOT / 'farit'
CACHE = LOG / 'registry.json'


def fingerprint():
    """Watch versions of verifier inputs including private caches, not generated pages."""
    digest = hashlib.sha256()
    for pattern in ('experiments/EXP-*/README.md', 'src/analysis/*.py', 'src/extraction/*.py',
                    'logs/TASK-*/**/*.py', 'results/**/*.json', 'results/cost_accounting.md',
                    'docs/RESEARCH-STATE.md', 'docs/report-2026-10-23.md', 'SPRINT.md',
                    'PACKAGE.md', 'data/exp*_mlx/*.json', 'data/corpus/*', 'hub/*.py'):
        for p in sorted(BASE.glob(pattern)):
            if not p.is_file() or '/share_' in str(p):
                continue
            stat = p.stat()
            digest.update(f'{p.relative_to(BASE)}:{stat.st_size}:{stat.st_mtime_ns}\n'.encode())
    return digest.hexdigest()


def refresh():
    key = fingerprint()
    old = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if old.get('key') == key and (not old.get('error') or time.time() < old['retry']):
        return False
    out = LOG / 'local_claims'
    try:
        job = subprocess.run([sys.executable, '-B', 'farit/src/analysis/claims_audit.py',
                              '--out', str(out)], cwd=ROOT, timeout=480, capture_output=True)
        if job.returncode not in (0, 1) or b'claims:' not in job.stdout:
            raise RuntimeError(job.stderr.decode(errors='replace')[-350:] or 'Audit unavailable')
        if key != fingerprint():
            return False
        result = json.loads(out.with_suffix('.json').read_text())
        atomic(CACHE, dict(key=key, audit=result, checked=dt.datetime.now().astimezone().isoformat(timespec='minutes')))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        atomic(CACHE, dict(old, key=key, error=str(exc)[:400], retry=time.time()+3600))
    return True


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, timeout=25,
                                   stderr=subprocess.DEVNULL).rstrip()


def git_state():
    head = git('rev-parse', 'HEAD')
    branch = git('branch','--show-current') or 'HEAD'
    result = dict(head=head, branch=branch, history={}, commits=[], dirty=[], ahead=None)
    try:
        result['upstream'] = git('rev-parse','--abbrev-ref','@{upstream}')
        result['ahead'],result['behind'] = map(int,git('rev-list','--left-right','--count','HEAD...@{upstream}').split())
    except subprocess.CalledProcessError:
        pass
    result['dirty'] = sorted(set(filter(None,(git('diff','--name-only','-z','HEAD','--','farit')+
                        git('ls-files','-o','--exclude-standard','-z','--','farit')).split('\0'))))
    for block in git('log','--format=%x1e%H%x1f%cs%x1f%s','--name-only','--','farit').split('\x1e')[1:]:
        title,*paths=block.strip().splitlines()
        sha,date,label=title.split('\x1f',2)
        result['commits'].append(dict(sha=sha,date=date,label=label))
        for path in filter(None,paths):
            if path.startswith(('farit/experiments/','farit/results/','farit/decisions/','farit/src/')):
                result['history'].setdefault(path,[]).append(sha)
    return result


def snapshot(nodes):
    try:
        repo=git_state()
    except (OSError,subprocess.SubprocessError):
        repo=None
    cache=json.loads(CACHE.read_text()) if CACHE.exists() else {}
    audit=cache.get('audit') or json.loads((BASE/'results/claims_audit.json').read_text())
    stale=bool(cache.get('error')) or cache.get('key')!=fingerprint()
    docs=[]
    for pattern,kind in [('experiments/EXP-*/README.md','Опыт'),('decisions/DEC-*.md','Решение'),
                         ('steering/reviews/*.md','Рецензия'),('steering/*-note.md','Обратная связь')]:
        for p in BASE.glob(pattern):
            text=p.read_text()
            path=p.relative_to(ROOT).as_posix()
            m=re.match(r'(EXP-\d+)',p.parent.name)
            code=m[1] if m else None
            node=next((k for k,v in nodes.items() if code and re.match(code+r'\b',v['title'].replace('‑','-'))),None)
            excerpt=re.search(r'^## (?:Results?|Findings|Выводы|Результаты|Decision|Verdict)\b[^\n]*\n+([^#]+)',text,re.I|re.M)
            docs.append(dict(path=path,kind=kind,code=code,node=node,
                  title=next((l.strip('# ') for l in text.splitlines() if l.startswith('# ')),p.stem),
                  summary=excerpt[1].strip()[:420] if excerpt else '',
                  hash=hashlib.sha256(text.encode()).hexdigest(),mtime=int(p.stat().st_mtime)))
    docs.sort(key=lambda d:(d['mtime'],d['path']),reverse=True)
    return dict(repo=repo,docs=docs,claims=audit['claims'],checked=cache.get('checked'),
                stale=stale,error=cache.get('error'),split=audit['split']['ok'],
                derived=audit['derived_issues'],warnings=sum(map(len,audit['overclaim'].values())))
