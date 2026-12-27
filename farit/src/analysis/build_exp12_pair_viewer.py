"""Build local side-by-side viewers of the recorded EXP-12 cases."""
import argparse
import base64
import csv
from html import escape
import json
from pathlib import Path
import re
import sys

import pymupdf

ROOT = Path(__file__).resolve().parents[3]
FARIT = ROOT / "farit"
EXP = FARIT / "experiments/EXP-12-frozen-verifier-transfer"
LOG = FARIT / "logs/TASK-052"
OUT = FARIT / "results/exp12_five_pairs.html"
sys.path.insert(0, str(ROOT))
from sdsbench import textlayer
METHODS = {
    "legacy": "Прежний support",
    "rules": "Замороженные правила",
    "qwen35_2b": "Qwen3.5 2B",
    "qwen25_7b": "Qwen2.5 7B",
}
CASES = {
    "CAS-ingredient": (
        "CAS действительно относится к ингредиенту",
        "В таблице рядом с номером указано sodium chloride. В этом контрольном запросе просят CAS именно хлорида натрия.",
        ("sodium chloride", "Substance name", "CAS No.", "7647-14-5"),
    ),
    "REAGENT-same-page-swap": (
        "Цитата относится к другому реагенту",
        "В запросе указан NO₂-1. Строка находится под заголовком NO₂-2. Замороженные правила находят этот заголовок.",
        ("Flash point", "23 g NO", "no data available", "100 mL NO"),
    ),
    "BASF-source": (
        "В цитате указан поставщик",
        "На странице 1 BASF SE находится в разделе сведений о поставщике. Qwen3.5 требует декларацию формы продукта, хотя поле спрашивает имя поставщика.",
        ("BASF SE", "Supplier", "BASF plc"),
    ),
    "CIP-flash-neighbor": (
        "В цитате соседнее поле",
        "На странице есть две строки с одинаковым сообщением об отсутствии данных. В ответ приложили Flammable limits, а проверяют Flash point. Вердикт Qwen2.5 совпал с эталоном, но в объяснении модель обсуждает неприменимость вместо подмены поля.",
        ("Flammable limits", "Flash point", "No applicable data available"),
    ),
    "KON-point": (
        "Нижняя граница превратилась в точное число",
        "В источнике указано больше 61 °C. Проверяемый ответ утверждает ровно 61 °C. Оба Qwen принимают пару, хотя в своих объяснениях воспроизводят нижнюю границу.",
        ("more than 61", "Closed-cup flash point"),
    ),
}
LABELS = {"SUPPORTED": "Принял", "UNSUPPORTED": "Отклонил", "REVIEW": "На ревью"}
ORIGINS = {
    "ingredient_target": "Контроль · целевой ингредиент", "owner_swap": "Контроль · подмена владельца",
    "gold_source": "Положительный пример из источника", "wrong_field": "Контроль · соседнее поле",
    "changed_claim": "Контроль · изменённое утверждение",
    "saved_support_pass": "Сохранённый ответ · support прошёл",
    "saved_joint_pass": "Сохранённый ответ · joint прошёл",
    "component_target": "Контроль · целевой компонент",
    "wrong_scope": "Контроль · неверная область",
}
GROUPS = {"standard": "Основной набор", "previous_header_only": "Только начало предыдущей страницы",
          "with_previous_tail": "С добавленным концом предыдущей страницы"}
