"""Re-run the unchanged M1 conversion from saved completions, score independently."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations, textlayer
from sdsbench.evaluator import PASSING, evaluate
from sdsbench.schema import PredictionSet, DocumentPrediction
from farit.src.extraction import methods
from farit.src.analysis.prompt_ablation import DATA,OUT,SNAP,PILOT,ARMS
from transformers import AutoTokenizer
import os

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("scope", nargs="?", choices=("pilot","dev"), default="dev")
scope = parser.parse_args().scope
gold=[d for d in annotations.load_gold(split="dev") if scope=="dev" or d.document in PILOT]
assert len(gold)==(20 if scope=="dev" else 5)
report=json.loads((OUT/(scope+".json")).read_text())
assert report["split"]=="dev"
formats=json.loads((OUT/"formats.json").read_text())
assert formats["P0"]==methods._M1_FORMAT
tok=AutoTokenizer.from_pretrained(os.getenv("FARIT_REPLAY_TOKENIZER",str(SNAP)),local_files_only=True)
records={(r["doc"],r["layer"],r["arm"],r["field"]):r for r in report["fields"]}
assert len(records)==len(report["fields"])==len(gold)*42
calls={(r["document"],r["layer"],r["arm"]):r for r in report["calls"]}
assert len(calls)==len(report["calls"])==len(gold)*6
ids={"chemical_formula","product_cas_number","molecular_weight"}
for layer in ("native","ocr"):
    scores={}
    for arm in ARMS:
        converted=[]
        for d in gold:
            name=d.document
            c=calls[name,layer,arm]
            data=json.loads((DATA/f"{name[:-4]}_{layer}_{arm}.json").read_text())
            texts=textlayer.load(name,layer)
            system,user=methods.llm.build_messages(name,texts,"rows")
            assert data["messages"]==[dict(role="system",content=system+"\n\n"+formats[arm]),dict(role="user",content=user)]
            rendered=tok.apply_chat_template(data["messages"],tokenize=False,enable_thinking=False,add_generation_prompt=True)
            assert hashlib.sha256(rendered.encode()).hexdigest()==c["prompt_hash"]
            assert len(tok.encode(rendered,add_special_tokens=False))==c["input_tokens"]
            raw=data["text"]
            assert hashlib.sha256(raw.encode()).hexdigest()==c["sha256"]
            assert len(tok.encode(raw,add_special_tokens=False))==c["output_tokens"]
            try:
                decoded=json.loads(raw)
                valid=True
            except ValueError:
                decoded=None
                valid=False
            assert c["valid_json"]==valid
            try:
                methods.llm.LlmOutput.model_validate(decoded)
                strict=True
            except ValueError:
                strict=False
            assert strict==c["strict"]
            output=methods.parse_llm_output(raw)
            if output is None:
                pred=DocumentPrediction(document=name,fields={},error="no structured output (M1)")
            else:
                pred,_=methods.llm.to_document_prediction(name,output,texts,"rows")
            assert c["parsed"]==(output is not None)
            converted.append(pred)
        p=PredictionSet(system="EXP-17 check",configuration={"layer":layer,"split":"dev"},documents=converted)
        scores[arm]={}
        for i in evaluate(gold,p).instances:
            r=records[i.document,layer,arm,i.field]
            assert i.axes==r["axes"] and i.joint_correct==r["joint"]
            assert [i.predicted_state.value if i.predicted_state else None,i.predicted_value]==r["answer"]
            assert [i.gold_state.value,i.gold_value]==r["gold"]
            assert r["sv"]==all(i.axes[a] in PASSING for a in ("state","value"))
            scores[arm][i.document,i.field]=i
    for s in report["stats"]:
        if s["layer"]!=layer:continue
        arm=s["arm"]
        select=[]
        for key,i in scores[arm].items():
            doc,f=key
            tags={"all"}
            if all(calls[doc,layer,a]["parsed"] for a in ARMS):
                tags.add("matched")
            if f in ids:
                tags.add("identifiers")
                if scores[arm][doc,"substance_or_mixture"].gold_value=="MIXTURE":tags.add("mixture_ids")
                if doc=="sds_16.pdf":tags.add("positive")
                elif doc in ("sds_04.pdf","sds_13.pdf","sds_06.pdf"):
                    tags.add("missed" if i.gold_value else "absence")
                else:tags.add("remaining_ids")
            else:tags.add("form" if f=="substance_or_mixture" else "other")
            if s["group"] in tags:select.append((scores["P0"][key],i))
        def good(i):
            return i.axes["state"] in PASSING and i.axes["value"] in PASSING
        assert s["n"]==len(select)
        assert s["sv"]==sum(good(i) for _,i in select)
        assert s["joint"]==sum(i.joint_correct for _,i in select)
        assert s["gains"]==sum(good(i) and not good(b) for b,i in select)
        assert s["losses"]==sum(good(b) and not good(i) for b,i in select)
        assert s["changed"]==sum((b.predicted_state,b.predicted_value)!=(i.predicted_state,i.predicted_value) for b,i in select)
        if s["group"] in ("all","missed","positive","absence","remaining_ids","mixture_ids"):
            print(layer,arm,s["group"],len(select),s["sv"],s["joint"],s["gains"],s["losses"])
print("PASS",len(calls),"requests",len(records),"fields. Prompt and response hashes, tokens, strict schema, answers, all axes and paired metrics.")
print("formats",len(calls),*(sum(c[k] for c in calls.values()) for k in ("valid_json","strict","parsed")))
