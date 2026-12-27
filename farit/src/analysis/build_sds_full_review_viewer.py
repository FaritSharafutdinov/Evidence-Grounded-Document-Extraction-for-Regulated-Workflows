"""Render all frozen accepted answers and a grouped human-review shortlist."""
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sys

from build_bbox_clipping_viewer import DEV_DOCUMENTS, PAGES, ROOT, source_crop

sys.path.insert(0, str(ROOT))
from sdsbench import textlayer  # noqa: E402

BASE = ROOT / "farit/results/sds_accepted_review_20261107"
SOURCE = BASE / "full_source_review_20261108.json"
OUT = BASE / "full_review_20261108.html"
LOG = ROOT / "farit/logs/TASK-047"
STATUS = {
    "supported": "Цитата достаточна",
    "conditional_rule": "Допустимо по правилу или оговорке",
    "valid_alternative": "Допустимая альтернатива",
    "not_found_in_text": "Не найдено в извлечённом тексте",
    "source_weak": "Цитата даёт неполную опору",
    "policy_uncertain": "Открытая политика",
    "needs_review": "Нужна сверка источника",
    "unsupported": "Цитата не подтверждает ответ",
}
LANDMARKS = {
    "A03": [(4, "Volatile organic compounds:")],
    "A06": [(1, 'that combines some of the cells'), (3, 'This product is an "article"')],
    "A08": [(1, 'that combines some of the cells'), (3, 'This product is an "article"')],
    "R09": [(1, 'that combines some of the cells'), (3, 'This product is an "article"')],
    "A20": [(3, "85-100")],
    "A30": [(5, "Test cassette"), (5, "Sample diluent, aqueous solution"),
            (5, "flashpoint: not specified, aqueous solution without flammable ingredients")],
    "A33": [(9, "This mixture is classified in accordance with Regulation 1272/2008.")],
    "A34": [(9, "This mixture is classified in accordance with Regulation 1272/2008.")],
    "A36": [(9, "This mixture is classified in accordance with Regulation 1272/2008.")],
    "R10": [(8, "3M™ Plastic Repair, Semi-Rigid PNs 04240 (Part A)"),
            (19, "3M™ Semi-Rigid Plastic Repair PN 04240 - Part B")],
    "D03": [(1, "General Use: Concrete Admixture")],
    "D08": [(5, "with the requirements for liquids mixture.")],
}


def esc(value):
    return escape(str(value))


def pct(case):
    return "pass" if case["ocr_strict_joint"] is True else "fail" if case["ocr_strict_joint"] is False else "unresolved"


def crop_card(document, page, bbox, label, highlight=False):
    assert document in DEV_DOCUMENTS
    path = PAGES / Path(document).stem / f"page-{page:03}.jpg"
    crop = source_crop({"projection": {"anchor": {"bbox": bbox}}}, path, lossless_webp=True)
    x0, y0, x1, y1 = crop["window"]
    w, h = crop["width"], crop["height"]
    frame = ""
    if highlight:
        x = (bbox[0]-x0)*w/(x1-x0)
        y = (bbox[1]-y0)*h/(y1-y0)
        width = (bbox[2]-bbox[0])*w/(x1-x0)
        height = (bbox[3]-bbox[1])*h/(y1-y0)
        frame = (f'<rect x="{x:.4f}" y="{y:.4f}" width="{width:.4f}" height="{height:.4f}"'
                 ' fill="none" stroke="#155fc8" stroke-width="2" vector-effect="non-scaling-stroke"/>')
    return (f'<figure><figcaption>{esc(label)} · стр. {page}</figcaption>'
            f'<svg role="img" aria-label="{esc(document)}, страница {page}" width="{w}" height="{h}"'
            f' viewBox="0 0 {w} {h}"><image width="{w}" height="{h}" href="{crop["image"]}"/>'
            f'{frame}</svg></figure>')


def landmark_box(document, page_number, phrase):
    page = textlayer.load(document, "native").page(page_number)
    rows = [row for row in textlayer.rows(page) if row.text == phrase]
    if len(rows) == 1:
        return textlayer.union_bbox([token.bbox for token in rows[0].tokens])
    matches = textlayer.find_all_in_page(page, phrase)
    if len(matches) == 1:
        return matches[0].bbox
    containing = [row for row in textlayer.rows(page) if phrase.casefold() in row.text.casefold()]
    if len(containing) == 1:
        return textlayer.union_bbox([token.bbox for token in containing[0].tokens])
    return None