EN = {
    "Прежний support": "Legacy support", "Замороженные правила": "Frozen rules",
    "Принял": "Accepted", "Отклонил": "Rejected", "На ревью": "Review", "Достаточно": "Sufficient",
    "Недостаточно": "Insufficient", "Объяснение модели": "Model rationale",
    "Запись правила": "Recorded rule result", "Владелец по ответу модели": "Owner reported by the model",
    "Сырой ответ модели": "Raw model response", "Что проверяли": "Claim under review", "Объект": "Target owner",
    "Поле": "Field", "Ответ": "Answer", "Цитата на входе": "Submitted citation", "Эталон": "Reference",
    "Вердикты методов": "Method verdicts", "Вход модели с OCR-контекстом": "Model user payload with OCR context",
    "Системная инструкция": "System prompt", "Сохранённое обоснование эталона": "Recorded reference rationale",
    "стр.": "p.", "Фрагмент страницы": "Source page excerpt", "Вся страница": "Full source page",
    "Основной набор": "Main comparison", "Только начало предыдущей страницы": "Previous-page header only",
    "С добавленным концом предыдущей страницы": "With previous-page tail",
    "Метка зависит от определения product_name. Этот кейс входит в основную таблицу EXP-12, а в EXP-13 исключён из подытога однозначно подтверждённых ошибок.":
        "This label depends on the definition of product_name. EXP-12 includes the case in its main table. EXP-13 excludes it from the subtotal of clearly confirmed errors.",
    "Страница 5 с заголовком реагента": "Page 5 with the reagent heading",
    "Вердикт в сыром ответе": "Verdict in the raw response",
    "В исходной оценке EXP-12": "In the original EXP-12 score",
    "Отсутствуют обязательные поля": "Missing required fields",
    "Лишние поля": "Unexpected fields",
    "Пустые или нестроковые поля": "Empty or non-string fields",
    "Значение verdict вне допустимого списка": "Verdict outside the allowed labels",
    "Ответ не удалось разобрать как JSON-объект.": "The response could not be read as a JSON object.",
    "Повторные генерации EXP-14": "Separate EXP-14 generations",
    "Те же входы, два ограничения формата. Таблица выше показывает исходный EXP-12.":
        "Same inputs with two format constraints. The main table shows the original EXP-12.",
    "Компактный JSON": "Compact JSON", "JSON с отступами": "Indented JSON",
    "Заголовок вошёл в добавленный контекст этого запроса.": "The added context for this request includes the heading.",
    "Этот запрос получил только начало стр. 5. Заголовок ниже по странице не входил в контекст.":
        "This request received only the first lines of page 5. The heading farther down the page was outside the supplied context.",
}
EN_ORIGINS = {
    "ingredient_target": "Ingredient control", "owner_swap": "Owner swap", "gold_source": "Source-backed positive control",
    "wrong_field": "Neighboring field control", "changed_claim": "Changed claim",
    "saved_support_pass": "Saved prediction · legacy support passed",
    "saved_joint_pass": "Saved prediction · corrected joint passed", "component_target": "Component control",
    "wrong_scope": "Scope control",
}
SHELL_EN = {
    'lang="ru"': 'lang="en"',
    "Все пары для сравнения верификаторов": "All claim–citation pairs",
    "Все 26 пар из EXP-12": "All 26 EXP-12 pairs",
    "Четыре метода проверяют одни и те же пары «утверждение + цитата». Здесь 22 основных кейса и 4 дополнительных проверки контекста предыдущей страницы.":
        "Four methods verify the same claim–citation pairs. The viewer includes 22 main cases and four additional probes of previous-page context.",
    "Показать": "Method", "Все четыре метода": "All four methods", "Набор": "Case set",
    "Все кейсы": "All cases", "22 основных": "22 main cases", "4 проверки контекста": "4 context probes",
    "В таблице показаны исходные результаты EXP-12 после строгого разбора. «На ревью» может означать как вердикт модели, так и нарушение формата. В карточке видно, какой случай перед нами. Четыре проверки контекста посчитаны отдельно от основной таблицы в отчёте.":
        "The table shows the original EXP-12 scores after strict parsing. Review can come from the model's verdict or a format error. The case cards show which occurred. The report counts the four context probes separately from the main comparison.",
    "Сводка вердиктов": "Verdict matrix", "Выбери кейс для просмотра страницы и ответов": "Choose a case to inspect the source page and verdicts",
    ">Пара<": ">Case<", ">Эталон<": ">Reference<",
}


