"""Re-score EXP-17 from complete raw triplets. Never call a model."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.prompt_ablation import (
    DATA, OUT, ARMS, MODEL, REV, IDS, EXAMPLES, PILOT, m, digest, docs, requests, save
)
from sdsbench import annotations
from sdsbench.evaluator import evaluate_instance

LAYERS=("native","ocr")
FORM="substance_or_mixture"


def subset(doc,field):
    if field not in IDS:
        return "form" if field==FORM else "other"
    if doc=="sds_04.pdf" or (doc=="sds_13.pdf" and field!="chemical_formula"):
        return "missed"
    if doc=="sds_16.pdf":
        return "positive"
    if doc in {"sds_06.pdf","sds_13.pdf"}:
        return "absence"
    return "remaining_ids"


def score(doc,layer,arm,row,model=MODEL,revision=REV):
    name=doc.document
    cfg=row["config"]
    assert cfg["split"]=="dev" and cfg["document"]==name and cfg["arm"]==arm and cfg["layer"]==layer
    assert cfg["model"]==model and cfg["revision"]==revision and cfg["temperature"]==0 and not cfg["thinking"]
    text=row["text"]
    assert digest(text)==row["sha256"] and row["messages"]==requests(name,layer)[arm]
    try:
        raw=json.loads(text)
        valid=True
    except ValueError:
        raw=m.extract_json_object(text)
        valid=False
    raw=raw if isinstance(raw,dict) else {}
    try:
        m.llm.LlmOutput.model_validate(raw)
        schema=True
    except ValueError:
        schema=False
    try:
        output=m.parse_llm_output(text)
    except (TypeError, ValueError):
        output=None
    pred=None
    violations=[]
    if output is not None:
        pred,violations=m.llm.to_document_prediction(name,output,m.textlayer.load(name,layer),"rows")
    call=dict(**cfg,strict=valid and schema,sha256=row["sha256"],input_tokens=row["input_tokens"],output_tokens=row["output_tokens"],
              seconds=row["seconds"],valid_json=valid,schema=schema,parsed=pred is not None,
              issues=dict(Counter(v.code for v in violations)),example_echo=[x for x in EXAMPLES if x in text],
              placeholders=any(x in text for x in ("<form>","<state>","<value or null>","<derivation>","<rule or null>")),
              ingredients=pred.ingredients.model_dump(mode="json") if pred and pred.ingredients else None)
    fields=[]
    for f,g in doc.fields.items():
        p=pred.fields.get(f) if pred else None
        r=evaluate_instance(doc,f,g,p,layer=layer)
        original=raw.get(f,{})
        original=original if isinstance(original,dict) else {}
        answer=[p.state.value,p.value] if p else [None,None]
        raw_pair=[original.get("state"),original.get("value")]
        fields.append(dict(doc=name,layer=layer,arm=arm,field=f,group=subset(name,f),
                           gold=[g.state.value,g.value],raw=raw_pair,answer=answer,
                           repaired=raw_pair!=answer,raw_object=original,axes=r.axes,sv=r.conjunction_of(("state","value")),joint=r.joint_correct,
                           converted=p.model_dump(mode="json") if p else None))
    state,form=next(x for x in fields if x["field"]==FORM)["answer"]
    call["invalid_form"]=state=="PRESENT" and str(form).strip().upper() not in ("SUBSTANCE","MIXTURE","ARTICLE")
    call["substance_na"]=[x["field"] for x in fields if x["field"] in IDS and x["answer"][0]=="NOT_APPLICABLE" and str(form).strip().upper()=="SUBSTANCE"]
    return call,fields


def summarize(rows):
    by_key={(r["doc"],r["layer"],r["field"],r["arm"]):r for r in rows}
    stats=[]
    for layer in LAYERS:
        for arm in ARMS:
            for group in ("all","missed","positive","absence","remaining_ids","form","other","identifiers","mixture_ids"):
                selected=[r for r in rows if r["layer"]==layer and r["arm"]==arm and (
                    group=="all" or group==r["group"] or (group=="identifiers" and r["field"] in IDS)
                    or (group=="mixture_ids" and r["field"] in IDS and
                        by_key[r["doc"],layer,FORM,arm]["gold"][1]=="MIXTURE"))]
                pairs=[(by_key[r["doc"],layer,r["field"],"P0"],r) for r in selected]
                stats.append(dict(layer=layer,arm=arm,group=group,n=len(pairs),
                    sv=sum(r["sv"] for _,r in pairs),joint=sum(r["joint"] for _,r in pairs),
                    changed=sum(b["answer"]!=r["answer"] for b,r in pairs),
                    gains=sum(not b["sv"] and r["sv"] for b,r in pairs),
                    losses=sum(b["sv"] and not r["sv"] for b,r in pairs),
                    na=sum(r["answer"][0]=="NOT_APPLICABLE" for _,r in pairs),
                    repairs=sum(r["repaired"] for _,r in pairs)))
    return stats


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scope",choices=["pilot","dev","progress"],default="dev")
    parser.add_argument("--hub-revision",help="Score isolated IDH outputs from this revision")
    args=parser.parse_args()
    scope=args.scope
    data_dir,out_dir,model,revision=DATA,OUT,MODEL,REV
    if args.hub_revision:
        from farit.src.analysis import ablation_hub as hub
        data_dir,out_dir,model,revision=hub.DATA,hub.OUT,hub.MODEL,args.hub_revision
    names=docs()
    gold={d.document:d for d in annotations.load_gold(split="dev")}
    assert set(names)==set(gold)
    assert all(gold[n].fields[f].state.value=={"missed":"PRESENT","positive":"PRESENT","absence":"NOT_STATED"}[subset(n,f)]
               for n in PILOT[:4] for f in IDS)
    rows=[]
    calls=[]
    for name in PILOT if scope=="pilot" else names:
        for layer in LAYERS:
            batch=[data_dir/f"{name[:-4]}_{layer}_{arm}.json" for arm in ARMS]
            if scope=="progress" and not all(p.is_file() for p in batch):
                continue
            for arm,path in zip(ARMS,batch):
                row=json.loads(path.read_text())
                if args.hub_revision:
                    assert digest(json.dumps(hub.body(row["messages"]),sort_keys=True))==row["config"]["request_hash"]
                call,items=score(gold[name],layer,arm,row,model,revision)
                calls.append(call)
                rows.extend(items)
    assert len(rows)==7*len(calls)
    stats=summarize(rows)
    complete={(c["document"],c["layer"]) for c in calls if c["parsed"]}
    failed={(c["document"],c["layer"]) for c in calls if not c["parsed"]}
    matched=summarize([r for r in rows if (r["doc"],r["layer"]) in complete-failed])
    stats.extend(dict(x,group="matched") for x in matched if x["group"]=="all")
    out=data_dir if scope=="progress" else out_dir
    save(out/f"{scope}.json",dict(scope=scope,split="dev",calls=calls,fields=rows,stats=stats))
    print(len(calls),"calls",sum(c["valid_json"] for c in calls),"JSON",sum(c["schema"] for c in calls),"schema")
    for x in stats:
        if x["group"] in ("all","missed","positive","absence","remaining_ids") and x["n"]:
            print(*(x[k] for k in ["layer","arm","group","n","sv","joint","gains","losses","na"]))


if __name__=="__main__":
    main()
