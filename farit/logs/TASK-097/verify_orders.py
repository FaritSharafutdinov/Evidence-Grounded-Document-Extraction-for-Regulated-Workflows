"""Reconstruct EXP-27 directly from both candidate sets and single-order page doubles."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations,textlayer
from sdsbench.schema import FieldPrediction
from sdsbench.evaluator import evaluate_instance

def get(p,part='rows'):
    r=json.loads(Path('farit/results',p+'.json').read_bytes())
    assert r['split']=='dev'
    return r[part]
dev={x.document:x for x in annotations.load_gold(split='dev')}
idx={(r['doc'],r['layer'],r['arm'],r['field']):r['converted'] for r in get('exp17_mlx/dev','fields')}
ref={(x['doc'],x['layer'],x['arm'],x['field']):idx[x['doc'],x['layer'],x['arm'],x['field']] for x in get('exp21_mlx/fields') if not x['review']}
ref.update({(x['document'],x['layer'],'bf16',x['field']):x['candidate'] for x in get('exp19_m5_review/decisions') if not x['review_required']})
summary=Counter()
for x in get('exp27_orders/orders'):
    n,l,a,f=(x[k] for k in ['doc','layer','arm','field'])
    d=dev[n]
    c=FieldPrediction.model_validate(ref.pop((n,l,a,f)))
    sv=evaluate_instance(d,f,d.fields[f],c,layer=l).conjunction_of(('state','value'))
    assert sv==x['sv']
    hits=[]
    for s in c.cited_spans:
        p=textlayer.load(n,l).page(s.page)
        def single(t):
            return textlayer.occurs_on_page(SimpleNamespace(text=t,row_text=t),s.text)
        hits.append([single(p.text),single(p.row_text)] if p else [False,False])
    assert hits==x['hits'] and hits
    modes={'reading','rows'}
    for u,v in hits:
        if not u:modes.discard("reading")
        if not v:modes.discard("rows")
    kind='both' if len(modes)==2 else next(iter(modes)) if modes else 'mixed' if all(map(any,hits)) else 'missing'
    assert kind==x['kind']
    summary[a,l,kind,'all']+=1
    summary[a,l,kind,'sv']+=int(sv)
    if n=='sds_20.pdf' and f=='product_cas_number' and l=='native':
        print(a,c.state.value,c.value,c.cited_spans[0].text,kind,sv)
assert not ref
for a in ['P0','P1','P2','bf16']:
    for l in ['native','ocr']:
        print(a,l,[(kind,summary[a,l,kind,'all'],summary[a,l,kind,'sv']) for kind in ['both','reading','rows','mixed','missing']])
print("PASS orders and SV")
