"""Validate the knowledge model and build a local, self-contained viewer."""

import argparse
import base64
import csv
import hashlib
import json
import os
import re
import sys
import tokenize
from pathlib import Path
from urllib.parse import quote
from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer
import bleach
import pymupdf
import library
import lessons
import feed
import research_state
import tempfile
import fcntl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KNOWLEDGE = HERE / "knowledge"
OUTPUT = ROOT / "farit/results/research_explorer.html"
LOCK = KNOWLEDGE / "source_hashes.json"
ID = re.compile(r"[a-z][a-z0-9.-]*\Z")
KINDS = {"paper", "project", "area", "question", "hypothesis", "concept", "dataset",
         "experiment", "method", "model", "observation", "interpretation", "conclusion", "decision", "case"}
STATES = {"current", "historical", "open", "observed", "diagnostic", "approved", "planned"}
LINKS = {"thematic", "motivates", "revises", "consumes", "tests", "refines", "supports", "limits",
         "illustrates", "depends", "contradicts", "produces"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def indexed(rows):
    result = {}
    for row in rows:
        key = row["id"]
        require(ID.fullmatch(key) and key not in result, f"Некорректный или повторный ID: {key}")
        result[key] = row
    return result


def readable_markdown(path):
    renderer = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = renderer.parse(path.read_text(encoding="utf-8"))
    headings = []
    used = {}
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        title = tokens[index + 1].content
        anchor = re.sub(r"[^\w\s-]", "", title.lower()).strip().replace(" ", "-")
        count = used.get(anchor, 0)
        used[anchor] = count + 1
        anchor += f"-{count}" if count else ""
        token.attrSet("id", anchor)
        headings.append({"title": title, "anchor": anchor, "level": int(token.tag[1])})
    html = renderer.renderer.render(tokens, renderer.options, {})
    tags = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "a", "img", "em", "strong",
            "ul", "ol", "li", "blockquote", "pre", "code", "table", "thead", "tbody",
            "tr", "th", "td", "hr", "br", "s", "del"}
    safe = bleach.clean(html, tags=tags, attributes={
        "a": ["href", "title"], "img": ["src", "alt", "title"],
        "h1": ["id"], "h2": ["id"], "h3": ["id"], "h4": ["id"],
        "h5": ["id"], "h6": ["id"], "code": ["class"], "ol": ["start"]},
        protocols={"http", "https", "mailto"}, strip=True)
    return {"html": safe, "headings": headings}


def readable_pdf_page(path, number):
    with pymupdf.open(path) as pdf:
        require(1 <= number <= len(pdf), f"Страница PDF вне диапазона: {path.name}, {number}")
        pixmap = pdf[number - 1].get_pixmap(matrix=pymupdf.Matrix(1.45, 1.45), alpha=False)
        image = "data:image/png;base64," + base64.b64encode(pixmap.tobytes("png")).decode()
    return {"number": number, "image": image}


def readable_python(path):
    with tokenize.open(path) as handle:
        code = handle.read()
    # Pygments escapes source characters and balances spans on every rendered line.
    rendered = highlight(code, PythonLexer(stripnl=False, ensurenl=False),
                         HtmlFormatter(nowrap=True, classprefix="syntax-"))
    return {"language": "Python", "text": code, "lines": rendered.split("\n")[:-1]}


def build_intro(sources, dev):
    document = "sds_04.pdf"
    require(document in dev, "Введение требует dev-документ")
    prediction = json.loads(sources["mass-pred"]["preview"])
    proof = prediction["evidence"]
    with pymupdf.open(ROOT / "documents" / document) as pdf:
        page = pdf[proof["page"] - 1]
        # Show the surrounding property table. The coloured outline is an explanatory overlay.
        bounds = page.rect
        section_top = min(rect.y0 for rect in page.search_for("9. PHYSICAL AND CHEMICAL PROPERTIES")) - 8
        section_bottom = max(rect.y1 for rect in page.search_for("SPECIFIC GRAVITY")) + 5
        clip = pymupdf.Rect(0, section_top, bounds.width, section_bottom)
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), clip=clip, alpha=False)
        image = "data:image/png;base64," + base64.b64encode(pixmap.tobytes("png")).decode()
        box = proof["bbox"]
        highlight = [
            (box[0] * bounds.width - clip.x0) / clip.width,
            (box[1] * bounds.height - clip.y0) / clip.height,
            (box[2] - box[0]) * bounds.width / clip.width,
            (box[3] - box[1]) * bounds.height / clip.height,
        ]
    ocr = load(ROOT / "data/ocr/sds_04.json")["pages"][proof["page"] - 1]
    words = [word for word in ocr["words"]
             if .61 <= word["bbox"][1] / ocr["image_height"] <= .74]
    # Retain recorded OCR tokens and their order. The line wrap is a reading aid.
    rows = []
    current = []
    last_y = None
    for word in words:
        y = word["bbox"][1]
        if last_y is not None and abs(y - last_y) > 15:
            rows.append(" ".join(current))
            current = []
        current.append(word["text"])
        last_y = y
    if current:
        rows.append(" ".join(current))
    return {"document": document, "page": proof["page"], "image": image,
            "highlight": highlight, "ocrExcerpt": "\n".join(rows)}


