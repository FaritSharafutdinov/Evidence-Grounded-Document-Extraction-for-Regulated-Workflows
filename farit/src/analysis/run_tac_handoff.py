"""Run prepared TAC-only requests against an existing compatible server.

Does not start/book a server, download models, read gold, or drop rejected schema
constraints. Run from repo root. Precision must be established on the server;
the /models endpoint does not reliably certify bf16.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request
import urllib.error


def main():
    p=argparse.ArgumentParser();p.add_argument('--base-url',required=True)
    p.add_argument('--requests',type=Path,required=True);p.add_argument('--expected-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=a.requests.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=a.expected_sha256:raise ValueError('Request snapshot hash mismatch')
    requests=[json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    if not 1<=len(requests)<=10 or len({r['case_id'] for r in requests})!=len(requests):raise ValueError('Require 1–10 distinct cases')
    out=a.output.resolve();zone=(Path.cwd()/'farit').resolve()
    if not out.is_relative_to(zone):raise ValueError('Output must be inside repo-root farit/')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError('Use a new empty output directory; do not overwrite a run')
    base=a.base_url.rstrip('/');headers={'Content-Type':'application/json'}
    if os.environ.get('TAC_API_KEY'):headers['Authorization']='Bearer '+os.environ['TAC_API_KEY']
    manifest={'requests_sha256':hashlib.sha256(raw).hexdigest(),'precision':'not established by client',
        'scope':'prepared TAC supplied-anchor/paragraph diagnostic; structured-output variant, not MLX parity',
        'model':requests[0]['body']['model'],'calls':[],'complete':False}
    def save(): (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    save()
    for r in requests:
        body=r['body'];t=time.perf_counter()
        req=urllib.request.Request(base+'/v1/chat/completions',data=json.dumps(body).encode(),headers=headers,method='POST')
        try:
            with urllib.request.urlopen(req,timeout=180) as response:payload=json.load(response)
            row={'case_id':r['case_id'],'latency_s':time.perf_counter()-t,'response':payload,'error':None}
        except urllib.error.HTTPError as e:
            row={'case_id':r['case_id'],'latency_s':time.perf_counter()-t,'status':e.code,
                'error_body':e.read(4000).decode(errors='replace'),'error':str(e)}
        except OSError as e:row={'case_id':r['case_id'],'latency_s':time.perf_counter()-t,'error':str(e)}
        (out/(r['case_id']+'.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n')
        manifest['calls'].append({'case_id':r['case_id'],'latency_s':row['latency_s'],
            'error':row['error'],'usage':row.get('response',{}).get('usage')})
        save();print(r['case_id'],'ERROR' if row['error'] else 'saved',flush=True)
        if row['error']:raise SystemExit('Stopped after error; constraints were not silently removed')
    manifest['complete']=True;save()


if __name__=='__main__':main()