def case_card(case):
    doc, case_id = case["document"], case["id"]
    review = case["review"]
    pred = case["prediction"]
    claim = " · ".join(str(x) for x in (pred["state"], pred["value"], pred["derivation"], pred["rule"]) if x is not None)
    citations = []
    for citation in case["citations"]:
        citations.append(f'<p class="quote">Стр. {citation["page"]} · {esc(citation["text"])}</p>')
        if citation["bbox"]:
            citations.append(crop_card(doc, citation["page"], citation["bbox"], "Цитата M4", True))
    if not citations:
        citations.append('<p class="muted">Цитаты в сохранённом ответе нет.</p>')
    context = []
    for page, phrase in LANDMARKS.get(case_id, []):
        box = landmark_box(doc, page, phrase)
        if box:
            if case_id == "A03":
                quote_box = case["citations"][0]["bbox"]
                box = textlayer.union_bbox([box, quote_box])
            context.append(crop_card(doc, page, box, "Контекст источника"))
    if case_id == "R10":
        for target in case["gold"]["targets"]:
            if target["page"] != case["citations"][0]["page"]:
                context.append(crop_card(doc, target["page"], target["bbox"], "Строка другого компонента"))
    pages = " · ".join(
        f'<a href="../../../documents/{esc(doc)}#page={page}">стр. {page}</a>' for page in sorted(set(review["pages"]))
    )
    targeted = f' · {case["targeted_id"]}' if case["targeted_id"] and case["targeted_id"] != case_id else ""
    flags = (
        f' data-accepted="{int(case["accepted"])}" data-random="{int(case["random_sample"])}"'
        f' data-targeted="{int(case["targeted_id"] is not None)}" data-followup="{int(case["followup"] is not None)}"'
    )
    question = f'<p><b>Вопрос для сверки.</b> {esc(review["human_question"])}</p>' if review["human_question"] else ""
    return f'''
<details class="case" id="{case_id}"{flags} hidden>
<summary><span>{case_id}{targeted} · {esc(doc)} · {esc(case["field"])}</span>
<span class="badge {esc(review["status"])}">{esc(STATUS[review["status"]])}</span></summary>
<p class="claim">{esc(claim)} · frozen joint {pct(case)}</p>
<p><b>Объект цитаты.</b> {esc(review["owner"])}</p>
<p><b>Что видно в источнике.</b> {esc(review["source_fact"])}</p>
<p><b>Первичная оценка.</b> {esc(review["reasoning"])}</p>
{question}
<p class="muted">Страницы для сверки · {pages}</p>
{"".join(citations)}{"".join(context)}
</details>'''


def main():
    raw = SOURCE.read_bytes()
    data = json.loads(raw)
    assert data["split"] == "dev"
    counts = data["counts"]
    cases = sorted(data["cases"], key=lambda r: r["id"])
    questions = []
    for question in data["questions"]:
        links = "".join(f'<button type="button" data-jump="{case_id}">{case_id}</button>' for case_id in question["cases"])
        questions.append(f'''
<article class="question">
<h3>{esc(question["title"])}</h3>
<p>{esc(question["question"])}</p>
<p class="muted">{esc(question["why"])}</p>
<div class="actions">{links}</div></article>''')
    status_rows = "".join(
        f'<tr><td>{esc(STATUS[name])}</td><td>{value}</td></tr>' for name,value in counts["accepted_status"].items()
    )
    cards = "".join(case_card(case) for case in cases)
    html = f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SDS · Полный просмотр принятых ответов</title>
