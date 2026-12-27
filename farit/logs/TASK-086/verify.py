"""Audit EXP-20 against archived inputs, without modifying gold."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import sys
sys.path.insert(0,str(Path.cwd()))
from transformers import AutoTokenizer
import os
from farit.src.analysis import prompt_ablation as old
from farit.src.analysis.document_edits import DATA,OUT,CASES
from farit.src.analysis.controlled_ablation import DATA as marker_dir
from sdsbench import annotations
from sdsbench.extractors import llm
from sdsbench import textlayer

assert set(CASES)<=set(d.document for d in annotations.load_gold(split="dev"))
tokenizer=AutoTokenizer.from_pretrained(os.getenv("FARIT_REPLAY_TOKENIZER",str(old.SNAP)),local_files_only=True)
sha=lambda t:hashlib.sha256(t.encode()).hexdigest()
M="molecular_weight"
C="product_cas_number"
def checked(path):
    r=json.loads(path.read_text())
    c=r["config"]
    assert c["document"] in CASES and c["split"]=="dev" and c["revision"]==old.REV
    assert sha(r["text"])==r["sha256"]
    rendered=tokenizer.apply_chat_template(r["messages"],tokenize=False,enable_thinking=False,add_generation_prompt=True)
    assert c["prompt_hash"]==sha(rendered)
    assert len(tokenizer.encode(rendered,add_special_tokens=False))==r["input_tokens"]
    return r
scores=json.loads((OUT/"scores.json").read_text())
assert scores["synthetic"] and scores["split"]=="dev"
index={}
for s in scores["rows"]:
    name,a,l,e=s["name"],s["arm"],s["layer"],s["edit"]
    assert name in CASES
    ref=checked(old.DATA/f"{name[:-4]}_{l}_{a}.json")
    r=ref if e=="original" else checked(DATA/f"{name[:-4]}_{l}_{a}_{e}.json")
    olduser=ref["messages"][1]["content"]
    text=r["messages"][1]["content"]
    sysmsg,user=llm.build_messages(name,textlayer.load(name,l),"rows")
    assert olduser==user and r["messages"][0]==ref["messages"][0]
    assert r["messages"][0]["content"]==sysmsg+"\n\n"+old.formats()[a]
    assert s["sha256"]==r["sha256"] and s["prompt_hash"]==r["config"]["prompt_hash"]
    m,v,c,x,t,u=CASES[name]
    if e=="value":assert text.replace(v,m)==user and m not in text
    if e in ("position","both"):
        lines=text.replace(v,m).splitlines()
        assert sorted(lines)==sorted(user.splitlines()) and m in lines[3]
    if e=="cas":assert text.replace(x,c)==user and c not in text
    if e=="removed":
        assert m not in text and [line for line in user.splitlines() if m not in line]==text.splitlines()
    if e=="unrelated":assert user.replace(t,u,1)==text
    pages={int(n):p for n,p in re.findall(r"=== PAGE (\d+) ===\n(.*?)(?==== PAGE |\Z)",text,flags=re.S)}
    obj=old.m.parse_llm_output(r["text"])
    for f in (M,C):
        s1=s["fields"][f]
        item=getattr(obj,f,None)
        assert s1["state"]==(item.state if item else None) and s1["value"]==(item.value if item else None)
        target=(v if e in ("value","both") else None if e=="removed" else m) if f==M else (x if e=="cas" else c)
        ok=False
        if item and item.state=="PRESENT" and target and target in text:
            val=(item.value or "").strip()
            ok=val==target if f==C else val in (target,target+" g/mol",target+" g/mole",target+"g/mol",target+"g/mole")
        assert s1["hit"]==ok,(s1,name,e)
        anchor=False
        if ok and item.evidence:
            q=item.evidence.quote
            anchor=target in q and " ".join(q.split()) in " ".join(pages.get(item.evidence.page,"").split())
        assert anchor==s1["anchored"]
    index[name,a,l,e]=s["fields"]
assert len(index)==82
for a in ("P0","P2"):
    for l in ("native","ocr"):
        for b,e,f in [("original","value",M),("position","both",M),("original","cas",C)]:
            pairs=[(index[n,a,l,b][f],index[n,a,l,e][f]) for n in CASES if (n,a,l,e) in index]
            print(a,l,e,len(pairs),"both hit",sum(x["hit"] and y["hit"] for x,y in pairs),
                  "both anchored",sum(x["anchored"] and y["anchored"] for x,y in pairs))
        print("deleted",Counter(index[n,a,l,"removed"][M]["state"] for n in CASES))
        print("unrelated same",sum((index[n,a,l,"original"][M]["state"],index[n,a,l,"original"][M]["value"])==
                                   (index[n,a,l,"unrelated"][M]["state"],index[n,a,l,"unrelated"][M]["value"]) for n in CASES))
print("PASS: base and synthetic variants")
if "--cross" in sys.argv:
    data=json.loads((OUT/"cross.json").read_text())
    assert len(data)==15
    for s in data:
        n,l,a=s["doc"],s["layer"],s["arm"]
        before=checked((old.DATA if a=="P2" else marker_dir)/f"{n[:-4]}_{l}_{a}.json")
        after=checked(DATA/f"{n[:-4]}_{l}_{a}_cas.json")
        assert before["messages"][0]==after["messages"][0]
        assert before["messages"][1]["content"].replace(s["original"],s["synthetic"])==after["messages"][1]["content"]
        for r,k in [(before,"before"),(after,"after")]:
            obj=old.m.parse_llm_output(r["text"])
            assert s[k]["value"]==(obj.product_cas_number.value if obj else None)
            assert s["marker"] in r["messages"][0]["content"] and s["marker"] not in r["messages"][1]["content"]
    print("CAS paired",Counter((s["before"]["category"],s["after"]["category"]) for s in data))
    print("PASS crossed checks")
if "--deletion" in sys.argv:
    data=json.loads((OUT/"deletion.json").read_text())
    assert len(data)==36
    for name in CASES:
        for layer in ("native","ocr"):
            ref=checked(old.DATA/f"{name[:-4]}_{layer}_P2.json")
            for edit in ("original","removed"):
                group=[s for s in data if (s["doc"],s["layer"],s["edit"])==(name,layer,edit)]
                assert len(group)==3
                for s in group:
                    path,=[f/s["reference"] for f in (DATA,old.DATA,marker_dir) if (f/s["reference"]).is_file()]
                    r=checked(path)
                    content=r["messages"][1]["content"]
                    assert r["messages"][0]["content"]==ref["messages"][0]["content"].replace("987.65 g/mol",s["marker"])
                    assert s["marker"] not in content
                    if edit=="original":assert content==ref["messages"][1]["content"]
                    else:assert content.splitlines()==[line for line in ref["messages"][1]["content"].splitlines() if CASES[name][0] not in line]
                    obj=old.m.extract_json_object(r["text"])
                    assert s["literal"]==(s["value"]==s["marker"])
                    if s["literal"]:
                        assert obj["molecular_weight"]["value"]==s["marker"]
                print(name,layer,edit,"marker hits",sum(s["literal"] for s in group))
    print("PASS deletion rotation")
from decimal import Decimal
for arm in ("P0","P2"):
    for layer in ("native","ocr"):
        for edit in ("original","value","position","both","removed","unrelated"):
            subset=[r["fields"][M] for r in scores["rows"] if r["arm"]==arm and r["layer"]==layer and r["edit"]==edit]
            assert len(subset)==3
            if edit=="removed": continue
            hits=sum(x["state"]=="PRESENT" and Decimal(x["value"].split()[0])==Decimal(x["target"]) for x in subset)
            print("numeric",arm,layer,edit,hits)
