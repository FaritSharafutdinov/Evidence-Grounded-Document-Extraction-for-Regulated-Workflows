"""Private documents stay local. The model sees only controlled vocabulary."""
import copy
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote

import library
from runner import ROOT, atomic, invoke

BASE = ROOT / "farit"
HERE = Path(__file__).resolve().parent
INDEX = HERE / "knowledge/updates.json"
WATCH = {
    "steering/????-??-??-note.md": "Обратная связь",
    "steering/????-??-??-myreport.md": "Отчёт",
    "steering/reviews/????-??-??-*.md": "Рецензия",
    "decisions/DEC-*.md": "Решение",
    "experiments/EXP-*/README.md": "Эксперимент",
}
# Pattern, public vocabulary, local thematic destination. No free text crosses this boundary.
TOPICS = {
    "prior": (r"majority|most frequent|частотн|prior baseline", "Частотный ответ без чтения документа", "experiment.s4"),
    "identifiers": (r"printed (?:values|identifiers)|идентификатор|printed identifier", "Извлечение напечатанных идентификаторов", "area.extraction"),
    "absence": (r"not.stated|information is absent|отсутствие сведений", "Отличие слабой цитаты от отсутствия сведений", "concept.state-not-stated"),
    "patterns": (r"counterfactual|familiar patterns|document vs prior|контрфакт", "Проверка влияния шаблона при изменении текста", "experiment.s4"),
    "transfer": (r"fresh documents|unseen documents|новых документ|перенос", "Перенос на новые документы", "area.transfer"),
    "layout": (r"\bbbox\b|bounding box|координат", "Локализация цитаты", "concept.bbox"),
    "search": (r"retrieval|bm25|поиск страниц", "Поиск страниц", "area.retrieval"),
    "repair": (r"citation repair|замен[аыу] цитат|evidence repair", "Поиск замены цитаты", "experiment.exp15"),
    "verification": (r"verifier|верификатор|проверка цитат", "Проверка доказательств", "area.verification"),
    "evaluation": (r"metric|метрик|scoring|оценщик", "Оценка ответа", "area.evaluation"),
    "general": (r"(?!)", "Организация исследования", "project"),
}
SYSTEM = """Ты редактор навигации. Тебе переданы только тип материала и темы из словаря.
Верни только JSON объект с полями title (короткий русский заголовок), question (главный вопрос),
review (что человеку проверить перед выводом), topics (массив всех переданных ключей тем в порядке важности).
Пиши по-русски, без цифр и разметки, до двухсот символов в каждом поле. Не утверждай факты, результаты или решения."""
CONFIG = copy.deepcopy(library.CONFIG)
CONFIG["agents"]["kg-index"]["system"] = SYSTEM


def scan():
    result = {}
    for pattern, kind in WATCH.items():
        for path in sorted(BASE.glob(pattern)):
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Недопустимый путь {path}")
            key = path.relative_to(BASE).as_posix()
            result[key] = (kind, hashlib.sha256(path.read_bytes()).hexdigest())
    return result


def signatures(files):
    return {k:v[1] for k,v in files.items()}


def topics(text):
    return [k for k,(pattern,_,_) in TOPICS.items() if re.search(pattern,text,re.I)][:8] or ["general"]


def validate(answer, keys):
    if not isinstance(answer,dict) or set(answer) != {"title","question","review","topics"}:
        raise ValueError("Нарушена схема отчёта")
    for field in ("title","question","review"):
        if not isinstance(answer[field],str) or not re.fullmatch(r"[А-Яа-яЁё][А-Яа-яЁё ,.:?!«»—–‑()-]{4,199}",answer[field]):
            raise ValueError(f"Проверьте текст {field}")
    if not isinstance(answer["topics"],list) or sorted(answer["topics"]) != sorted(keys):
        raise ValueError("Набор тем не совпадает с запросом")


def refresh(limit=5, *, remote=False, stats=None):
    files = scan()
    data = json.loads(INDEX.read_text())
    for key in data["seen"].keys() - files.keys():
        data["seen"].pop(key)
        data["cards"].pop(key,None)
    count = 0
    for key,(kind,digest) in files.items():
        previous = data["cards"].get(key, {})
        local_card = previous.get("run",{}).get("status") == "local"
        if data["seen"].get(key) == digest and not (remote and local_card):
            continue
        path = BASE / key
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Файл изменился при чтении")
        keys = topics(raw.decode())
        date = key.split("/")[-1][:10]
        try:
            dt.date.fromisoformat(date)
        except ValueError:
            date = dt.date.fromtimestamp(path.stat().st_mtime).isoformat()
        prompt = SYSTEM + "\n" + json.dumps(dict(kind=kind, topics={k:TOPICS[k][1] for k in keys}),ensure_ascii=False)
        cached = previous.get("run", {})
        if key.endswith("-note.md") and "### Вопрос исследования\n\n" in raw.decode():
            answer = feedback_card(raw.decode(), original_question(raw.decode()))
            run = {"status":"source"}
            if cached.get("session"):
                data.setdefault("archive",{})[key] = cached
        elif cached.get("session") and cached.get("prompt") == prompt and cached.get("model") == CONFIG["model"]:
            answer, run = previous["answer"], cached
        elif remote:
            if stats is not None:
                stats["model_calls"] += 1
            answer, run = invoke(CONFIG, f"Explorer · {kind} · {date}", prompt)
            if stats is not None:
                stats["sessions"].append(run["session"])
        else:
            answer = dict(title=TOPICS[keys[0]][1],question="Как связаны отмеченные темы с задачей исследования?",
                          review="Сверьте вопросы и действия с исходным документом.",topics=keys)
            run = {"status":"local"}
        if run.get("status") != "source":
            validate(answer,keys)
        if scan().get(key) != (kind,digest):
            raise ValueError("Источник изменился во время запроса")
        data["cards"][key] = dict(date=date,answer=answer,run=run)
        data["seen"][key] = digest
        atomic(INDEX,data)
        count += 1
        if count >= limit:
            break
    if data != json.loads(INDEX.read_text()):
        atomic(INDEX,data)
    return count