def validate_model(nodes, links, scenarios, sources, home, history, trails):
    def check_sources(ids):
        require(bool(ids) and set(ids) <= sources.keys(), f"Недоступные ключи источников: {ids}")

    require(nodes["project"]["type"] == "project" and "parent" not in nodes["project"],
            "Корневой узел должен быть проектом")
    for key, node in nodes.items():
        require(node["type"] in KINDS and node["status"] in STATES, f"Тип или состояние: {key}")
        require(all(isinstance(node[field], str) and node[field].strip()
                    for field in ("title", "summary", "technical", "deep")), f"Пустое пояснение: {key}")
        check_sources(node["sources"])
        for note in node.get("notes", []):
            require(note["title"].strip() and note["text"].strip(), f"Пустая заметка: {key}")
            check_sources(note["sources"])
        if "table" in node:
            table = node["table"]
            require(table["title"].strip() and table["scope"].strip() and table["columns"] and table["rows"]
                    and all(len(row) == len(table["columns"]) for row in table["rows"]),
                    f"Некорректная таблица: {key}")
            check_sources(table["sources"])
        if "scoredExample" in node:
            example = node["scoredExample"]
            check_sources([example["score"], example["gold"],
                           *(example[key] for key in ("prediction", "recheck") if key in example)])
        seen = {key}
        while key != "project":
            key = nodes[key]["parent"]
            require(key in nodes and key not in seen, f"Цикл или отсутствующий родитель: {key}")
            seen.add(key)
    for edge in links.values():
        require(edge["from"] in nodes and edge["to"] in nodes and edge["type"] in LINKS,
                f"Некорректная связь: {edge['id']}")
        check_sources(edge["sources"])
    for scenario in scenarios.values():
        require(scenario["node"] in nodes and scenario["steps"], f"Некорректный сценарий: {scenario['id']}")
        for step in scenario["steps"]:
            require(step["node"] in nodes, f"Некорректный шаг: {step['node']}")
            if "sources" in step:
                check_sources(step["sources"])
        for variant in indexed(scenario.get("variants", [])).values():
            check_sources(variant["sources"])
    for item in home:
        require(item["node"] in nodes, f"Некорректная ссылка на старте: {item['node']}")
        require(item.get("details") and all(text.strip() for text in item["details"]),
                f"Пустая сводка на старте: {item['title']}")
        check_sources(item["sources"])
    chapters = indexed(history)
    for chapter in chapters.values():
        require(set(chapter["nodes"]) <= nodes.keys(), f"Неизвестный узел истории: {chapter['id']}")
        check_sources(chapter["sources"])
    for trail in trails.values():
        steps = trail["steps"]
        require(len(steps) >= 2 and "link" not in steps[0] and trail["chapters"]
                and set(trail["chapters"]) <= chapters.keys(), f"Некорректный маршрут: {trail['id']}")
        order = [step["node"] for step in steps]
        require(len(set(order)) == len(order) and set(order) <= nodes.keys(),
                f"Некорректные узлы маршрута: {trail['id']}")
        for origin, step in zip(order, steps[1:]):
            edge = links.get(step["link"], {})
            require({edge.get("from"), edge.get("to")} == {origin, step["node"]},
                    f"Разрыв маршрута: {trail['id']} / {step['link']}")


def build_corpus(manifest):
    snapshot = ROOT / "farit/results/sds_accepted_review_20261107/snapshot"
    gold_path = snapshot / "gold_dev_v1.3.json"
    if not gold_path.is_file():
        return None
    gold = {row["document"]: row for row in load(gold_path)["documents"]}
    require(set(gold) == set(manifest) and all(row["split"] == "dev" for row in gold.values()),
            "Каталог SDS требует замороженный dev gold")
    corpus = {}
    for document, row in manifest.items():
        stem = Path(document).stem
        def local_link(path):
            return quote(os.path.relpath(path, OUTPUT.parent)) if path.is_file() else None
        corpus[document] = {
            "supplier": row["supplier"], "template": row["template_family"], "pages": int(row["pages"]),
            "regime": row["regime"], "scan": row["scan"] == "yes",
            "pdf": local_link(ROOT / "documents" / document),
            "ocr": local_link(ROOT / "data/ocr" / f"{stem}.json"),
            "gold": gold[document],
        }
    return corpus


