"""EXP-17 optional IDH reproduction. Use only with a local, pinned vLLM server."""
from pathlib import Path
import argparse
import importlib.metadata
import json
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from farit.src.analysis.prompt_ablation import ROOT, PILOT, ARMS, docs, formats, requests, save, digest, m, backends

MODEL="Qwen/Qwen3.5-2B"
DATA=ROOT/"farit/data/exp17_bf16"
OUT=ROOT/"farit/results/exp17_bf16"


def body(messages):
    return dict(model=MODEL,messages=messages,temperature=0,seed=0,max_tokens=3000,
                chat_template_kwargs={"enable_thinking":False},
                response_format={"type":"json_schema","json_schema":{
                    "name":"output","schema":m.llm.LlmOutput.model_json_schema()}})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",default=8000,type=int)
    parser.add_argument("--pilot",action="store_true")
    parser.add_argument("--revision",required=True,help="Exact model commit used by the local server")
    args=parser.parse_args()
    import re
    if not re.fullmatch("[a-f0-9]{40}",args.revision):
        parser.error("Provide the model snapshot commit")
    backend=backends.OpenAiBackend(MODEL,f"http://127.0.0.1:{args.port}")
    OUT.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    save(OUT/"formats.json",formats())
    names=docs()
    for i,doc in enumerate(names[:5] if args.pilot else names):
        for j,layer in enumerate(("native","ocr")):
            prompts=requests(doc,layer)
            shift=(i+j)%3
            for arm in ARMS[shift:]+ARMS[:shift]:
                path=DATA/f"{doc[:-4]}_{layer}_{arm}.json"
                messages=prompts[arm]
                request=body(messages)
                config=dict(model=MODEL,revision=args.revision,split="dev",document=doc,layer=layer,arm=arm,
                            request_hash=digest(json.dumps(request,sort_keys=True)),limit=3000,temperature=0,
                            thinking=False,vllm=importlib.metadata.version("vllm"))
                if path.exists():
                    row=json.loads(path.read_text())
                    assert row["config"]==config and digest(row["text"])==row["sha256"]
                    continue
                start=time.monotonic()
                # No unconstrained fallback for HTTP 400 / 422.
                response=backend._post(request)
                choice=response["choices"][0]
                text=choice["message"]["content"]
                save(path,dict(config=config,messages=messages,text=text,sha256=digest(text),
                               input_tokens=response["usage"]["prompt_tokens"],
                               output_tokens=response["usage"]["completion_tokens"],
                               finish=choice["finish_reason"],seconds=round(time.monotonic()-start,3)))
                print(path.name,choice["finish_reason"],flush=True)


if __name__=="__main__":
    main()
