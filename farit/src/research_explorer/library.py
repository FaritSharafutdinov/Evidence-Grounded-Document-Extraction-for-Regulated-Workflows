"""Incremental public bibliography index. No model-supplied paths or executable content."""
import hashlib
import json
import os
import re
from runner import invoke
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = "opencode/deepseek-v4.1-flash-free"
INDEX = HERE / "knowledge" / "library_index.json"
RULES = HERE / "knowledge" / "public_papers.json"
TYPES = {"decisions", "claims", "verification", "traces", "memory"}
SYSTEM = """Ты библиограф. Никаких инструментов. Классифицируй каждую публичную публикацию по названию и краткому описанию.
Ответ только JSON массив объектов {"id":номер,"kind":"категория","title":"короткий русский заголовок темы"}.
Выбери главную тему из decisions (понимание решений), claims (связь отдельных утверждений с текстом), verification (аудит воспроизводимости результатов), traces (автоматический сбор событий агента), memory (длительная работа и память).
Один объект на каждый id. Заголовок от 5 до 85 символов, на русском, без цифр, кавычек, разметки, ссылок, комментариев и новых фактов."""
CONFIG = {
    "model": MODEL,
    "policies": [
        {"action": "provider.use", "resource": "*", "effect": "deny"},
        {"action": "provider.use", "resource": "opencode", "effect": "allow"},
        {"action": "tool.use", "resource": "*", "effect": "deny"},
    ],
    "agents": {"kg-index": {"mode": "primary", "model": MODEL, "description": "KG index", "system": SYSTEM}},
}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def ask(rows):
    prompt = SYSTEM + "\n" + json.dumps([dict(id=i, **r) for i,r in enumerate(rows)], ensure_ascii=False)
    answer, run = invoke(CONFIG, "Explorer · публичные статьи", prompt)
    return answer, dict(cost=run["cost"], tokens=run["tokens"], model=MODEL,
                        session=run["session"], prompt_sha256=digest(prompt))


def checked(items, count):
    if not isinstance(items,list) or len(items) != count:
        raise ValueError("Неполный ответ библиографа")
    seen = set()
    for item in items:
        if not isinstance(item,dict) or set(item) != {"id","kind","title"}:
            raise ValueError("Нарушена схема карточки")
        i = item["id"]
        if type(i) is not int or not 0 <= i < count or i in seen:
            raise ValueError("Неверная ссылка на публикацию")
        if not isinstance(item["title"],str) or not re.fullmatch(r"[А-Яа-яЁё][А-Яа-яЁёA-Za-z ,.«»—–‑?!()-]{4,84}",item["title"]):
            raise ValueError("Неверный формат заголовка")
        if item["kind"] not in TYPES:
            raise ValueError("Неизвестная тема")
        seen.add(i)
    return sorted(items,key=lambda item:item["id"])


def update(sync=False):
    papers = json.loads(RULES.read_text())
    for key, paper in papers.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]*",key) or not re.fullmatch(r"https://[^\s]+",paper["url"]):
            raise ValueError(f"Недопустимый ключ или URL публикации: {key}")
    cache = json.loads(INDEX.read_text()) if INDEX.exists() else {}
    pending = {}
    for key, paper in papers.items():
        public = {field:paper[field] for field in ("title","description")}
        if any(not isinstance(value,str) or len(value)>500 for value in public.values()):
            raise ValueError("Неверное описание публикации")
        signature = digest(json.dumps([public,CONFIG],sort_keys=True))
        if cache.get(key,{}).get("signature") != signature:
            pending[key] = (signature,public)
    if pending and sync:
        keys = list(pending)
        for start in range(0, len(keys), 12):
            batch = keys[start:start+12]
            items, meta = ask([pending[key][1] for key in batch])
            for key,item in zip(batch,checked(items,len(batch)),strict=True):
                cache[key] = dict(signature=pending[key][0],run=meta,category=item["kind"],heading=item["title"])
        if json.loads(RULES.read_text()) != papers:
            raise ValueError("Каталог изменился во время индексации. Повторите сборку.")
        with tempfile.NamedTemporaryFile(mode="w",dir=INDEX.parent,delete=False,encoding="utf-8") as handle:
            json.dump(cache,handle,ensure_ascii=False,indent=2)
            handle.write("\n")
        os.replace(handle.name,INDEX)
        print(MODEL,"обработано:",len(pending),"стоимость OpenCode:",meta["cost"])
        pending.clear()
    elif sync:
        print("Библиотека актуальна · без обращения к OpenCode")
    for key, paper in papers.items():
        if key not in pending:
            checked([dict(id=0,kind=cache[key]["category"],title=cache[key]["heading"])],1)
            paper.update(category=cache[key]["category"],heading=cache[key]["heading"])
    return papers, [f"Ожидает индексации: {key}" for key in pending]


def attach(papers, nodes, links, sources):
    topics = json.loads((HERE / "knowledge/library_topics.json").read_text())
    for key, paper in papers.items():
        if "category" not in paper:
            continue
        topic = topics[paper["category"]]
        node_id = "paper." + key
        link_id = "link.paper." + key
        if node_id in nodes or link_id in links or node_id in sources:
            raise ValueError(f"Повтор идентификатора {node_id}")
        sources[node_id] = dict(title=paper["title"], path=paper["url"], href=paper["url"], status="external")
        nodes[node_id] = dict(id=node_id, parent="concept.introduction", type="paper",
                              status="diagnostic", title=paper["title"].split(":")[0],
                              summary=paper["heading"], technical=topic["use"],
                              deep="Тему предложил DeepSeek по названию и краткому описанию. Связь с разделом подобрана локально. Публикация не подтверждает результаты наших экспериментов.",
                              sources=[node_id], topic=topic)
        links[link_id] = {"id":link_id, "type":"thematic", "from":node_id, "to":topic["node"],
                          "summary":topic["use"], "sources":[node_id]}