def read_source(key, source, dev, case_documents):
    rel = Path(source["path"])
    path = (ROOT / rel).resolve()
    require(not rel.is_absolute() and ".." not in rel.parts and path.is_relative_to(ROOT),
            f"Некорректный путь источника: {key}")
    document = source.get("document")
    if "caseId" in source:
        document = case_documents[source["caseId"]]
    if rel.parts[0] == "documents":
        require(document == rel.name and len(rel.parts) == 2 and rel.suffix == ".pdf",
                f"Нужен явно указанный dev PDF: {key}")
    elif rel.parts[:3] == ("farit", "data", "predictions"):
        require(document in dev and len(rel.parts) == 4
                and re.fullmatch(r"s4_M[1-6]_(?:native|ocr)\.json", rel.name),
                f"Нужна запись dev из канонического S4: {key}")
    elif rel.parts[:2] == ("data", "ocr"):
        require(document in dev and rel.name == Path(document).stem + ".json" and len(rel.parts) == 3,
                f"Нужен явно указанный dev OCR: {key}")
    else:
        require(str(rel) in {"sdsbench/schema.py", "sdsbench/evaluator.py", "sdsbench/ontology.py",
                            "sdsbench/matching.py", "sdsbench/textlayer.py", "sdsbench/derivation.py", "README.md",
                            "farit/src/analysis/build_s5_review_figures.py", "farit/src/extraction/methods.py", "farit/src/extraction/m5_review.py", "sdsbench/extractors/rules.py"}
                or (rel.parts[0] == "farit" and rel.parts[1] in
                {"experiments", "logs", "results", "decisions", "steering", "PROGRESS.md", "SPRINT.md", "PACKAGE.md"}),
                f"Источник вне списка разрешённых зон: {key}")
    require(document is None or document in dev, f"Источник вне dev: {key}")
    if not path.is_file():
        return None, None, False
    raw = path.read_bytes()
    preview = None
    selection_missing = False
    if path.suffix == ".json":
        data = json.loads(raw)
        if isinstance(data, dict):
            split = data.get("split") or data.get("configuration", {}).get("split")
            if split:
                require(split == "dev", f"Неподдерживаемый split: {key}")
            for name in ("documents", "targets", "rows", "saved"):
                records = data.get(name)
                if isinstance(records, list):
                    require(all(not isinstance(row, dict) or "document" not in row or row["document"] in dev
                                for row in records), f"В источнике есть документ вне dev: {key}")
        try:
            for component in source.get("select", []):
                data = data[component]
            if "record" in source:
                condition = source["record"]
                data = next(row for row in data if all(row.get(k) == v for k, v in condition.items()))
            for component in source.get("afterRecord", []):
                data = data[component]
            preview = data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False)
            if len(preview) > 30_000:
                preview = None
        except (KeyError, IndexError, StopIteration, TypeError):
            selection_missing = True
    return hashlib.sha256(raw).hexdigest(), preview, selection_missing


def audit_records(sources, dev):
    """Only publish joined records from the registered dev snapshots."""
    audit = {}
    for exp in ("exp09", "exp11", "exp12"):
        ids = (["bbox-data", "mass-pred"] if exp == "exp09" else
               [f"{exp}-{kind}" for kind in ("inputs", "reference", "results")])
        entry = audit["experiment." + exp] = {"sources": ids, "rows": []}
        if any(sources[key]["status"] != "verified" for key in ids):
            continue
        data = [load(ROOT / sources[key]["path"]) for key in ids]
        if exp == "exp09":
            scores, saved = data
            require(scores["split"] == saved["configuration"]["split"] == "dev", "Нужны dev-снимки")
            fields = {d["document"]: d["fields"] for d in saved["documents"] if d["document"] in dev}
            for row in scores["rows"]:
                doc, field = row["document"], row["field"]
                require(doc in dev and field in fields[doc], "Неизвестный ответ EXP‑09")
                entry["rows"].append(dict(row, key=doc + "/" + field, prediction=fields[doc][field]))
        else:
            cases, references, results = data
            refs = {item["case_id"]: item for item in references}
            require(len(refs) == len(references) == len(cases), "Разошлись входы и решения")
            entry["cost"] = results["cost"]
            for case in cases:
                key = case["case_id"]
                require(case["document"] in dev, "Случай вне dev")
                verdicts = {m: rows[key] for m, rows in results["predictions"].items()}
                entry["rows"].append(dict(case, key=key, reference=refs[key], verdicts=verdicts))
        require(len({r["key"] for r in entry["rows"]}) == len(entry["rows"]), "Повтор записи")
    return audit


