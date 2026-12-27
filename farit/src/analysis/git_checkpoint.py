"""Report local research changes and publication state. Never stage or push."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def pending():
    paths = git('ls-files', '-z', '--modified', '--others', '--exclude-standard', '--', 'farit')
    files = set(paths.split('\0')) - {''}
    files.update(git('diff', '--cached', '--name-only', '-z', '--', 'farit').split('\0'))
    result = {}
    for name in sorted(files - {''}):
        p = Path(name)
        if p.is_symlink():
            result[name] = 'link:' + str(p.readlink())
        elif p.is_file():
            with p.open('rb') as src:
                result[name] = hashlib.file_digest(src, 'sha256').hexdigest()
        else:
            result[name] = 'deleted'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', metavar='TASK', help='Save local starting state once')
    parser.add_argument('--since', metavar='TASK', help='Compare pending files against saved state')
    parser.add_argument('--remote', action='store_true', help='Read actual origin branch tip')
    parser.add_argument('--all', action='store_true', help='List all pending paths')
    args = parser.parse_args()
    task = args.start or args.since or 'default'
    if args.start and args.since or not task.replace('-', '').isalnum():
        parser.error('Choose one task identifier, letters, digits and hyphens only')
    if git('rev-parse', '--show-prefix'):
        parser.error('Run from repository root')
    branch = git('branch', '--show-current')
    head = git('rev-parse', 'HEAD')
    state = Path('farit/data/git-checkpoints') / (task + '.json')
    now = pending()
    print(branch, head, '| pending paths in farit:', len(now))
    if args.start:
        state.parent.mkdir(parents=True, exist_ok=True)
        with state.open('x') as out:
            json.dump(dict(head=head, paths=now), out)
        print('Local baseline saved:', state)
    if args.since:
        old = json.loads(state.read_text())
        print(git('log', '--oneline', old['head']+'..HEAD', '--', 'farit'))
        changed = [p for p in now if old['paths'].get(p) != now[p]]
    else:
        changed = list(now)
    for p in changed if args.all or args.since else changed[:10]:
        print('pending', p)
    if args.remote:
        ref = git('ls-remote', '--exit-code', 'origin', 'refs/heads/'+branch).split()[0]
        print('Live origin:', ref, 'MATCH' if ref == head else 'DIFFERENT')
    else:
        ref = git('rev-parse', '@{upstream}')
        print('Cached upstream only. Ahead / behind:', git('rev-list','--left-right','--count','HEAD...'+ref))
    if args.since and changed or args.remote and ref != head:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
