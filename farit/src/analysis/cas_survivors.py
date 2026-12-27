"""Exploratory string-shape filter on the complete EXP-24 replay."""
import re,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.cas_replay import read,base
from farit.src.analysis.report_ablation import table
from sdsbench import annotations,textlayer

def shape(value):
    return bool(re.fullmatch(r"[0-9]{2,7}-[0-9]{2}-[0-9]",value))

def main():
    gold={d.document:d for d in annotations.load_gold(split='dev')}
    obs=read('exp23_24_mlx/real','rows')
    assert all(r["doc"] in gold for r in obs)
    groups=[]
    for label,rows in [('All',obs),('Shape only',[r for r in obs if shape(r['value'])]),('Yes',[r for r in obs if r['released']]),('Yes + page',[r for r in obs if r['page']]),('Yes + page + shape',[r for r in obs if r['page'] and shape(r['value'])])]:
        total=len(rows)
        correct=sum(r["sv"] for r in rows)
        owner=sum(r["component"] for r in rows)
        groups.append([label,total,correct,owner,total-correct-owner,len({r['doc'] for r in rows if r['sv']})])
    txt="# Post-hoc diagnostic · surviving product CAS claims\n\n"+table(["Stage","Outputs","SV","Wrong ingredient","Other errors","Sheets with correct outputs"],groups)
    txt+="\n\nShape only is a separate branch applied directly to all PRESENT answers. The shape probe checks only [0-9]{2,7}-[0-9]{2}-[0-9] over the full string. The choice followed inspection of the errors. This is neither registry verification nor an estimate on fresh cases.\n\n"
    survivors=Counter((r["doc"],r["value"]) for r in obs if r["page"])
    rows=[]
    for (n,v),count in sorted(survivors.items()):
        g=gold[n]
        item=next((x for x in g.ingredients.items if x.cas_number==v),None)
        tag='Correct product' if g.fields["product_cas_number"].value==v else f'Ingredient · {item.name}' if item else 'Other'
        doc=textlayer.load(n,'native')
        pages=[str(i) for i,p in enumerate(doc.pages,1) if v in p.row_text]
        rows.append([n,g.fields["substance_or_mixture"].value,v,count,tag,shape(v),', '.join(pages)])
    txt+="The following pairs survived Yes + page, before applying the shape check.\n\n"
    txt+=table(["SDS","Form","Value","Repeats","Gold match","Shape","Literal native pages"],rows)
    txt+="\n\nNative page locations are leads for manual inspection. The M1 input may instead have used OCR. A failing format screen does not prove which neighboring field supplied a value.\n"
    (base/'exp23_24_mlx/survivors.md').write_text(txt)
    print(txt)

if __name__=="__main__":main()
