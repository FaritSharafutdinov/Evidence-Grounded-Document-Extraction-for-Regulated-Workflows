"""Reconstruct EX18 interventions and all comparisons from raw records."""
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from transformers import AutoTokenizer
import os
from farit.src.analysis import prompt_ablation as old
from farit.src.analysis.controlled_ablation import DATA,OUT
from sdsbench import annotations
from sdsbench.evaluator import evaluate, PASSING
from sdsbench.schema import DocumentPrediction,PredictionSet

gold=annotations.load_gold(split="dev")
assert len(gold)==20
tok=AutoTokenizer.from_pretrained(os.getenv("FARIT_REPLAY_TOKENIZER",str(old.SNAP)),local_files_only=True)
sha=lambda t:hashlib.sha256(t.encode()).hexdigest()
markers={"CAS":("product_cas_number","00000-00-0","73918-26-4","58264-37-9"),
         "FORMULA":("chemical_formula","Xy2Z","Xy7Z","Xy5Z"),
         "MASS":("molecular_weight","987.65 g/mol","654.32 g/mol","321.98 g/mol")}
panel={"sds_03.pdf","sds_04.pdf","sds_08.pdf","sds_16.pdf"}
runs={(r["document"],r["layer"],r["arm"]):r for r in json.loads((OUT/"responses.json").read_text())}
rot={(r["document"],r["layer"],r["field"]):r["cells"] for r in json.loads((OUT/"rotation.json").read_text())}
assert len(runs)==316 and len(rot)==56
p0,p2=old.formats()["P0"],old.formats()["P2"]
complete={"native":set(),"ocr":set()}
total=0
for layer in ("native","ocr"):
    counts=Counter()
    for doc in gold:
        name=doc.document
        document=old.m.textlayer.load(name,layer)
        system,user=old.m.llm.build_messages(name,document,"rows")
        arms=["P0","P2","P3","P4","P5","CASB","CASC"]
        if name in panel:arms+=["FORMULAB","FORMULAC","MASSB","MASSC"]
        if name in ("sds_03.pdf","sds_04.pdf"):arms.append("REPEAT")
        raw={}
        for arm in arms:
            rec=runs[name,layer,arm]
            data=old.DATA if arm in ("P0","P2") else DATA
            row=json.loads((data/f"{name[:-4]}_{layer}_{arm}.json").read_text())
            assert row["config"]["split"]=="dev" and row["config"]["revision"]==old.REV
            msg=row["messages"]
            assert msg[1]==dict(role="user",content=user)
            prompt=msg[0]["content"]
            assert prompt.startswith(system+"\n\n")
            example=prompt[len(system)+2:]
            if arm=="P0": assert example==p0
            elif arm=="P4": assert example==p0.replace('"MIXTURE"','"SUBSTANCE"')
            elif arm=="P5": assert example==p0.replace('"NOT_APPLICABLE"','"NOT_STATED"')
            elif arm=="P3":
                schema=json.loads(example.split("\n",1)[1])
                assert set(schema["properties"])==set(old.m.llm.LlmOutput.model_fields)
                assert schema["$defs"]==old.m.llm.LlmOutput.model_json_schema()["$defs"]
            elif arm in ("P2","REPEAT"):assert example==p2
            else:
                field,a,b,c=markers[arm[:-1]]
                assert example==p2.replace(a,b if arm.endswith("B") else c)
                assert rec["input_tokens"]==runs[name,layer,"P2"]["input_tokens"]
            rendered=tok.apply_chat_template(msg,tokenize=False,enable_thinking=False,add_generation_prompt=True)
            assert sha(rendered)==rec["prompt_hash"] and sha(row["text"])==rec["sha256"]
            assert len(tok.encode(rendered,add_special_tokens=False))==rec["input_tokens"]
            try:
                obj,_=json.JSONDecoder().raw_decode(row["text"][row["text"].index("{"):])
            except ValueError:
                obj=None
            raw[arm]=(obj,row["text"])
            assert (obj is not None)==rec["object"]
            try:
                old.m.llm.LlmOutput.model_validate(json.loads(row["text"]))
                strict=True
            except ValueError:
                strict=False
            assert strict==rec["strict"]
            out=old.m.parse_llm_output(row["text"])
            if out is None: pred=DocumentPrediction(document=name,fields={},error="no structured output (M1)")
            else:pred,_=old.m.llm.to_document_prediction(name,out,document,"rows")
            assert (out is not None)==rec["parsed"]
            batch=PredictionSet(system="independent",configuration={"layer":layer,"split":"dev"},documents=[pred])
            for i in evaluate([doc],batch).instances:
                r=rec["fields"][i.field]
                assert r["final"]==[i.predicted_state.value if i.predicted_state else None,i.predicted_value]
                assert r["axes"]==i.axes and r["joint"]==i.joint_correct
                assert r["sv"]==all(i.axes[k] in PASSING for k in ("state","value"))
            if arm=="REPEAT":
                print("repeat",layer,name,sha(row["text"])==runs[name,layer,"P2"]["sha256"])
            if arm not in ("P0","P2"):
                total+=1
        for group,(field,*vals) in markers.items():
            if group!="CAS" and name not in panel:continue
            checks=[]
            for arm,marker,cell in zip(["P2",group+"B",group+"C"],vals,rot[name,layer,field],strict=True):
                obj,text=raw[arm]
                assert all(x not in user for x in vals)
                item=(obj or {}).get(field)
                v=item.get("value") if isinstance(item,dict) else None
                assert cell["own"]==(v==marker) and cell["anywhere"]==(marker in text)
                assert cell["retained"]==(runs[name,layer,arm]["fields"][field]["final"][1]==marker)
                assert cell["wrong_marker"]==[x for x in vals if x!=marker and x in text]
                checks.append((obj is not None,marker in text,v==marker,cell["retained"]))
            if group=="CAS" and all(c[0] for c in checks):
                complete[layer].add(name)
            counts[group,"N"]+=1
            for i,k in enumerate(["object","any","own","retained"]):
                counts[group,k]+=all(c[i] for c in checks)
                counts[group,k+"BC"]+=all(c[i] for c in checks[1:])
    for group in markers:
        print(layer,group,{k:v for (g,k),v in counts.items() if g==group})
    for arm in ("P0","P3","P4","P5"):
        allrows=[runs[d.document,layer,arm] for d in gold]
        matched=[r for r in allrows if all(runs[r["document"],layer,a]["parsed"] for a in ("P0","P3","P4","P5"))]
        for rows in (allrows,matched):
            pairs=[(runs[r["document"],layer,"P0"]["fields"][k],v) for r in rows for k,v in r["fields"].items()]
            print(layer,arm,len(rows),"SV joint gains losses",sum(v["sv"] for _,v in pairs),sum(v["joint"] for _,v in pairs),
                  sum(v["sv"] and not b["sv"] for b,v in pairs),sum(b["sv"] and not v["sv"] for b,v in pairs))
assert total==236
print("PASS: verified all 236 new requests plus 80 references, raw markers, rendered prompts, conversions, field axes.")
print("complete overlap",len(complete["native"] & complete["ocr"]))
