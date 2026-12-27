"""EXP-27: decompose occurrence by text representation without modifying the evaluator."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.cas_replay import read,base
from farit.src.analysis.prompt_ablation import save
from farit.src.analysis.report_ablation import table
from sdsbench import annotations,textlayer

def classify(matches):
    if not matches or not all(a or b for a,b in matches):return 'missing'
    reading=all(a for a,b in matches)
    rows=all(b for a,b in matches)
    if reading and rows:return 'both'
    return 'reading' if reading else 'rows' if rows else 'mixed'

def main():
    dev={d.document for d in annotations.load_gold(split="dev")}
    docs={(n,l):textlayer.load(n,l) for n in dev for l in ['native','ocr']}
    norm=lambda v:textlayer.normalize_for_search(v)[0]
    rows=[]
    for r in read('exp21_mlx/page_check','rows'):
        d=docs[r['doc'],r['layer']]
        hits=[]
        for span in r['spans']:
            p=d.page(span['page'])
            q=norm(span['text'])
            hits.append([bool(p and q and q in norm(getattr(p,k))) for k in ('text','row_text')])
        kind=classify(hits)
        assert r['found']==(kind!='missing')
        rows.append(dict(doc=r['doc'],arm=r['arm'],field=r['field'],layer=r['layer'],sv=r['sv'],kind=kind,hits=hits))
    out=base/'exp27_orders'
    save(out/'orders.json',dict(split='dev',rows=rows))
    data=[]
    for arm in ['P0','P1','P2','bf16']:
        for layer in ['native','ocr']:
            g=[r for r in rows if r['arm']==arm and r['layer']==layer]
            counts=[]
            for kind in ['both','reading','rows','mixed','missing']:
                a=[r for r in g if r['kind']==kind]
                counts.append(f"{len(a)} ({sum(x['sv'] for x in a)})")
            data.append([arm,layer,len(g),*counts])
    t=table(['Arm','Layer','N','Both','Reading only','Rows only','Mixed','Missing'],data)
    print(t)
    (out/'tables.md').write_text('# EXP-27 · M5 automatic candidates by page order\n\nCells show candidate count (SV-correct count). Each span must be found on its cited page. Mixed requires the union across spans. Missing includes any failed span. Original M5 inputs are identical across the page checks. P0/P1/P2 use local MLX. bf16 uses the frozen EXP-19 replay.\n\n'+t+'\n')
    print("order-sensitive product CAS",[(r["doc"],r["arm"],r["layer"],r["kind"]) for r in rows if r["field"]=="product_cas_number" and r["kind"] in ("reading","rows")])
if __name__=="__main__":main()