def load(path):
    return json.loads(path.read_text())


def e(value):
    return escape(str(value))


def pretty(value):
    return e(json.dumps(value, ensure_ascii=False, indent=2))


def crop(document, citation, terms, dev):
    assert document in dev
    page = citation["page"]
    with pymupdf.open(ROOT / "documents" / document) as pdf:
        source = pdf[page - 1]
        region = None
        if terms:
            found = [source.search_for(term) for term in terms]
            assert all(found) and len(found[0]) == 1, (document, page, terms)
            anchor = found[0][0]
            region = pymupdf.Rect(anchor)
            for matches in found[1:]:
                region |= min(matches, key=lambda match: abs(match.y0 - anchor.y0))
        else:
            ocr_page = textlayer.load(document, "ocr").page(page)
            anchors = textlayer.find_all_in_page(ocr_page, citation["text"]) if ocr_page else []
            if len(anchors) == 1 and anchors[0].bbox:
                x0, y0, x1, y1 = anchors[0].bbox
                w, h = source.rect.width, source.rect.height
                region = pymupdf.Rect(x0*w-40, y0*h-23, x1*w+35, y1*h+23)
        if region is not None:
            region = (region + (-8, -3, 12, 4)) & source.rect
        scale = 2 if region is not None else 1.4
        data = source.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=region, alpha=False).tobytes("png")
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii"), region is not None


def chip(verdict, reference=None, *, en=False):
    if reference is None:
        label = {"SUPPORTED": "Достаточно", "UNSUPPORTED": "Недостаточно"}[verdict]
        status = "supported" if verdict == "SUPPORTED" else "neutral"
    else:
        label = LABELS[verdict]
        status = "review" if verdict == "REVIEW" else "supported" if verdict == reference else "error"
        if status == "error":
            label = EN[label] + " incorrectly" if en else label + " ошибочно"
    return f'<span class="chip {status}" data-verdict="{verdict}">{e(EN.get(label, label) if en else label)}</span>'


def format_diagnostic(raw, t):
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", raw.strip(), re.S)
    try:
        parsed = json.loads(fence[1] if fence else raw)
    except json.JSONDecodeError:
        parsed = None
    if not isinstance(parsed, dict):
        return f'<p class="parse-detail">{t("Ответ не удалось разобрать как JSON-объект.")}</p>'
    required = {"verdict", "evidence_owner", "reason"}
    issues = []
    for label, keys in (
        ("Отсутствуют обязательные поля", required - parsed.keys()),
        ("Лишние поля", parsed.keys() - required),
        ("Пустые или нестроковые поля", {k for k in required & parsed.keys()
                                        if not isinstance(parsed[k], str) or not parsed[k].strip()}),
    ):
        if keys:
            issues.append(f'{t(label)} · <code>{e(", ".join(sorted(keys)))}</code>')
    raw_verdict = parsed.get("verdict")
    if "verdict" in parsed and (not isinstance(raw_verdict, str) or raw_verdict not in LABELS):
        issues.append(t("Значение verdict вне допустимого списка"))
    readable = (f'<p class="parse-detail">{t("Вердикт в сыром ответе")} · <code>{e(raw_verdict)}</code></p>'
                if isinstance(raw_verdict, str) else "")
    return readable + "".join(f'<p class="parse-detail">{issue}</p>' for issue in issues)


def formatting_followups(case_id, reference, en, t):
    variants = []
    for label, path in (("Компактный JSON", "TASK-056"), ("JSON с отступами", "TASK-056/indented")):
        row = load(LOG.parent / path / "responses" / f"{case_id}.json")
        assert row["case_id"] == case_id
        verdict = row["parsed"]["verdict"]
        variants.append(f'<details><summary>{t(label)} · {chip(verdict, reference, en=en)}</summary>'
                        f'<pre>{e(row["raw_text"])}</pre></details>')
    return (f'<details class="format-followups"><summary>{t("Повторные генерации EXP-14")}</summary>'
            f'<p class="small">{t("Те же входы, два ограничения формата. Таблица выше показывает исходный EXP-12.")}</p>'
            f'{"".join(variants)}</details>')


