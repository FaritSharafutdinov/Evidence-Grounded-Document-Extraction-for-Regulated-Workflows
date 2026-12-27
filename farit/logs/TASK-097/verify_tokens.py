"""Offline cross-check of request sizes from locally pinned chat templates."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path.cwd()))
from transformers import AutoTokenizer
from farit.src.analysis import owner_transfer as big, prompt_ablation as small

for folder,model,n in [("exp23_24_mlx",small,1008),("exp25_mlx",small,408),("exp26_mlx",big,296)]:
    if folder=="exp26_mlx" and "--small" in sys.argv:continue
    tokenizer=AutoTokenizer.from_pretrained(str(model.SNAP),local_files_only=True)
    data=json.loads(Path("farit/results",folder,"rows.json").read_bytes())
    assert data["split"]=="dev" and len(data["rows"])==n
    keys=set()
    cost={}
    for row in data["rows"]:
        key=row["key"]
        assert key not in keys
        keys.add(key)
        o=json.loads(Path("farit/data",folder,key+".json").read_bytes())
        req=o["request"]
        assert req["model"]==model.MODEL and req["revision"]==model.REV
        prompt=tokenizer.apply_chat_template(req["messages"],tokenize=False,add_generation_prompt=True,enable_thinking=False)
        lengths=[len(tokenizer.encode(t,add_special_tokens=False)) for t in (prompt,o["text"])]
        assert lengths==[o["prompt_tokens"],o["completion_tokens"]]
        values=cost.setdefault(row.get("exp",25 if model==small else 26),[0,0,0,0.0])
        for i,k in enumerate([1,*lengths,o["seconds"]]):values[i]+=k
    print(folder,cost)
