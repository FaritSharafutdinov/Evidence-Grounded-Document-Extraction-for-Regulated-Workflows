"""Collect exact M1 requests only. No raw answers, gold, API keys or personal notes."""
from pathlib import Path
import json
import shutil
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import prompt_ablation as old
from farit.src.analysis import controlled_ablation as ctrl
from farit.src.analysis import document_edits as edits
from farit.src.analysis import layout_probe as layout
from farit.hub.replay_controls import sha,request

BASE=old.ROOT/"farit/data/idh_controls"
SOURCES={17:old.DATA,18:ctrl.DATA,20:edits.DATA,22:layout.DATA}


def main():
    BASE.mkdir(exist_ok=True)
    docs=old.docs()
    schema=old.m.llm.LlmOutput.model_json_schema()
    old.save(BASE/"schema.json",schema)
    jobs=[]
    for exp,folder in SOURCES.items():
        subset=[]
        for doc in docs:
            for path in sorted(folder.glob(doc[:-4]+"_*.json")):
                raw=json.loads(path.read_text())
                cfg=raw["config"]
                assert cfg["split"]=="dev" and cfg["document"]==doc and cfg["revision"]==old.REV
                msg=raw["messages"]
                assert len(msg)==2 and [m["role"] for m in msg]==["system","user"]
                assert msg[1]["content"].startswith(f"Document: {doc}\n")
                assert set(request(msg,schema)["response_format"]["json_schema"]["schema"]["properties"])==set(old.m.llm.LlmOutput.model_fields)
                subset.append(dict(key=f"exp{exp}_{path.stem}",document=doc,layer=cfg["layer"],arm=cfg["arm"],
                                   pilot=exp==17 and doc in old.PILOT,experiment=exp,
                                   synthetic=exp in (20,22),messages=msg))
        assert len(subset)=={17:120,18:236,20:96,22:24}[exp]
        jobs.extend(subset)
    old.save(BASE/"jobs.json",dict(split="dev",dev_documents=docs,jobs=jobs))
    shutil.copyfile(old.ROOT/"farit/hub/replay_controls.py",BASE/"replay_controls.py")
    shutil.copyfile(old.ROOT/"farit/logs/TASK-088/idh/README.md",BASE/"README.md")
    names=["replay_controls.py","jobs.json","schema.json"]
    old.save(BASE/"checksums.json",{n:sha((BASE/n).read_bytes()) for n in names})
    with zipfile.ZipFile(BASE.with_suffix(".zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for name in names+["checksums.json","README.md"]:
            z.write(BASE/name,"farit/data/idh_controls/"+name)
    print(len(jobs),sum(j["pilot"] for j in jobs),BASE.with_suffix(".zip"))


if __name__=="__main__":
    main()