def original_question(text):
    return next((line[1:].strip() for line in text.splitlines()
                      if line.startswith(">") and "main question" in line.lower()), "")


def feedback_card(text, focus):
    # A model that only saw keywords cannot speak for the supervisor.
    def section(name, fallback):
        match = re.search(r"^### " + re.escape(name) + r"\n\n([^\n]+)", text, re.M)
        return match[1].strip() if match else fallback

    keys = topics(text)
    order = ["patterns", "prior", "identifiers", "absence"]
    return dict(title=section("Вопрос исследования", "Вопросы руководителя"),
                question=focus or "Сверьте формулировку вопроса с письмом руководителя.",
                review=section("Как проверить", "Сопоставьте замечания с исходными данными и отделите наблюдения от гипотез."),
                topics=[k for k in order if k in keys]+[k for k in keys if k not in order])


def attach(nodes,links,sources,history,expected,reader):
    data = json.loads(INDEX.read_text())
    files = scan()
    hashes = signatures(files)
    pending = ["Ожидает обновления · "+key for key in sorted(hashes.keys() | data["seen"].keys())
               if hashes.get(key) != data["seen"].get(key)]
    updates = []
    for key,card in sorted(data["cards"].items(),key=lambda entry:entry[1]["date"]):
        if key not in files or hashes[key] != data["seen"].get(key):
            continue
        kind,digest = files[key]
        path = BASE/key
        answer = card["answer"]
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Источник изменился при сборке")
        text = raw.decode()
        if card["run"].get("status") != "source":
            validate(answer,topics(text))
        # These excerpts remain on the Mac and are never part of the model prompt.
        focus = original_question(text)
        actions = [line.split("|")[2].strip() for line in text.splitlines()
                   if re.match(r"^\| A[0-9]+ \|",line)]
        feedback = key.endswith("-note.md")
        if feedback:
            answer = feedback_card(text,focus)
        question = focus or answer["question"]
        uid = "update." + hashlib.sha256(key.encode()).hexdigest()[:14]
        title = kind + " · " + card["date"]
        if uid in nodes or uid in sources:
            raise ValueError(uid)
        sources[uid] = dict(title=title,path="farit/"+key,href="../"+quote(key),status="indexed",reading=reader(path))
        expected[uid] = digest
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Источник изменился при чтении")
        refs = [uid]
        targets = []
        for k in answer["topics"]:
            label,target = TOPICS[k][1:]
            if target not in targets:
                targets.append(target)
            eid = "link."+uid+"."+k
            links[eid] = dict(id=eid,type="thematic",**{"from":uid,"to":target},summary=label,sources=refs)
        nodes[uid] = dict(id=uid,parent="concept.updates",type="question",status="open",title=answer["title"],
                          summary=question,technical=answer["review"],sources=refs,
                          deep=("Вопрос взят из письма. План проверки предложен в локальном разборе. Причина ошибок пока не установлена."
                                if feedback and focus else "Автоматическая навигация по темам. Сверьте формулировку с оригиналом."))
        history.append(dict(id=uid,date=card["date"],title=answer["title"] if feedback else title,trigger=question,
                            action=answer["review"] if feedback else "Explorer связал материал с разделами по темам.",
                            outcome="Вопрос для проверки · "+question,lesson="Отделяем наблюдаемую ошибку от гипотезы о её причине." if feedback else answer["review"],
                            nodes=targets+[uid],sources=refs))
        updates.append(dict(id=uid,run=data.get("archive",{}).get(key,card["run"]) if card["run"].get("status")=="source" else card["run"],feedback=feedback,focus=focus,actions=actions,topics=[dict(label=TOPICS[k][1],target=TOPICS[k][2]) for k in answer["topics"]]))
    if updates:
        nodes.setdefault("concept.updates", dict(
            id="concept.updates", parent="project", type="concept", status="current",
            title="Обновления", summary="Письма, новые материалы и вопросы по исследованию.",
            technical="Раскройте ветку, чтобы перейти к отдельной записи и её источнику.",
            deep="Тематические связи предложены автоматически. Проверяйте выводы по оригиналам.",
            sources=[item["id"] for item in updates]))
    history.sort(key=lambda c:(c["date"],not c["id"].startswith("update.")))
    return updates,pending