<style>
:root {{color-scheme:light;--ink:#172c38;--muted:#526875;--line:#d7e2e9;--paper:#f2f6f8}}
* {{box-sizing:border-box}} [hidden] {{display:none!important}}
body {{margin:0;color:var(--ink);background:var(--paper);font:15px/1.56 system-ui,sans-serif}}
.wrap {{max-width:1150px;margin:auto;padding:0 22px}}
header {{padding:23px 0;background:#183547;color:white}}
header p {{color:#deedf5;margin:6px 0}}
h1 {{font-size:clamp(25px,4vw,39px);margin:5px 0;line-height:1.16}}
h2 {{font-size:23px;margin:20px 0 8px}} h3 {{font-size:17px;margin:0 0 7px}}
p {{margin:7px 0 11px}}
main {{padding-bottom:36px!important}}
.actions {{display:flex;flex-wrap:wrap;gap:7px;align-items:center}}
nav {{margin:14px 0}}
button,input {{font:inherit;color:inherit;background:white;border:1px solid var(--line);border-radius:6px;padding:5px 9px}}
button {{cursor:pointer}} button[aria-pressed=true] {{background:#e4eff5;border-color:#43687c}}
button:focus-visible,input:focus-visible {{outline:2px solid #155fc8;outline-offset:2px}}
a {{color:#175aa9}}
.question,.case,.stats {{background:white;border:1px solid var(--line);border-radius:8px;padding:11px 14px;margin:8px 0}}
.case summary,.stats summary {{cursor:pointer;font-weight:650;overflow-wrap:anywhere}}
.badge {{display:inline-block;margin-left:5px;padding:2px 6px;border-radius:5px;background:#edf3f6;font-size:12px;white-space:normal}}
.badge.source_weak,.badge.policy_uncertain,.badge.unsupported,.badge.needs_review {{background:#fff0df;color:#794311}}
.badge.supported,.badge.valid_alternative {{background:#e8f4ee;color:#235741}}
.muted {{color:var(--muted);font-size:13px}}
.quote,.claim {{padding:7px 10px;background:#f0f5f8;border-left:3px solid #c9dce7;overflow-wrap:anywhere;white-space:pre-wrap}}
figure {{margin:8px 0}} figcaption {{font-size:12px;color:var(--muted)}}
figure svg {{display:block;max-width:100%;height:auto;background:white;border:1px solid var(--line);border-radius:5px}}
table {{border-collapse:collapse;font-size:14px;width:min(100%,560px)}}
td,th {{padding:6px 8px;text-align:left;border-bottom:1px solid var(--line)}}
@media(max-width:600px) {{.wrap{{padding:0 12px}}.case,.question{{padding:9px}}}}
</style></head>
<body><header><div class="wrap"><small>SDS · DEV · M4/OCR · EXP-09 OCR strict</small>
<h1>Проверка всех принятых ответов</h1>
<p>{counts["accepted"]} принятых и {counts["targeted"]} целевых записей, {counts["unique_cases"]} уникальных кейсов. Исходная случайная выборка из {counts["random_sample"]} сохранена.</p>
<p>Здесь предварительный разбор AI. Вопросы для человеческой сверки собраны отдельно.</p>
</div></header><main class="wrap">
<nav class="actions" aria-label="Выбор группы">
<button type="button" data-group="followup">Вопросы на сверку · {counts["questions"]}</button>
<button type="button" data-group="accepted">Все принятые · {counts["accepted"]}</button>
<button type="button" data-group="random">Исходная выборка · {counts["random_sample"]}</button>
<button type="button" data-group="targeted">Спорные · {counts["targeted"]}</button>
<a href="index.html">Открыть прежнюю таблицу с отметками</a>
</nav>
<details class="stats"><summary>Сводка первичной оценки 73 принятых ответов</summary>
<table><thead><tr><th>Оценка по источнику</th><th>Кейсы</th></tr></thead><tbody>{status_rows}</tbody></table>
<p class="muted">В {counts["accepted_citations"]} сохранённых цитатах проверка по OCR-координатам подтвердила покрытие всех слов самой цитаты. Смысл и область проверяются отдельно.</p>
</details>
<section id="questions"><h2>Что стоит решить человеку</h2>
<p class="muted">Случаи с общей цитатой или одним вопросом политики собраны вместе. Открой номер, чтобы увидеть ответ, источник и причину.</p>
{"".join(questions)}</section>
<h2 id="list-heading">Карточки</h2>
<div class="actions"><label>Поиск <input type="search" id="search" placeholder="Документ, поле, номер"></label><span id="visible" class="muted"></span></div>
<section id="cards">{cards}</section>
<p class="muted">Это предварительная сверка источников AI. Политика и окончательные оценки остаются за человеческим ревью.</p>
</main><script>
const tabs=[...document.querySelectorAll("[data-group]")];
const cards=[...document.querySelectorAll(".case")];
const search=document.getElementById("search");
let group="followup";
function filter() {{
  let count=0;
  const q=search.value.toLowerCase().trim();
  for(const card of cards) {{
    card.hidden=card.dataset[group]!=="1" || !card.querySelector("summary").textContent.toLowerCase().includes(q);
    if(!card.hidden)count++;
  }}
  document.getElementById("visible").textContent="Показано "+count;
}}
function setGroup(next) {{
  group=next;
  for(const tab of tabs)tab.setAttribute("aria-pressed",String(tab.dataset.group===next));
  document.getElementById("questions").hidden=next!=="followup";
  filter();
}}
for(const tab of tabs)tab.addEventListener("click",()=>setGroup(tab.dataset.group));
search.addEventListener("input",filter);
function jump(id) {{
  const card=document.getElementById(id);
  if(!card || !card.classList.contains("case"))return;
  search.value="";
  if(card.dataset[group]!=="1")setGroup(card.dataset.accepted==="1"?"accepted":"targeted");
  else filter();
  card.open=true;
  card.scrollIntoView({{block:"start"}});
  try{{history.replaceState(null,"","#"+id);}}catch{{}}
}}
for(const button of document.querySelectorAll("[data-jump]"))button.addEventListener("click",()=>jump(button.dataset.jump));
setGroup("followup");
if(location.hash)jump(location.hash.slice(1));
</script></body></html>'''
    OUT.write_text(html)
    (LOG / "viewer.json").write_text(json.dumps({
        "html_sha256": sha256(OUT.read_bytes()).hexdigest(), "review_sha256": sha256(raw).hexdigest(),
        "cases": len(cases), "review_questions": counts["questions"],
    }, indent=2) + "\n")
    print(f"{OUT} · {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
