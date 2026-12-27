"""Crossed M5 inputs and product/ingredient ownership controls, local dev only."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis import prompt_ablation as old
from sdsbench import annotations, textlayer

ROOT=Path("farit")
DATA=ROOT/"data/exp23_24_mlx"
OUT=ROOT/"results/exp23_24_mlx"
RULE=("The CAS must identify the product as a whole. A component CAS alone is insufficient. "
      "If the evidence does not establish product ownership, answer No.\n\n")
def prompt(field,value,page,quote,rule):
    block=f'- page {page}: '+json.dumps(quote,ensure_ascii=False)
    s=(old.m._M5_SYSTEM.replace('__FIELD__',field).replace('__STATE__','PRESENT')
       .replace('__VALUE__',value).replace('__EVIDENCE__',block))
    if rule:
        s=s.replace("Answer with exactly",RULE+"Answer with exactly")
    return [dict(role="system",content=s),dict(role="user",content="Answer with one word: Yes or No.")]

def plan():
    gold=sorted(annotations.load_gold(split="dev"),key=lambda d:d.document)
    assert len(gold)==20 and set(d.document for d in gold)==set(old.docs())
    layers={(d.document,l):textlayer.load(d.document,l) for d in gold for l in ("native","ocr")}
    def on(doc,l,p,q):
        page=layers[doc,l].page(p)
        return bool(page and textlayer.occurs_on_page(page,q))
    for d in gold:
        n=d.document
        product=d.fields["product_cas_number"]
        if product.state.value=="PRESENT":
            items=[(product.value,product.evidence,True)]
        elif d.fields["substance_or_mixture"].value=="MIXTURE" and product.state.value=="NOT_APPLICABLE":
            items=[(x.cas_number,x.evidence,False) for x in d.ingredients.items if x.cas_number]
        else:
            continue
        for i,(v,refs,pos) in enumerate(items):
            e=next(x for x in refs if v in x.text)
            lines=layers[n,"native"].page(e.page).row_text.splitlines()
            j=next((k for k,t in enumerate(lines) if v in t),None)
            window=e.text if j is None else "\n".join(lines[max(0,j-2):j+3])
            for context,q in enumerate([e.text,window]):
                for rule in (0,1):
                    yield dict(exp=24,doc=n,item=i,positive=pos,value=v,field="product_cas_number",
                               page=e.page,quote=q,context=context,rule=rule,fallback=j is None,
                               native=on(n,"native",e.page,q),ocr=on(n,"ocr",e.page,q))
    for f in ("product_name","supplier_name"):
        for i,d in enumerate(gold):
            e=d.fields[f].evidence[0]
            pages={l:[x.document for x in gold if on(x.document,l,e.page,e.text)] for l in ("native","ocr")}
            for k in range(len(gold)):
                donor=gold[(i+k)%len(gold)]
                v=donor.fields[f].value
                assert v and (k==0 or v.casefold() not in [w.casefold() for w in [d.fields[f].value,*d.fields[f].accepted_values]])
                yield dict(exp=23,doc=d.document,donor=donor.document,field=f,value=v,page=e.page,
                           quote=e.text,rule=0,positive=k==0,pages=pages)

def main(mode):
    rows=list(plan())
    DATA.mkdir(exist_ok=True)
    if mode=="generate":
        import mlx.core as mx
        mx.random.seed(0)
        backend=old.backends.MlxBackend(str(old.SNAP))
    for i,r in enumerate(rows):
        msgs=prompt(r["field"],r["value"],r["page"],r["quote"],r["rule"])
        req=dict(model=old.MODEL,revision=old.REV,limit=200,temperature=0,thinking=False,messages=msgs)
        key=old.digest(json.dumps(req,sort_keys=True))
        path=DATA/(key+".json")
        if mode=="plan":continue
        if not path.exists():
            if mode!="generate":raise FileNotFoundError(path)
            g=backend.generate(msgs,max_tokens=200)
            old.save(path,dict(request=req,text=g.text,sha256=old.digest(g.text),seconds=g.usage.latency_s,
                               prompt_tokens=g.usage.prompt_tokens,completion_tokens=g.usage.completion_tokens))
        a=json.loads(path.read_text())
        assert a["request"]==req and old.digest(a["text"])==a["sha256"]
        r.update(key=key,yes=old.m._parse_bool_verdict(a["text"],"supported"),
                 contains=" ".join(r["value"].casefold().split()) in " ".join(r["quote"].casefold().split()))
        if i%50==0:print(i,len(rows),flush=True)
    print(len(rows),sum(r["exp"]==24 for r in rows))
    if mode!="plan":old.save(OUT/"rows.json",dict(split="dev",rows=rows))

if __name__=="__main__":main(sys.argv[1])
