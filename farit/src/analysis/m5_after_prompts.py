"""EXP-21. Apply original M5 to frozen MLX outputs and compare routing."""
from pathlib import Path
import sys
import json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis import prompt_ablation as old
from farit.src.analysis.report_ablation import table
from farit.src.extraction.m5_review import apply_m5,route
from sdsbench import annotations
from sdsbench.evaluator import evaluate_instance
from sdsbench.schema import DocumentPrediction

OUT=old.ROOT/"farit/results/exp21_mlx"
DATA=old.ROOT/"farit/data/exp21_mlx"


class Engine:
    name="mlx"
    model=old.MODEL

    def __init__(self,mode):
        self.mode=mode
        self.backend=old.backends.MlxBackend(str(old.SNAP))
        self.keys=set()
        self.history=[]

    def generate(self,messages,json_schema,max_tokens):
        assert json_schema is None and max_tokens==200
        req=dict(model=self.model,revision=old.REV,limit=max_tokens,temperature=0,thinking=False,messages=messages)
        key=old.digest(json.dumps(req,sort_keys=True))
        self.history.append(key)
        self.keys.add(key)
        p=DATA/(key+".json")
        if self.mode=="plan":
            return old.backends.Generation("No",old.backends.Usage())
        if not p.exists():
            if self.mode!="generate":
                raise FileNotFoundError(p)
            gen=self.backend.generate(messages,max_tokens=max_tokens)
            old.save(p,dict(request=req,text=gen.text,sha256=old.digest(gen.text),
                            prompt_tokens=gen.usage.prompt_tokens,completion_tokens=gen.usage.completion_tokens,
                            seconds=gen.usage.latency_s))
        r=json.loads(p.read_text())
        assert req==r["request"] and r["sha256"]==old.digest(r["text"])
        return old.backends.Generation(r["text"],old.backends.Usage(r["prompt_tokens"],r["completion_tokens"],0,True))


def run(mode):
    if mode=="generate":
        import mlx.core as mx
        mx.random.seed(0)
    DATA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    engine=Engine(mode)
    gold={d.document:d for d in annotations.load_gold(split="dev")}
    assert set(gold)==set(old.docs())
    ref=json.loads((old.OUT/"dev.json").read_text())
    assert ref["split"]=="dev"
    frozen={(x["doc"],x["layer"],x["arm"],x["field"]):x for x in ref["fields"]}
    rows=[]
    for arm in ("P2","P1","P0"):
        for layer in ("native","ocr"):
            for name,doc in gold.items():
                previous=json.loads((old.DATA/f"{name[:-4]}_{layer}_{arm}.json").read_text())
                assert previous["config"]["split"]=="dev" and previous["config"]["revision"]==old.REV
                assert previous["messages"]==old.requests(name,layer)[arm]
                output=old.m.parse_llm_output(previous["text"])
                callkeys={}
                if output is not None:
                    base,_=old.m.llm.to_document_prediction(name,output,old.m.textlayer.load(name,layer),"rows")
                    engine.history=[]
                    orig,calls,_=old.m.m5_basic_verifier(name,layer,engine,base)
                    for c,key in zip(calls,engine.history,strict=True):
                        if c.error:raise RuntimeError(c.error)
                        callkeys[c.label]=key
                    decisions=apply_m5(base,orig,[c.to_dict() for c in calls])
                for f,g in doc.fields.items():
                    r=frozen[name,layer,arm,f]
                    decision=decisions[f] if output is not None else route(None,"skipped")
                    assert decision["candidate"]==r["converted"]
                    candidate=orig.fields[f] if output is not None else None
                    score=evaluate_instance(doc,f,g,candidate,layer=layer)
                    rows.append(dict(doc=name,layer=layer,arm=arm,field=f,sv=r["sv"],joint=r["joint"],
                        original_sv=score.conjunction_of(("state","value")),original_joint=score.joint_correct,
                        answer=r["answer"],marker=r["answer"][1] in old.EXAMPLES,
                        request=callkeys.get(f),verdict=decision["verdict"],status=decision["evidence_status"],
                        review=decision["review_required"]))
            print(arm,layer,len(engine.keys),"distinct inputs",flush=True)
    assert len(rows)==840
    print(len(engine.keys),"distinct requests",sum(bool(r["request"]) for r in rows),"verdicts")
    if mode=="plan":return
    old.save(OUT/"fields.json",dict(split="dev",rows=rows))
    stats=[]
    for arm in old.ARMS:
        for l in ("native","ocr"):
            group=[r for r in rows if r["arm"]==arm and r["layer"]==l]
            auto=[r for r in group if not r["review"]]
            markers=[r for r in group if r["marker"]]
            stats.append([l,arm,len(group),sum(r["sv"] for r in group),sum(r["original_sv"] for r in group),
                len(auto),sum(r["sv"] for r in auto),sum(r["joint"] for r in auto),len(markers),
                sum(r["verdict"]=="no" for r in markers),sum(not r["review"] for r in markers),
                sum(r["verdict"]=="skipped" for r in markers)])
    unique=[json.loads((DATA/(key+".json")).read_text()) for key in engine.keys]
    print("seconds",round(sum(x["seconds"] for x in unique),2))
    t=table(["Слой","Промпт","N","M1 SV","Старый M5 SV","Авто","Авто SV","Авто Joint","Маркеры","No","Авто с маркером","Без вызова с маркером"],stats)
    print(t)
    detail=table(["SDS","Слой","Поле","Маркер","Вердикт","Проверка"],[[r["doc"][:6],r["layer"],r["field"],r["answer"][1],r["verdict"],r["status"]] for r in rows if r["marker"]])
    (OUT/"tables.md").write_text("# Проверка M5 после смены примера · MLX 4-bit (dev)\n\n120 запусков M1 из EXP-17, из них 113 с разобранным результатом. Проверяем только семь полей продукта. Маркер учитывается при точном совпадении значения с синтетическим примером P2 после обработки M1. Авто — положительный вердикт с непустой цитатой в симуляции EXP-19. Сбои M1 не считаются отсутствием.\n\n"+t+"\n\n"+detail+"\n")


if __name__=="__main__":
    run(sys.argv[1])
