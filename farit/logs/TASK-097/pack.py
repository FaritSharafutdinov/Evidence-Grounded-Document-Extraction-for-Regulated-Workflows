"""Private supplement to the TASK-096 archive. Run after the raw audit."""
import hashlib
import json
from pathlib import Path
import zipfile

paths=set()
for folder,n in [('exp23_24_mlx',1008),('exp25_mlx',408),('exp26_mlx',296)]:
    data=json.loads(Path('farit/results',folder,'rows.json').read_bytes())
    if data['split']!='dev' or len(data['rows'])!=n:raise ValueError(folder)
    for x in data['rows']:
        key=x['key']
        p=Path('farit/data',folder,key+'.json')
        row=json.loads(p.read_bytes())
        if hashlib.sha256(json.dumps(row['request'],sort_keys=True).encode()).hexdigest()!=key:raise ValueError(p)
        paths.add(p)
out=Path('farit/data/exp23-26-private.zip')
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
    out.chmod(0o600)
    for p in sorted(paths):z.writestr(str(p),p.read_bytes())
with zipfile.ZipFile(out) as z:
    if z.testzip() is not None:raise ValueError("archive corrupt")
    manifest=''.join(hashlib.sha256(z.read(p)).hexdigest()+'  '+p+'\n' for p in z.namelist())
    Path('farit/logs/TASK-097/private.sha256').write_text(manifest)
print(len(paths),out)