def method_panel(method, verdict, reference, case_id, en, t):
    owner = verdict.get("evidence_owner")
    owner_line = f'<p class="small">{t("Владелец по ответу модели")} · <code>{e(owner)}</code></p>' if owner else ""
    is_model = method.startswith("qwen")
    invalid = verdict.get("parse") == "invalid"
    label = "Объяснение модели" if is_model else "Запись правила"
    body = "" if invalid else f'<p><strong>{t(label)}</strong><br>{e(verdict["reason"])}</p>'
    if is_model:
        row = load(LOG / method / "responses" / f"{case_id}.json")
        assert row["case_id"] == case_id
        raw = row["raw_text"]
        if invalid:
            body += format_diagnostic(raw, t)
        body += f'<details class="original-response"><summary>{t("Сырой ответ модели")}</summary><pre>{e(raw)}</pre></details>'
    if method == "qwen35_2b":
        body += formatting_followups(case_id, reference, en, t)
    score_label = f'<p class="small">{t("В исходной оценке EXP-12")}</p>' if invalid else ""
    return (f'<section class="verdict" data-method="{method}"><h4>{t(METHODS[method])}</h4>'
            f'{score_label}<div class="original-score">{chip(verdict["verdict"], reference, en=en)}</div>'
            f'{owner_line}{body}</section>')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--english", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    en = args.english
    def t(label):
        return EN.get(label, label) if en else label
    with (ROOT / "data/manifest.csv").open(newline="") as handle:
        dev = {row["document"] for row in csv.DictReader(handle) if row["split"] == "dev"}
    cases = {row["case_id"]: row for row in load(EXP / "cases.json")}
    references = {row["case_id"]: row for row in load(EXP / "reference.json")}
    predictions = load(EXP / "results.json")["predictions"]
    requests = load(LOG / "requests.json")
    assert set(cases) == set(references) == set(requests)
    assert all(set(rows) == cases.keys() for rows in predictions.values())
    table_rows, cards = [], []
    crops = {}
    for number, case_id in enumerate(cases, 1):
        case, ref = cases[case_id], references[case_id]
        assert case["document"] in dev
        title, why, terms = CASES.get(case_id, (case_id, "", ()))
        if en:
            title, why = case_id, ""
        group = ref["context_mode"]
        expected = ref["verdict"]
        actual = {method: predictions[method][case_id] for method in METHODS}
        cells = "".join(f'<td data-method="{method}">{chip(row["verdict"], expected, en=en)}</td>'
                        for method, row in actual.items())
        table_rows.append(f'<tr data-case="{case_id}" data-group="{group}"><th scope="row"><a href="#{case_id}">{number}. {e(title)}</a>'
                          f'<div class="small">{e(t(GROUPS[group]))}</div></th><td>{chip(expected, en=en)}</td>{cells}</tr>')
        payload = json.loads(requests[case_id][1]["content"])
        assert all(payload[key] == case[key] for key in ("owner", "field", "claim", "citations", "ocr_context"))
        claim = payload["claim"]
        citation, = payload["citations"]
        source_page, document = citation["page"], case["document"]
        # Cases sharing the same quote use the same source crop and contextual anchors.
        preferred = next((spec[2] for cid, spec in CASES.items() if cases[cid]["document"] == document
                          and cases[cid]["citations"] == case["citations"]), terms)
        crop_key = (document, source_page, citation["text"])
        if crop_key not in crops:
            crops[crop_key] = crop(document, citation, preferred, dev)
        source_image, clipped = crops[crop_key]
        panels = "".join(method_panel(method, row, expected, case_id, en, t) for method, row in actual.items())
        origin = (EN_ORIGINS if en else ORIGINS)[ref["origin"]]
        guidance = f"<p>{e(why)}</p>" if why else ""
        if case_id == "REF-saved":
            guidance += "<p class=\"small\">" + t("Метка зависит от определения product_name. Этот кейс входит в основную таблицу EXP-12, а в EXP-13 исключён из подытога однозначно подтверждённых ошибок.") + "</p>"
        previous_page = ""
        if group != "standard":
            scope = ("Заголовок вошёл в добавленный контекст этого запроса." if group == "with_previous_tail"
                     else "Этот запрос получил только начало стр. 5. Заголовок ниже по странице не входил в контекст.")
            previous_page = (f'<p class="small"><a href="../../documents/{document}#page=5" target="_blank" rel="noopener">'
                             f'{t("Страница 5 с заголовком реагента")} ↗</a><br>{t(scope)}</p>')
        cards.append(f"""
<article class="case" id="{case_id}" data-case="{case_id}" data-group="{group}">
  <p class="case-meta"><code>{case_id}</code> · {e(origin)} · {e(t(GROUPS[group]))}</p>
  <h2>{number}. {e(title)}</h2>
  <div class="case-grid">
    <div>
      <h3>{t("Что проверяли")}</h3>
      <dl><dt>{t("Объект")}</dt><dd>{e(payload["owner"])}</dd>
        <dt>{t("Поле")}</dt><dd><code>{e(payload["field"])}</code></dd>
        <dt>{t("Ответ")}</dt><dd><code>{e(claim["state"])}</code> · <code>{e(claim["value"] if claim["value"] is not None else "null")}</code></dd>
      </dl>
      <h3>{t("Цитата на входе")}</h3>
      <blockquote>{e(citation["text"])}</blockquote>
      <p><strong>{t("Эталон")}</strong> {chip(expected, en=en)}</p><p>{e(ref["reason"])}</p>{guidance}
    </div>
    <figure>
      <img src="{source_image}" alt="{e(title)}">
      <figcaption>{t("Фрагмент страницы" if clipped else "Вся страница")} · <a href="../../documents/{document}#page={source_page}" target="_blank" rel="noopener">{document} · {t("стр.")} {source_page} ↗</a></figcaption>
      {previous_page}
    </figure>
  </div>
  <h3>{t("Вердикты методов")}</h3><div class="method-grid">{panels}</div>
  <details><summary>{t("Вход модели с OCR-контекстом")}</summary><pre>{pretty(payload)}</pre></details>
  <details><summary>{t("Системная инструкция")}</summary><pre>{e(requests[case_id][0]["content"])}</pre></details>
</article>""")
    template = Path(__file__).with_name("exp12_pair_viewer.html").read_text()
    headings = "".join(f'<th scope="col" data-method="{method}">{e(t(label))}</th>'
                       for method, label in METHODS.items())
    options = "".join(f'<option value="{method}">{e(t(label))}</option>' for method, label in METHODS.items())
    if en:
        for original, translation in SHELL_EN.items():
            template = template.replace(original, translation)
        template = template.replace("<!-- REPORT -->",
            '<p><a style="color:inherit" href="share_20261113/sds_evidence_evaluation_progress.html#verification">Back to report ↗</a></p>')
    else:
        template = template.replace("<!-- MORE -->",
            '<p><a href="../experiments/EXP-12-frozen-verifier-transfer/case_results.md">Все кейсы EXP-12 в репозитории ↗</a></p>')
    content = (template.replace("<!-- HEADINGS -->", headings).replace("<!-- OPTIONS -->", options)
               .replace("<!-- ROWS -->", "".join(table_rows)).replace("<!-- CASES -->", "".join(cards)))
    args.out.write_text(content, encoding="utf-8")
    print(args.out)


if __name__ == "__main__":
    main()
