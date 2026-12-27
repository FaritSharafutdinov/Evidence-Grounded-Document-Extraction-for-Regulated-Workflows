"""Non-target fields and raw output quality on the original 70 edits."""
from pathlib import Path
import sys
import json
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from farit.src.analysis.document_edits import old,plan,original,DATA
from farit.src.analysis.report_ablation import table
rows=[]
count=Counter()
for n,l,a,e,msg in plan():
    x=original(n,l,a)
    y=json.loads((DATA/f"{n[:-4]}_{l}_{a}_{e}.json").read_text())
    assert y["messages"]==msg and y["config"]["split"]=="dev"
    pred=[old.m.parse_llm_output(r["text"]) for r in (x,y)]
    assert all(pred)
    as_pair=lambda p,f:(getattr(p,f).state,getattr(p,f).value)
    skip="product_cas_number" if e=="cas" else "molecular_weight"
    diffs=[f for f in old.m.PRODUCT_FIELD_NAMES if f!=skip and as_pair(pred[0],f)!=as_pair(pred[1],f)]
    count[a,e]+=bool(diffs)
    count[a]+=bool(diffs)
    if diffs:
        rows.append([n[:6],l,a,e,", ".join(diffs)])
    try:
        raw=json.loads(y["text"])
        count["json"]+=1
        old.m.llm.LlmOutput.model_validate(raw)
        count["strict"]+=1
    except ValueError:
        pass
    try:
        old.m.llm.LlmOutput.model_validate(old.m.extract_json_object(y["text"]))
    except ValueError as ex:
        count["premises_issue"]+=any(err["loc"][-1]=="premises" for err in ex.errors())
    count["parsed"]+=1
print(count)
print(table(["SDS","Слой","Промпт","Изменение","Другие изменившиеся поля"],rows))
