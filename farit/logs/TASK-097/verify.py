"""Reconstruct the probes directly from dev annotations and raw requests."""
import sys,json,hashlib,itertools
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations,textlayer
from sdsbench.schema import FieldPrediction
from sdsbench.evaluator import evaluate_instance
from farit.src.extraction.methods import _M5_SYSTEM

def read(p):return json.loads(Path(p).read_bytes())
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):
    data=read(p)
    assert data["split"]=="dev"
    return data["rows"]
gold={x.document:x for x in annotations.load_gold(split="dev")}
assert len(gold)==20
docs={(n,l):textlayer.load(n,l) for n in gold for l in ("native","ocr")}
def present(n,l,p,q):
    page=docs[n,l].page(p)
    return bool(page and textlayer.occurs_on_page(page,q))
root=Path("farit/results/exp23_24_mlx")
raw={}
cost={}
for ex,folder in [(23,"exp23_24_mlx"),(25,"exp25_mlx")]:
    for p in Path("farit/data",folder).glob("*.json"):
        x=read(p)
        req=x["request"]
        assert req["revision"]=="93760be4f1f69842a46bc13dbdc0f19e291392a3"
        assert req["limit"]==200 and req["temperature"]==0 and not req["thinking"]
        assert p.stem==sha(json.dumps(req,sort_keys=True)) and sha(x["text"])==x["sha256"]
        assert x["text"].strip().lower() in ["yes","no"]
        a,b=req["messages"]
        assert b=={"role":"user","content":"Answer with one word: Yes or No."} and a["role"]=="system"
        raw[ex,a["content"]]=(p.stem,x["text"].strip().lower()=="yes")
        cost[p.stem]=x
allrows=[]
def check(ex,n,f,v,p,q,rule,pos,**extra):
    pre=_M5_SYSTEM.replace("__FIELD__",f).replace("__STATE__","PRESENT").replace("__VALUE__",v)
    pre=pre.replace("__EVIDENCE__","- page %d: %s"%(p,json.dumps(q,ensure_ascii=False)))
    if rule:
        pre=pre.replace("Answer with exactly","The CAS must identify the product as a whole. A component CAS alone is insufficient. If the evidence does not establish product ownership, answer No.\n\nAnswer with exactly")
    key,yes=raw[25 if ex==25 else 23,pre]
    row=dict(value=v,quote=q,positive=pos,rule=rule,key=key,yes=yes,**extra)
    if ex!=25:row.update(exp=ex,doc=n,field=f,page=p,contains=" ".join(v.lower().split()) in " ".join(q.lower().split()))
    allrows.append(row)
    return yes

def usage(ex):
    items=[x for x in allrows if x.get("exp",25)==ex]
    keys={r['key'] for r in items}
    print(ex,"rows",len(items),"unique",len(keys),"seconds/input/output",*[round(sum(cost[k][metric] for k in keys),2) for metric in ["seconds","prompt_tokens","completion_tokens"]])
    return items

def real():
    s=read("farit/results/exp17_mlx/dev.json")
    assert s["split"]=="dev"
    orig={(r['doc'],r['layer'],r['arm']):r for r in s["fields"] if r["field"]=="product_cas_number" and r["answer"][0]=="PRESENT"}
    actual=load(root/"real.json")
    for x in actual:
        n,l,a=x["doc"],x["layer"],x["arm"]
        g=gold[n]
        r=orig.pop((n,l,a))
        pred=FieldPrediction.model_validate(r["converted"])
        assert pred.value==x["value"]
        f=r["field"]
        ok=evaluate_instance(g,f,g.fields[f],pred,layer=l).conjunction_of(("state","value"))
        assert x["sv"]==ok and x["component"]==(not ok and pred.value in {i.cas_number for i in g.ingredients.items})
        if pred.cited_spans:
            ref=next(y for y in load('farit/results/exp21_mlx/fields.json') if (y['doc'],y['layer'],y['arm'],y['field'])==(n,l,a,f))
            obj=read('farit/data/exp21_mlx/'+ref["request"]+'.json')
            assert obj['text'].strip().lower()==x["verdict"]
        else:assert x["verdict"]=="skipped"
        assert x["released"]==(x["verdict"]=="yes")
        assert x["page"]==(x["released"] and all(present(n,l,z.page,z.text) for z in pred.cited_spans))
    assert not orig
    def shape(v):
        parts=v.split("-")
        return (len(parts)==3 and all(a.isascii() and a.isdigit() for a in parts)
                and 2<=len(parts[0])<=7 and len(parts[1])==2 and len(parts[2])==1)
    for screen in ['shape','page+shape']:
        g=[x for x in actual if shape(x['value']) and (screen=='shape' or x['page'])]
        print(screen,len(g),sum(x['sv'] for x in g),sum(x['component'] for x in g),
              {x['doc'] for x in g if x['sv']})
    print('survivors by pair',Counter((x['doc'],x['value']) for x in actual if x['page']))
    for stage in ['all','released','page']:
        group=[x for x in actual if stage=='all' or x[stage]]
        print('real',stage,len(group),sum(x['sv'] for x in group),sum(x['component'] for x in group),len({x['doc'] for x in group if x['component']}))

