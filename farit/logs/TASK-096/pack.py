"""Private offline replay inputs only. Never publish this archive."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.prompt_ablation import SNAP

with open('data/manifest.csv') as f:
    dev = {r['document'] for r in csv.DictReader(f) if r['split']=='dev'}
assert len(dev)==20 and __debug__
files = {}
data = Path('farit/data')
for layer in ('native','ocr'):
    for i in range(1,7):
        p = data/f'predictions/s4_M{i}_{layer}.json'
        r = json.loads(p.read_bytes())
        assert r['configuration']['split']=='dev' and {x['document'] for x in r['documents']}==dev
        files[str(p)] = p
    p = data/f'predictions/s4_M5_{layer}.meta.json'
    r = json.loads(p.read_bytes())
    assert r['split']=='dev' and all(x['document'] in dev for x in r['calls'])
    files[str(p)] = p
for n,count in [(17,120),(18,236),(20,96),(22,24)]:
    rows = list((data/f'exp{n}_mlx').glob('sds_*.json'))
    assert len(rows)==count
    for p in rows:
        c = json.loads(p.read_bytes())['config']
        assert c['document'] in dev and c['split']=='dev'
        files[str(p)] = p
r = json.loads(Path('farit/results/exp21_mlx/fields.json').read_bytes())
assert r['split']=='dev' and all(x['doc'] in dev for x in r['rows'])
keys = {x['request'] for x in r['rows'] if x.get('request')}
assert len(keys)==432
for key in keys:
    assert len(key)==64 and key.isalnum()
    p = data/f'exp21_mlx/{key}.json'
    files[str(p)] = p
for name in ['config.json','chat_template.jinja','tokenizer.json','tokenizer_config.json','vocab.json']:
    files[f'farit/data/replay-tokenizer/{name}'] = SNAP/name
out = data/'exp16-22-private.zip'
manifest = Path('farit/logs/TASK-096/private.sha256')
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
    out.chmod(0o600)
    for name,p in sorted(files.items()):
        z.writestr(name,p.read_bytes())
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    manifest.write_text(''.join(f'{hashlib.sha256(z.read(name)).hexdigest()}  {name}\n' for name in sorted(files)))
print(len(files),out)
