"""Recompute the real-name follow-up from raw M1, gold, and M5 records."""
from pathlib import Path
import json,sys
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations,textlayer
from sdsbench.evaluator import evaluate_instance
from farit.src.extraction import methods

def rows(path):
    j=json.loads(Path(path).read_bytes())
    assert j["split"]=="dev"
    return {(r["doc"],r["layer"],r["arm"],r["field"]):r for r in j["rows"]}
targets=rows('farit/results/exp23_24_mlx/name_replay.json')
prior=rows('farit/results/exp21_mlx/fields.json')
counts=Counter()
errors=Counter()
for d in annotations.load_gold(split="dev"):
    n=d.document
    for l in ['native','ocr']:
        texts=textlayer.load(n,l)
        for arm in ['P0','P1','P2']:
            obj=json.loads(Path(f'farit/data/exp17_mlx/{n[:-4]}_{l}_{arm}.json').read_bytes())
            assert obj['config']['split']=='dev'
            raw=methods.parse_llm_output(obj["text"])
            if raw is None:continue
            base,_=methods.llm.to_document_prediction(n,raw,texts,"rows")
            for f in ('product_name','supplier_name'):
                x=base.fields.get(f)
                if not x or x.state.value!="PRESENT":continue
                k=n,l,arm,f
                r=targets.pop(k)
                call=prior[k]['request']
                v=json.loads(Path(f'farit/data/exp21_mlx/{call}.json').read_bytes())
                y=v["text"].strip().lower()=="yes"
                assert x.value==r["value"] and x.value in v["request"]["messages"][0]["content"]
                norm=lambda s:" ".join(s.lower().split())
                match=any(norm(x.value) in norm(e.text) for e in x.cited_spans)
                sv=evaluate_instance(d,f,d.fields[f],x,layer=l).conjunction_of(("state","value"))
                assert [y,match,sv]==[r['yes'],r['match'],r['sv']]
                if not sv:errors[n,f]+=1
                for name,keep in [('all',True),('M5',y),('literal',match),('both',y and match)]:
                    if keep:counts[name,sv]+=1
assert not targets
print("PASS",counts,errors)
