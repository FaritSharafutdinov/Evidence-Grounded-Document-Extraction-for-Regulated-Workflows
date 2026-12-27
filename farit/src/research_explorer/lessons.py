"""Generate offline walkthroughs from dev rows, without using published totals."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "results"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(ok, label):
    if not ok:
        raise ValueError(f"Расхождение при сборке иллюстраций: {label}")


def retrieval(dev):
    result = []
    for suffix, llm, n in [("", "qwen7b", 125), ("_goldv13", "hub_Qwen_Qwen3.5-2B_v2", 134)]:
        layers = {}
        keys = None
        for layer in ("native", "ocr"):
            methods = {}
            for file, names in [("bm25_baseline"+suffix, ["naive","bm25"]),
                                ("dense_baseline"+suffix, ["dense"]), ("llm_reranker_"+llm, ["llm"])]:
                data = read(RESULTS / (file+".json"))[layer]
                rows = [r for r in data["per_instance"] if r["document"] in dev]
                pairs = {(r["document"],r["field"]) for r in rows}
                if keys is None:
                    keys = pairs
                check(len(rows) == len(pairs) == n and pairs == keys, file)
                for name in names:
                    counts = {}
                    for k in ("1","2","3","5","10"):
                        values = [r[name]["complete"][k] for r in rows]
                        pieces = [r[name]["piece_recall"][k] for r in rows]
                        check(all(0 <= c <= p <= 1 for c,p in zip(values,pieces)), name)
                        counts[k] = [int(sum(values)),round(100*sum(pieces)/n,2)]
                    methods[name] = counts
            layers[layer] = methods
        result.append(dict(n=n,layers=layers))
    return result


def verdicts(dev):
    root = RESULTS.parent / "experiments"
    folder = next(root.glob("EXP-12-*"))
    cases = {r["case_id"]:r for r in read(folder/"cases.json") if r["document"] in dev}
    ref = {r["case_id"]:r for r in read(folder/"reference.json") if r["context_mode"]=="standard"}
    pred = read(folder/"results.json")["predictions"]
    modes = []
    folder14 = next(root.glob("EXP-14-*"))
    for path in [folder14,folder14/"indented"]:
        modes.append({r["case_id"]:r["after"] for r in read(path/"results.json")["rows"]
                      if r["context_mode"]=="standard"})
    check(len(ref)==22 and all(set(m)==set(ref) for m in modes), "EXP-14")
    return [dict(id=i,doc=cases[i]["document"],field=cases[i]["field"],reason=r["reason"],
                 good=r["verdict"]=="SUPPORTED",votes=[m[i]["verdict"] for m in
                 [pred["legacy"],pred["rules"],pred["qwen35_2b"],pred["qwen25_7b"],*modes]])
            for i,r in ref.items()]


def dev_rows(name,dev,key="document",group="rows"):
    data = read(RESULTS/(name+".json"))
    check(data["split"]=="dev" and all(r[key] in dev for r in data[group]), name)
    return data[group]


def lessons(nodes, decisions, history, dev):
    search = retrieval(dev)
    votes = verdicts(dev)
    boxes = dev_rows("bbox_boundary_owner_controls_20261107",dev,group="geometry")
    queue = dev_rows("exp19_m5_review/decisions",dev)
    markers = dev_rows("exp21_mlx/fields",dev,"doc")
    data = {"search":search,"votes":votes,"boxes":[],
            "queue":[[r["layer"],r["review_required"],r["M1"]["sv"],r["M1"]["joint"]] for r in queue],
            "markers":[[r["layer"],r["doc"],r["field"],r["answer"][1],r["verdict"]]
                       for r in markers if r["arm"]=="P2" and r["marker"]]}
    for r in boxes:
        data["boxes"].append({k:r[k] for k in ("document","page","reference_box","neighbor_box",
                                               "reference_text","neighbor_text","box")})
    by_id = {r["node"]:r for r in decisions}
    timeline = []
    reports = sorted(int(p.parent.name.split("-")[1])
                     for p in (RESULTS.parent/"experiments").glob("EXP-*/README.md"))
    for n in reports:
        key = "experiment.tac-smoke" if n==7 else f"experiment.exp{n:02}"
        check(key in nodes and key in by_id, f"{key} отсутствует в карте или в решениях")
        item = nodes[key]
        check(any(key in ch["nodes"] and ch["date"]==item["date"] for ch in history),key)
        timeline.append(dict(number=n,key=key,date=item["date"],title=item["title"],why=by_id[key]["why"],
                             result=item["summary"],limit=item["deep"],source=by_id[key]["source"]))
    data["timeline"] = timeline
    for series,key in zip(search,["experiment.exp05","experiment.retrieval-baselines"]):
        for i,m in enumerate(["naive","bm25","dense","llm"]):
            values = [str(series["layers"][l][m]["3"][0])+"/"+str(series["n"]) for l in ("native","ocr")]
            check(nodes[key]["table"]["rows"][i][1:]==values,key)
    for i,layer in enumerate(("native","ocr")):
        rows = [r for r in queue if r["layer"]==layer]
        auto = [r for r in rows if not r["review_required"]]
        held = [r for r in rows if r["review_required"]]
        counts = [len(auto),sum(r["M1"]["sv"] for r in auto),sum(r["M1"]["joint"] for r in auto),
                  len(held),sum(r["M1"]["sv"] for r in held)]
        check(len(rows)==140 and counts==list(map(int,nodes["experiment.exp19"]["table"]["rows"][i][1:])), "EXP-19")
        calls = [r[-1] for r in data["markers"] if r[0]==layer]
        counts = [len(calls),calls.count("no"),calls.count("yes"),calls.count("skipped")]
        check(counts==list(map(int,nodes["experiment.exp21"]["table"]["rows"][i][1:])), "EXP-21")
    template = (HERE/"lessons.html").read_text(encoding="utf-8")
    for page,parts in {"journey":["timeline"],"retrieval":["search"],"geometry":["boxes"],
                       "verdicts":["votes"],"review":["queue","markers"]}.items():
        payload = json.dumps({k:data[k] for k in parts},ensure_ascii=False).replace("<","\\u003c")
        yield RESULTS/("explorer_"+page+".html"),template.replace("__PAGE__",page).replace("__DATA__",payload)
    # Render the same field-level inputs as M5, without importing the inference backend.
    import ast
    tree = ast.parse((HERE.parent/"extraction/methods.py").read_text())
    prompt = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                  and any(getattr(t,"id",None)=="_M5_SYSTEM" for t in n.targets))
    samples = []
    for r in queue:
        c = r["candidate"]
        spans = (c["premises"] if c["derivation"]=="DERIVED" else
                 [c["evidence"]] if c["evidence"] else []) if c else []
        check(bool(c and c["state"]!="NOT_STATED" and spans)==(r["verdict"]!="skipped"),"M5 call")
        evidence = "\n".join(f'- page {s["page"]}: {json.dumps(s["text"],ensure_ascii=False)}' for s in spans)
        query = None if r["verdict"]=="skipped" else (
            prompt.replace("__FIELD__",r["field"]).replace("__STATE__",c["state"])
            .replace("__VALUE__",c["value"] if c["value"] is not None else "null")
            .replace("__EVIDENCE__",evidence))
        samples.append(dict(**r,query=query))
    payload=json.dumps(samples,ensure_ascii=False).replace("<","\\u003c")
    yield RESULTS/"explorer_m5.html",(HERE/"m5.html").read_text().replace("__ROWS__",payload)
    if 'experiment.exp26' in nodes:
        yield RESULTS/"explorer_probes.html",probe_page(dev)


def probe_page(dev):
    def records(path):
        data=read(RESULTS/path)
        check(data["split"]=="dev",path)
        return data["rows"]
    rows=records("exp23_24_mlx/rows.json")
    real=records("exp23_24_mlx/real.json")
    swap=records("exp25_mlx/rows.json")
    transfer=records("exp26_mlx/rows.json")
    check(all(r["doc"] in dev for r in rows+real),"probe documents")
    names=[r for r in rows if r["exp"]==23]
    cas=[r for r in rows if r["exp"]==24]
    check(all(r["donor"] in dev and all(set(ds)<=dev for ds in r["pages"].values()) for r in names),"name donors")
    check((len(names),len(cas),len(swap),len(real),len(transfer))==(800,208,408,38,296),"probe counts")
    larger={r["reference"]:r["yes"] for r in transfer}
    check(len(larger)==len(transfer),"duplicate transfer references")
    for r in cas+swap:
        if r["key"] in larger:r["large"]=larger.pop(r["key"])
    check(not larger and all("large" in r for r in cas),"unmatched pairs")
    for r in rows+swap:r.pop("key")
    ordinary=records("exp23_24_mlx/name_replay.json")
    check(len(ordinary)==226 and all(x["doc"] in dev for x in ordinary),"name replay")
    orders=records("exp27_orders/orders.json")
    check(all(r["doc"] in dev for r in orders),"order candidates")
    data=dict(names=names,cas=cas,swap=swap,real=real,ordinary=ordinary,clips=probe_clips(dev),orders=orders)
    return (HERE/"probes.html").read_text().replace("__DATA__",json.dumps(data,ensure_ascii=False).replace("<","\\u003c"))


def probe_clips(dev):
    """Render selected dev PDF regions directly at source coordinates."""
    import base64
    import pymupdf
    clips={}
    for n,p,top,bottom,needle in [
        (2,1,72,155,'Lithium ion rechargeable'),(2,3,179,231,'Lithium ion rechargeable'),
        (8,1,440,528,'BASF plc'),(8,4,270,391,'1417782-03-6'),
        (17,1,112,149,'5110060'),(12,1,620,718,'231-545-4'),(20,1,506,559,'203-234-3')]:
        name=f'sds_{n:02}.pdf'
        check(name in dev,name)
        with pymupdf.open(RESULTS.parents[1]/'documents'/name) as pdf:
            page=pdf[p-1]
            rect=pymupdf.Rect(25,top,570,bottom)
            check(any(rect.intersects(box) for box in page.search_for(needle)),needle)
            png=page.get_pixmap(matrix=pymupdf.Matrix(2.1,2.1),clip=rect).tobytes("png")
        clips[f'{n}-{p}']="data:image/png;base64,"+base64.b64encode(png).decode()
    return clips
