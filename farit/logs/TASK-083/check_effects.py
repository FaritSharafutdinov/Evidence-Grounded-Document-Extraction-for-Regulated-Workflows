"""Cross-check raw echo, conflicts with the LOO mode and owner errors."""
from pathlib import Path
import json
import statistics
import sys
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from sdsbench import annotations
from farit.src.analysis.prompt_ablation import DATA,OUT,ARMS,EXAMPLES
from farit.src.analysis.report_ablation import table

gold={d.document:d for d in annotations.load_gold(split="dev")}
report=json.loads((OUT/"dev.json").read_text())
assert report["split"]=="dev" and len(gold)==20
def pair(g):
    return (g.state.value,(g.value or "").strip().lower())

conflict=set()
for name,doc in gold.items():
    for field,v in doc.fields.items():
        modes=statistics.multimode(pair(o.fields[field]) for n,o in gold.items() if n!=name)
        if len(modes)==1 and pair(v)!=modes[0] and v.derivation.value=="EXPLICIT" and v.state.value=="PRESENT":
            conflict.add((name,field))
assert len(conflict)==19
rows=[]
for layer in ("native","ocr"):
    for arm in ARMS:
        cnt=Counter()
        for name,doc in gold.items():
            raw=json.loads((DATA/f"{name[:-4]}_{layer}_{arm}.json").read_text())
            assert raw["config"]["split"]=="dev"
            assert not any(e in raw["messages"][1]["content"] for e in EXAMPLES)
            cnt["echo"]+=any(e in raw["text"] for e in EXAMPLES)
            selected=[x for x in report["fields"] if (x["doc"],x["layer"],x["arm"])==(name,layer,arm)]
            assert len(selected)==7
            cnt["echo_survives"]+=any(x["answer"][1] in EXAMPLES for x in selected)
            for x in selected:
                cnt["retained_fields"]+=x["answer"][1] in EXAMPLES
                cnt["rescued"]+=x["raw"][1] in EXAMPLES and x["answer"][1] not in EXAMPLES and x["sv"]
                if (name,x["field"]) in conflict:
                    cnt["answer"]+=x["sv"]
                    cnt["joint"]+=x["joint"]
                if x["field"]=="product_cas_number" and doc.fields["substance_or_mixture"].value=="MIXTURE":
                    cnt["mixes"]+=1
                    if x["answer"][0]=="PRESENT":
                        cnt["present"]+=1
                        cnt["ingredient"]+=bool(x["answer"][1] and x["answer"][1] in {i.cas_number for i in doc.ingredients.items})
                        cnt["synthetic"]+=x["answer"][1] in EXAMPLES
        assert cnt["mixes"]==14
        rows.append([layer,arm]+[cnt[k] for k in ("answer","joint","echo","echo_survives","retained_fields","rescued","present","ingredient","synthetic")])
print(table(["layer","arm","SV19","joint19","raw echo docs","echo after docs","echo fields after","echo removed with SV","mix CAS","ingredient","synthetic"],rows))

print("\nPaired literal MIXTURE to SUBSTANCE transitions. Incomplete objects excluded per pair.\n")
from farit.src.extraction.methods import extract_json_object
for layer in ("native","ocr"):
    matched=0
    flips=[]
    for name in sorted(gold):
        a,b=[json.loads((DATA/f"{name[:-4]}_{layer}_{arm}.json").read_text()) for arm in ("P0","P2")]
        assert a["messages"][1]==b["messages"][1]
        objects=[extract_json_object(v["text"]) for v in (a,b)]
        if not all(objects):
            continue
        matched+=1
        pair_values=[v["substance_or_mixture"]["value"] for v in objects]
        if pair_values==["MIXTURE","SUBSTANCE"]:
            flips.append((name,gold[name].fields["substance_or_mixture"].value))
    print(layer, len(flips), "of",matched,dict(Counter(str(v) for _,v in flips)),"·",", ".join(n for n,v in flips))

print("SV on conflicts where all three completed objects were parsed.")
for layer in ("native","ocr"):
    failed={c["document"] for c in report["calls"] if c["layer"]==layer and not c["parsed"]}
    subset=[x for x in report["fields"] if x["layer"]==layer and x["doc"] not in failed and (x["doc"],x["field"]) in conflict]
    print(layer,len(subset)//3,[sum(x["sv"] for x in subset if x["arm"]==a) for a in ARMS])
    for arm in ARMS:
        controls=[x for x in report["fields"] if x["layer"]==layer and x["arm"]==arm and x["group"]=="absence"]
        assert len(controls)==4 and not any(x["sv"] for x in controls)
        c=[x for x in report["calls"] if x["arm"]==arm and x["layer"]==layer]
        print(arm,"invalid form",sum(x["invalid_form"] for x in c),"strict",sum(x["strict"] for x in c),"parsed",sum(x["parsed"] for x in c))
