"""Descriptive link from EXP-24 to real saved M1 errors, dev only."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations
from farit.src.analysis.prompt_ablation import save

base=Path('farit/results')
def read(name,part):
    r=json.loads((base/(name+'.json')).read_text())
    assert r['split']=='dev'
    return r[part]

def main():
    gold={d.document:d for d in annotations.load_gold(split='dev')}
    field='product_cas_number'
    found={(x['doc'],x['layer'],x['arm']):x['found'] for x in read('exp21_mlx/page_check','rows')
           if x['field']==field and x['arm']!='bf16'}
    rows=[]
    for r in read('exp21_mlx/fields','rows'):
        if r['field']!=field or r['answer'][0]!='PRESENT':continue
        d=gold[r['doc']]
        value=r['answer'][1]
        k=r['doc'],r['layer'],r['arm']
        assert (k in found)==(not r['review'])
        rows.append(dict(doc=r['doc'],layer=r['layer'],arm=r['arm'],value=value,sv=r['sv'],
                         verdict=r['verdict'],released=not r['review'],page=found.get(k,False),
                         component=not r['sv'] and any(x.cas_number==value for x in d.ingredients.items)))
    save(base/'exp23_24_mlx/real.json',dict(split='dev',rows=rows))
    for arm in ['P0','P1','P2','all']:
        for layer in ['native','ocr','both']:
            group=[x for x in rows if arm in ('all',x['arm']) and layer in ('both',x['layer'])]
            print(arm,layer,'present / cited / released / page (N, correct, wrong component)',
                  [(len(a),sum(x['sv'] for x in a),sum(x['component'] for x in a))
                   for a in (group,[x for x in group if x['verdict']!='skipped'],
                             [x for x in group if x['released']],[x for x in group if x['page']])])
    print("wrong after page",[(r["doc"],r["layer"],r["arm"],r["value"]) for r in rows if r["page"] and not r["sv"]])

if __name__=="__main__":main()
