"""Independent audit of fixed-page row to column edits."""
from collections import Counter
import json
from pathlib import Path
import re
from decimal import Decimal
import sys
sys.path.insert(0,str(Path.cwd()))
from transformers import AutoTokenizer
import os
from farit.src.analysis import prompt_ablation as old
from sdsbench import annotations
from sdsbench.extractors import llm
from sdsbench import textlayer

j=json.loads(Path("farit/results/exp22_mlx/pairs.json").read_text())
assert j["split"]=="dev" and j["synthetic"]
dev={x.document for x in annotations.load_gold(split="dev")}
tok=AutoTokenizer.from_pretrained(os.getenv("FARIT_REPLAY_TOKENIZER",str(old.SNAP)),local_files_only=True)
idx={}
for r in j["rows"]:
    n,l,a,e=(r[k] for k in ("document","layer","arm","edit"))
    assert n in dev and n[:6] in ("sds_04","sds_13","sds_16")
    original=old.DATA/f"{n[:-4]}_{l}_{a}.json" if e=="original" else Path("farit/data/exp20_mlx")/f"{n[:-4]}_{l}_{a}_value.json"
    changed=Path("farit/data/exp22_mlx")/f"{n[:-4]}_{l}_{a}_{e}.json"
    pair=[json.loads(p.read_text()) for p in (original,changed)]
    assert pair[0]["messages"][0]==pair[1]["messages"][0]
    user,other=[v["messages"][1]["content"] for v in pair]
    assert len(user.splitlines())==len(other.splitlines())
    diffs=[i for i,(x,y) in enumerate(zip(user.splitlines(),other.splitlines())) if x!=y]
    assert len(diffs)==2 and diffs[1]==diffs[0]+1
    assert Counter(user.split())==Counter(other.split())
    a1,a2=other.splitlines()[diffs[0]].split("\t")
    b1,b2=other.splitlines()[diffs[1]].split("\t")
    assert a1+" "+b1==user.splitlines()[diffs[0]] and a2+" "+b2==user.splitlines()[diffs[1]]
    for key,v in zip(("rows","columns"),pair):
        assert v["config"]["revision"]==old.REV and v["config"]["split"]=="dev"
        assert old.digest(v["text"])==v["sha256"]
        assert old.digest(tok.apply_chat_template(v["messages"],tokenize=False,enable_thinking=False,add_generation_prompt=True))==v["config"]["prompt_hash"]
        out=old.m.parse_llm_output(v["text"])
        assert r[key]["parsed"]==(out is not None)
        if not out:continue
        y=out.molecular_weight
        numeric=y.state=="PRESENT" and bool(y.value) and Decimal(y.value.split()[0])==Decimal(b2.split()[0])
        assert r[key]["numeric"]==numeric
        assert r[key]["value"]==y.value and r[key]["state"]==y.state
        if r[key]["anchored"]:
            page=v["messages"][1]["content"].split(f"=== PAGE {y.evidence.page} ===")[1].split("=== PAGE")[0]
            assert " ".join(y.evidence.quote.split()) in " ".join(page.split())
    idx[n,l,a,e]=r
assert len(idx)==24
for a in ("P0","P2"):
    for l in ("native","ocr"):
        for layout in ("rows","columns"):
            rows=[r for r in j["rows"] if r["layer"]==l and r["arm"]==a]
            print(a,l,layout,"parsed",sum(x[layout]["parsed"] for x in rows),"numeric",sum(x[layout]["numeric"] for x in rows),"anchored",sum(x[layout]["anchored"] for x in rows))
            for metric in ("numeric","anchored"):
                print(metric,"both",sum(all(idx[n,l,a,e][layout][metric] for e in ("original","value")) for n in old.PILOT[:3]))
print("PASS",len(idx),"fixed-page transpositions")
lengths=Counter()
for n,l,a,e in idx:
    orig=old.DATA/f"{n[:-4]}_{l}_{a}.json" if e=="original" else Path("farit/data/exp20_mlx")/f"{n[:-4]}_{l}_{a}_value.json"
    changed=Path("farit/data/exp22_mlx")/f"{n[:-4]}_{l}_{a}_{e}.json"
    p,q=[json.loads(path.read_text()) for path in (orig,changed)]
    lengths[q["input_tokens"]-p["input_tokens"]]+=1
    if n=="sds_16.pdf" and a=="P2":
        print(l,e,idx[n,l,a,e]["columns"]["evidence"]["quote"])
print("length changes",lengths)