def build(args):
    project = load(KNOWLEDGE / "project.json")
    require(all(ID.fullmatch(name) for name in project["sections"]), "Некорректный файл направления")
    sections = [project, *(load(KNOWLEDGE / f"{name}.json") for name in project["sections"])]
    nodes = indexed(row for section in sections for row in section["nodes"])
    links = indexed(row for section in sections for row in section["links"])
    sources = load(KNOWLEDGE / "sources.json")
    scenarios = indexed(load(KNOWLEDGE / "scenarios.json"))
    history = load(KNOWLEDGE / "history.json")
    trails = indexed(load(KNOWLEDGE / "trails.json"))
    home = sections[0]["home"]
    validate_model(nodes, links, scenarios, sources, home, history, trails)
    decisions = load(KNOWLEDGE / "decisions.json")
    omissions = []
    registered = {source["path"] for source in sources.values()}
    for report in sorted((ROOT / "farit/experiments").glob("EXP-*/README.md")):
        # The old EXP-05 report combines splits. Its dev-only reconstruction is in retrieval-baselines.
        if report.parent.name == "EXP-05-llm-reranker":
            continue
        if str(report.relative_to(ROOT)) not in registered:
            omissions.append(f"Отчёт ещё не связан с картой: {report.parent.name}")
    seen = set()
    for step in decisions:
        key = step["node"]
        require(key in nodes and key not in seen and step["source"] in sources, f"Неверная запись решения {key}")
        require(step["parent"] in seen if key != "project" else step["parent"] is None,
                f"Родитель решения должен быть указан раньше: {key}")
        seen.add(key)
    for key, node in nodes.items():
        if node["type"] == "experiment" and key not in seen:
            omissions.append(f"Для эксперимента нет разбора в дереве решений: {key}")
    for message in omissions:
        print(message, file=sys.stderr)

    with (ROOT / "data/manifest.csv").open(newline="", encoding="utf-8") as handle:
        manifest = {row["document"]: row for row in csv.DictReader(handle) if row["split"] == "dev"}
    dev = set(manifest)
    case_path = ROOT / "farit/experiments/EXP-12-frozen-verifier-transfer/cases.json"
    cases = load(case_path) if case_path.is_file() else []
    case_documents = {case["case_id"]: case["document"] for case in cases}
    require(set(case_documents.values()) <= dev, "Кейс EXP‑12 вне dev")
    expected = load(LOCK) if LOCK.is_file() else {}
    require(set(args.accept_source) <= sources.keys(), "Неизвестный источник для сверки")
    problems = []
    accepted_paths = {sources[key]["path"] for key in args.accept_source}
    for key, source in sources.items():
        if "caseId" in source and source["caseId"] not in case_documents:
            digest, preview, selection_missing = None, None, False
        else:
            digest, preview, selection_missing = read_source(key, source, dev, case_documents)
        if digest and not selection_missing and (source["path"] in accepted_paths or (args.pin_new and key not in expected)):
            expected[key] = digest
        status = ("missing" if digest is None else "selection_missing" if selection_missing
                  else "unreviewed" if key not in expected
                  else "changed" if expected[key] != digest else "verified")
        if status != "verified":
            problems.append((key, status))
        source["status"] = status
        source["href"] = quote(os.path.relpath(ROOT / source["path"], OUTPUT.parent))
        if source.get("anchor"):
            source["href"] += "#" + source["anchor"]
        if preview is not None:
            source["preview"] = preview
        if source["path"].endswith(".md") and digest:
            source["reading"] = readable_markdown(ROOT / source["path"])
        if source["path"].endswith(".py") and digest:
            source["code"] = readable_python(ROOT / source["path"])
        page = re.fullmatch(r"page=([1-9][0-9]*)", source.get("anchor", ""))
        if digest and source["path"].startswith("documents/") and page:
            source["pageImage"] = readable_pdf_page(ROOT / source["path"], int(page[1]))
    if args.pin_new or args.accept_source:
        LOCK.write_text(json.dumps({key: expected[key] for key in sources if key in expected},
                                   indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.sync_library and (problems or omissions):
        raise ValueError(f"Проверьте источники перед обновлением: {problems + omissions}")
    sync = args.sync_library or (not args.check and not args.offline and
                                 not args.pin_new and not args.accept_source and not problems and not omissions)
    papers, pending = library.update(sync)
    library.attach(papers, nodes, links, sources)
    updates, waiting = feed.attach(nodes,links,sources,history,expected,readable_markdown)
    pending.extend(waiting)
    for problem in waiting:
        print(problem, file=sys.stderr)
    validate_model(nodes, links, scenarios, sources, home, history, trails)
    if args.sync_library and pending:
        raise ValueError(f"Проверьте источники перед публикацией: {problems + omissions + pending}")
    catalog = {
        "research": research_state.snapshot(nodes), "papers": papers, "updates": updates,
        "audit": audit_records(sources, dev),
        "issues": omissions + pending,
        "revisions": {key: expected.get(key) if item["status"]!="external" else library.digest(json.dumps(papers[key[6:]],sort_keys=True))
                      for key,item in sources.items()},
        "updated": sections[0]["updated"], "home": home, "nodes": nodes,
        "links": links, "sources": sources, "scenarios": scenarios,
        "history": history, "trails": trails, "decisions": decisions, "corpus": build_corpus(manifest),
        "introduction": build_intro(sources, dev),
    }
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = (HERE / "index.html").read_text(encoding="utf-8")
    stylesheets = ("style.css", "guide_style.css", "intro_style.css", "source_compare.css", "decisions.css", "desk.css", "research.css")
    styles = "\n".join((HERE / name).read_text(encoding="utf-8") for name in stylesheets)
    html = template.replace("/* STYLES */", styles)
    html = html.replace("/* NETWORK */", (HERE / "network.js").read_text(encoding="utf-8"))
    html = html.replace("/* GUIDE */", (HERE / "guide.js").read_text(encoding="utf-8"))
    html = html.replace("/* READING */", (HERE / "reading.js").read_text(encoding="utf-8"))
    html = html.replace("/* APP */", (HERE / "research.js").read_text(encoding="utf-8") + "\n" + (HERE / "desk.js").read_text(encoding="utf-8") +
                        "\n" + (HERE / "decisions.js").read_text(encoding="utf-8") +
                        "\n" + (HERE / "app.js").read_text(encoding="utf-8"))
    html = html.replace("<!-- KNOWLEDGE -->", payload)
    extra_pages = list(lessons.lessons(nodes, decisions, history, dev))
    if not args.check:
        with tempfile.NamedTemporaryFile(mode="w", dir=OUTPUT.parent, delete=False, encoding="utf-8") as temp:
            temp.write(html)
        os.replace(temp.name, OUTPUT)
    stale_build = args.check and (not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != html)
    for target, content in extra_pages:
        if not target.is_file() or target.read_text(encoding="utf-8") != content:
            if args.check:
                stale_build = True
                print(f"Требуется пересборка {target.name}", file=sys.stderr)
            else:
                with tempfile.NamedTemporaryFile(mode="w", dir=target.parent, delete=False, encoding="utf-8") as temp:
                    temp.write(content)
                os.replace(temp.name, target)
    for key, state in problems:
        print(f"{key}: " + {"missing": "источник отсутствует", "selection_missing": "запись в источнике отсутствует",
                            "unreviewed": "источник не сверен",
                            "changed": "источник изменился"}[state], file=sys.stderr)
    if stale_build:
        print("Локальная страница требует пересборки.", file=sys.stderr)
    print(f"Сущности: {len(nodes)} · связи: {len(links)} · источники: {len(sources)}")
    if not args.check:
        print(OUTPUT)
    return int(args.check and (stale_build or bool(problems) or bool(omissions) or bool(pending)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Сборка локальной карты исследования")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Собрать локально без запросов к OpenCode")
    mode.add_argument("--sync-library", action="store_true", help="Классифицировать публичные публикации через OpenCode Free")
    mode.add_argument("--check", action="store_true", help="Проверить источники и готовую страницу")
    mode.add_argument("--pin-new", action="store_true", help="Зафиксировать новые сверенные источники")
    mode.add_argument("--accept-source", action="append", default=[], metavar="ID",
                      help="Принять проверенное изменение указанного источника")
    args = parser.parse_args()
    with (HERE / "build.py").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raise SystemExit(build(args))
