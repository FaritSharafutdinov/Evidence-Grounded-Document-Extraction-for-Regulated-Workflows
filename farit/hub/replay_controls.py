"""Portable, standard-library IDH request runner. No network unless --run."""
from pathlib import Path
import argparse
import hashlib
import http.client
import json
import re
import sys
import time

MODEL="Qwen/Qwen3.5-2B"
BASE=Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path,payload):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
    tmp.replace(path)


def request(msg,schema):
    return dict(model=MODEL,messages=msg,max_tokens=3000,temperature=0,seed=0,
                chat_template_kwargs={"enable_thinking":False},
                response_format={"type":"json_schema","json_schema":{"name":"output","schema":schema}})


def inspect_bundle():
    files=json.loads((BASE/"checksums.json").read_text())
    for name in ("jobs.json","schema.json","replay_controls.py"):
        if sha((BASE/name).read_bytes())!=files[name]:
            raise ValueError(f"Unexpected digest for {name}")
    manifest=json.loads((BASE/"jobs.json").read_text())
    if manifest["split"]!="dev" or len(manifest["jobs"])!=476:
        raise ValueError("Invalid manifest")
    ids=set()
    for j in manifest["jobs"]:
        if j["document"] not in manifest["dev_documents"] or j["layer"] not in ("native","ocr"):
            raise ValueError("Out-of-scope input")
        if not re.fullmatch(r"[a-zA-Z0-9_-]+",j["key"]) or j["key"] in ids:
            raise ValueError("Invalid job key")
        ids.add(j["key"])
        if j["messages"][1]["content"].splitlines()[0]!="Document: "+j["document"]:
            raise ValueError("Incorrect document")
    return manifest["jobs"],json.loads((BASE/"schema.json").read_text()),files


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--run",action="store_true")
    parser.add_argument("--stage",choices=("pilot","all"),default="pilot")
    parser.add_argument("--revision",help="Actual 40-character snapshot SHA from server launch")
    parser.add_argument("--port",default=8000,type=int)
    args=parser.parse_args()
    jobs,schema,files=inspect_bundle()
    selected=[j for j in jobs if args.stage=="all" or j["pilot"]]
    print("Validated",len(jobs),"dev jobs. Selected",len(selected),flush=True)
    if not args.run:return
    if not re.fullmatch(r"[a-f0-9]{40}",args.revision or ""):
        parser.error("--run requires --revision")
    from importlib.metadata import version
    if version("vllm")!="0.19.1":
        raise RuntimeError("Review the vLLM version against DEC-007")
    out=BASE/"results"/args.revision
    out.mkdir(parents=True,exist_ok=True)
    for i,job in enumerate(selected,1):
        name=job["key"]
        path=out/(name+".json")
        payload=json.dumps(request(job["messages"],schema),ensure_ascii=False).encode()
        key=sha(payload)
        if path.exists():
            prev=json.loads(path.read_text())
            if prev["request_sha256"]!=key or prev["revision"]!=args.revision or prev["bundle"]!=files:
                raise ValueError("Incompatible prior result")
            if prev["response_sha256"]!=sha(json.dumps(prev["response"],sort_keys=True).encode()):
                raise ValueError("Damaged result")
            continue
        conn=http.client.HTTPConnection("127.0.0.1",args.port,timeout=900)
        start=time.monotonic()
        try:
            conn.request("POST","/v1/chat/completions",body=payload,headers={"Content-Type":"application/json"})
            response=conn.getresponse()
            if response.status!=200:
                raise RuntimeError(f"vLLM status {response.status}, no fallback")
            data=json.loads(response.read())
        finally:
            conn.close()
        if data.get("model")!=MODEL:
            raise ValueError("Unexpected served model")
        item=data["choices"][0]
        write(path,dict(key=name,split="dev",revision=args.revision,request_sha256=key,bundle=files,
                        seconds=time.monotonic()-start,response=data,
                        response_sha256=sha(json.dumps(data,sort_keys=True).encode())))
        print(i,name,item.get("finish_reason"),flush=True)


if __name__=="__main__":
    main()
