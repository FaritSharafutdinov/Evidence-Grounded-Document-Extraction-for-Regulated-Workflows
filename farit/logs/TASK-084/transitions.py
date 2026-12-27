from pathlib import Path
import json
from collections import Counter
import sys
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.controlled_ablation import old,OUT,LAYERS
from farit.src.analysis.report_ablation import table

runs={(r["document"],r["layer"],r["arm"]):r for r in json.loads((OUT/"responses.json").read_text())}
rows=[]
for layer in LAYERS:
    for arm,fields,target,before in [
        ("P4",["substance_or_mixture"],"SUBSTANCE","MIXTURE"),
        ("P5",old.IDS,"NOT_STATED","NOT_APPLICABLE")]:
        original=[]
        for name in old.docs():
            a,b=[runs[name,layer,k] for k in ("P0",arm)]
            if not (a["object"] and b["object"]): continue
            for f in fields:
                left,right=a["fields"][f],b["fields"][f]
                i=1 if arm=="P4" else 0
                original.append((name,f,left["raw"][i],right["raw"][i],left["gold"][i],left["final"][i],right["final"][i]))
        flips=[x for x in original if x[2:4]==(before,target)]
        rows.append([layer,arm,len(original),sum(x[2]==before for x in original),len(flips),
                     sum(x[4]==target for x in flips),sum(x[4]==before for x in flips),
                     sum(x[5:]==(before,target) for x in flips)])
    p3=[runs[n,layer,"P3"] for n in old.docs()]
    print(layer,"P3 all seven raw fields are strings",sum(all(isinstance(x["raw_item"],str) for x in r["fields"].values()) for r in p3))
    print(layer,"P3 string fields",sum(isinstance(x["raw_item"],str) for r in p3 for x in r["fields"].values()))
    print(layer,"P5 raw NS / final NS",sum(runs[n,layer,"P5"]["fields"][k]["raw"][0]=="NOT_STATED" for n in old.docs() for k in old.IDS),sum(runs[n,layer,"P5"]["fields"][k]["final"][0]=="NOT_STATED" for n in old.docs() for k in old.IDS))
    for f in old.IDS:
        group=[r for r in json.loads((OUT/"rotation.json").read_text()) if r["layer"]==layer and r["field"]==f]
        print(layer,f,"off-diagonal cells",sum(bool(c["wrong_marker"]) for r in group for c in r["cells"]),"in-citation",sum(c["in_citation"] for r in group for c in r["cells"]))
print(table(["Слой","Промпт","Пар полей","Исходная метка P0","Смена по примеру","Новая верна","Старая верна","Смена после обработки"],rows))
print("New generation seconds",sum(r["seconds"] for r in runs.values() if r["arm"] not in ("P0","P2")))
