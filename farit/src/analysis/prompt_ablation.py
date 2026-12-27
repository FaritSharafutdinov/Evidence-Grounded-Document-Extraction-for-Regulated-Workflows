"""EXP-17: dev-only, stand-alone paired M1 requests with local raw archive."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from farit.src.extraction import methods as m, backends

REV = "93760be4f1f69842a46bc13dbdc0f19e291392a3"
MODEL = "mlx-community/Qwen3.5-2B-MLX-4bit"
SNAP = Path.home()/".cache/huggingface/hub/models--mlx-community--Qwen3.5-2B-MLX-4bit/snapshots"/REV
DATA = ROOT/"farit/data/exp17_mlx"
OUT = ROOT/"farit/results/exp17_mlx"
IDS = ("product_cas_number","chemical_formula","molecular_weight")
EXAMPLES = ("00000-00-0","Xy2Z","987.65 g/mol")
PILOT = [f"sds_{i:02}.pdf" for i in (4,13,16,6,1)]
ARMS = ("P0","P1","P2")


def formats():
    original = m._M1_FORMAT
    result = {"P0":original}
    for arm in ("P1","P2"):
        neutral = arm=="P1"
        lines = original.splitlines()
        for i,line in enumerate(lines):
            if line.startswith('  "substance_or_mixture":'):
                lines[i]=line.replace('"MIXTURE"', '"<form>"' if neutral else '"SUBSTANCE"')
            for field,value in zip(IDS,EXAMPLES):
                if not line.startswith(f'  "{field}":'):
                    continue
                cite = {"page":1,"quote":"<verbatim text>"}
                obj = dict(state="<state>",value="<value or null>",derivation="<derivation>",
                           rule="<rule or null>",evidence=cite,premises=[]) if neutral else dict(
                           state="PRESENT",value=value,derivation="DIRECT",rule=None,evidence=cite,premises=[])
                lines[i] = f'  "{field}": '+json.dumps(obj)+","
        result[arm]="\n".join(lines)
    return result


def docs():
    with (ROOT/"data/manifest.csv").open() as f:
        names=[r["document"] for r in csv.DictReader(f) if r["split"]=="dev"]
    assert len(set(names))==len(names)==20 and set(PILOT)<=set(names)
    return PILOT+[x for x in names if x not in PILOT]


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def requests(doc,layer):
    system,user=m.llm.build_messages(doc,m.textlayer.load(doc,layer),"rows")
    return {k:[{"role":"system","content":system+"\n\n"+v},{"role":"user","content":user}]
            for k,v in formats().items()}


def save(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    os.replace(tmp,path)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--pilot",action="store_true")
    args=parser.parse_args()
    names=docs()
    DATA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    save(OUT/"formats.json",formats())
    backend=backends.MlxBackend(str(SNAP))
    backend._ensure_loaded()
    import mlx.core as mx
    mx.random.seed(0)
    for i,doc in enumerate(names[:5] if args.pilot else names):
        for j,layer in enumerate(("native","ocr")):
            prompts=requests(doc,layer)
            shift=(i+j)%3
            for arm in ARMS[shift:]+ARMS[:shift]:
                path=DATA/f"{doc[:-4]}_{layer}_{arm}.json"
                messages=prompts[arm]
                rendered=backend._apply_template(backend._tokenizer,messages)
                config=dict(model=MODEL,revision=REV,split="dev",document=doc,layer=layer,arm=arm,
                            prompt_hash=digest(rendered),limit=3000,temperature=0,thinking=False)
                if path.exists():
                    row=json.loads(path.read_text())
                    assert row["config"]==config and row["messages"]==messages and digest(row["text"])==row["sha256"]
                    continue
                start=time.monotonic()
                print("start",path.name,flush=True)
                gen=backend.generate(messages,max_tokens=3000)
                save(path,dict(config=config,messages=messages,text=gen.text,sha256=digest(gen.text),
                               input_tokens=gen.usage.prompt_tokens,output_tokens=gen.usage.completion_tokens,
                               seconds=round(time.monotonic()-start,3)))
                print("saved",path.name,gen.usage.completion_tokens,round(time.monotonic()-start,1),flush=True)


if __name__=="__main__":
    main()
