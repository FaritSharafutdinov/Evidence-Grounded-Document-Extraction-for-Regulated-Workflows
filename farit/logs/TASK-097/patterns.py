"""Concentration diagnostic, descriptive only."""
from pathlib import Path
import json
from collections import Counter
data=json.loads(Path("farit/results/exp23_24_mlx/rows.json").read_text())
assert data["split"]=="dev"
for field in ('product_name','supplier_name'):
    rows=[r for r in data["rows"] if r["field"]==field and not r['positive']]
    errors=[r for r in rows if r["yes"]]
    print(field)
    for k in ['doc','donor']:
        c=Counter(x[k] for x in errors)
        print(k,len(c),c.most_common(5))
    print("first error",[(x["value"],x["quote"]) for x in errors[:1]])
    print('yes across literals',Counter((r["yes"],r["contains"]) for r in rows))
    print('by sheet after deleting all pairs involving each sheet')
    print([sum(x['doc']!=n and x['donor']!=n for x in errors) for n in sorted({x['doc'] for x in rows})])
