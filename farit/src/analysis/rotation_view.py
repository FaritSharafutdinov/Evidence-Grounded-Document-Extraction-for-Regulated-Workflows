"""Generate a local, offline marker audit from EXP-18 rows."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.controlled_ablation import OUT, PREFIX

def build(base=OUT):
    data=json.loads((base/"rotation.json").read_text())
    rows={(r["document"],r["layer"],r["arm"]):r for r in json.loads((base/"responses.json").read_text())}
    assert len(data)==56
    for d in data:
        d["label"]=PREFIX[d["field"]]
        for c,arm in zip(d["cells"],["P2",d["label"]+"B",d["label"]+"C"]):
            ref=rows[d["document"],d["layer"],arm]
            field=ref["fields"][d["field"]]
            c.update(answer=field["final"],gold=field["gold"],joint=field["joint"],parsed=ref["parsed"])
    page=Path(__file__).with_name("rotation_view.html").read_text()
    (base/"index.html").write_text(page.replace("/*DATA*/",json.dumps(data,ensure_ascii=False).replace("<","\\u003c")))

if __name__=="__main__":
    build()