def ingredients():
    for n,d in gold.items():
        field=d.fields["product_cas_number"]
        if field.state.value=="PRESENT":yield n,True,field.value,field.evidence
        if d.fields["substance_or_mixture"].value=="MIXTURE":
            assert field.state.value=="NOT_APPLICABLE"
            for item in d.ingredients.items:
                if item.cas_number:yield n,False,item.cas_number,item.evidence

def cas():
    count=Counter()
    for n,pos,v,spans in ingredients():
        e=[s for s in spans if v in s.text][0]
        lines=docs[n,"native"].page(e.page).row_text.splitlines()
        k=min(i for i,s in enumerate(lines) if v in s)
        window="\n".join(s for i,s in enumerate(lines) if abs(i-k)<=2)
        for c,r in itertools.product(range(2),repeat=2):
            q=[e.text,window][c]
            check(24,n,"product_cas_number",v,e.page,q,r,pos,item=count[n],context=c,fallback=False,
                  native=present(n,"native",e.page,q),ocr=present(n,"ocr",e.page,q))
        count[n]+=1
    items=usage(24)
    for pos in [False,True]:
        by={}
        for c,r in itertools.product(range(2),repeat=2):
            g=[x for x in items if (x["context"],x["rule"],x["positive"])==(c,r,pos)]
            by[c,r]={(x["doc"],x["item"]):x["yes"] for x in g}
            print(pos,c,r,len(g),sum(x["yes"] for x in g),len({x["doc"] for x in g if x["yes"]}),"native/ocr yes",*[sum(x["yes"] and x[l] for x in g) for l in ["native","ocr"]],"transitions",Counter((by[0,0][k],v) for k,v in by[c,r].items()))
            print("No",[(x["doc"],x["value"]) for x in g if not x["yes"]][:6])
        print("all yes",sum(all(a[k] for a in by.values()) for k in by[0,0]))

def names():
    for f in ["product_name","supplier_name"]:
        for n,d in gold.items():
            e=d.fields[f].evidence[0]
            pages={l:sorted(m for m in gold if present(m,l,e.page,e.text)) for l in ['native','ocr']}
            for m,donor in gold.items():
                v=donor.fields[f].value
                check(23,n,f,v,e.page,e.text,0,n==m,pages=pages,donor=m)
        for pos in [True,False]:
            g=[x for x in allrows if x["field"]==f and x["positive"]==pos]
            print(f,pos,len(g),sum(x["yes"] for x in g),sum(x["contains"] for x in g),[(x["doc"],x["donor"]) for x in g if x["yes"]!=pos][:12])
            if pos:
                for l in ["native","ocr"]:
                    print(l,"true kept / transplants kept",sum(x["yes"] and x["doc"] in x["pages"][l] for x in g),sum(len(set(x["pages"][l])-{x["doc"]}) for x in g if x["yes"]))
    usage(23)

def swap():
    ids=sorted({v for _,_,v,_ in ingredients()})
    for rule in [0,1]:
        pairs={}
        for v,w in zip(ids,ids[1:]+ids[:1]):
            for first in [0,1]:
                pair=[]
                for pos in [True,False]:
                    nums=[v,w] if not first else [w,v]
                    labels=["Product","Ingredient"] if pos!=bool(first) else ["Ingredient","Product"]
                    q="\n".join(f"{a} CAS: {b}" for a,b in zip(labels,nums))
                    pair.append(check(25,None,"product_cas_number",v,1,q,rule,pos,other=w,position=first))
                pairs[v,first]=tuple(pair)
        for order in [0,1]:print("swap",rule,order,Counter(pairs[v,order] for v in ids))
        print("both orders",sum(pairs[v,0]==pairs[v,1]==(True,False) for v in ids))
    usage(25)

if __name__=="__main__":
    real()
    cas()
    if "--partial" not in sys.argv:
        names()
        def canon(rows):return sorted(json.dumps(r,sort_keys=True) for r in rows)
        assert canon(allrows)==canon(load(root/"rows.json"))
        if "--no-swap" not in sys.argv:
            swap()
            assert canon([r for r in allrows if "exp" not in r])==canon(load("farit/results/exp25_mlx/rows.json"))
        print("PASS all archived rows and raw verdicts")
