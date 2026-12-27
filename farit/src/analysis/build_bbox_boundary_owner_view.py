"""Render the source examples and measured results of EXP-10 as offline HTML."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from build_bbox_clipping_viewer import DEV_DOCUMENTS, PAGES, ROOT, source_crop

SOURCE = ROOT / "farit/results/bbox_boundary_owner_controls_20261107.json"
OUT = ROOT / "farit/results/exp10_boundary_and_owner_controls_20261107.html"
LOG = ROOT / "farit/logs/TASK-045"
COLORS = {"reference": "#168154", "candidate": "#155fc8", "neighbor": "#bf680e"}
CRITERIA = {
    "native_strict": "Native · прежние пороги",
    "native_relaxed": "Native · сниженный coverage",
    "ocr_strict": "OCR · прежние пороги",
    "ocr_token_guard": "OCR · проверка каждого слова",
}
OWNERS = {
    "flash-same-state": ("Одинаковое состояние flash point", "Обе строки сообщают «not specified». Отличается компонент и уточняющий контекст."),
    "cas-same-value": ("Одинаковый CAS в двух строках состава", "Проверяем CAS в строке ингредиента конкретного компонента. Сам текст цитаты в двух строках одинаковый."),
    "cas-different-value": ("CAS двух разных веществ", "У веществ разные CAS. При подмене сохраняем заявленный CAS и меняем строку источника."),
}


def esc(value):
    return escape(str(value))


def source_view(document, page, bounds, overlays):
    assert document in DEV_DOCUMENTS
    path = PAGES / Path(document).stem / f"page-{page:03}.jpg"
    crop = source_crop({"projection": {"anchor": {"bbox": bounds}}}, path, lossless_webp=True)
    left, top, right, bottom = crop["window"]
    width, height = crop["width"], crop["height"]
    image = f'<image width="{width}" height="{height}" href="{crop["image"]}"/>'
    rectangles = []
    for role, box in overlays:
        x = (box[0] - left) * width / (right - left)
        y = (box[1] - top) * height / (bottom - top)
        w = (box[2] - box[0]) * width / (right - left)
        h = (box[3] - box[1]) * height / (bottom - top)
        dash = ' stroke-dasharray="6 3"' if role == "reference" else ""
        fill = "#f7b846" if role == "neighbor" else "none"
        rectangles.append(
            f'<rect data-overlay="{role}" x="{x:.4f}" y="{y:.4f}" width="{w:.4f}" height="{h:.4f}"'
            f' fill="{fill}" fill-opacity=".25" stroke="{COLORS[role]}" stroke-width="2"'
            f' vector-effect="non-scaling-stroke"{dash}/>'
        )
    return (f'<svg class="source" width="{width}" height="{height}" viewBox="0 0 {width} {height}"'
            f' role="img" aria-label="{esc(document)}, страница {page}">{image}{"".join(rectangles)}</svg>')


def badge(value):
    status = "pass" if value is True or value == "satisfied" else "fail" if value is False or value == "violated" else esc(value)
    return f'<span class="badge {status}">{status}</span>'


def geometry_view(case, show_open=False):
    document, page = case["document"], case["page"]
    reference = case["reference_box"]
    metrics = case["metrics"]["ocr"]
    main_view = source_view(document, page, case["box"], [
        ("neighbor", case["neighbor_box"]), ("reference", reference), ("candidate", case["box"]),
    ])
    padding = case["whitespace_match"]
    matched = ""
    if padding:
        padding_view = source_view(document, page, padding["box"], [
            ("reference", reference), ("candidate", padding["box"]),
        ])
        matched = (f'<h4>Та же площадь с расширением в пустое место</h4>{padding_view}'
                   f'<p>Покрытие OCR-слов за пределами исходной рамки не увеличилось. '
                   f'IoU {padding["metrics"]["ocr"]["iou"]:.3f} · {badge(padding["criteria"]["ocr_strict"])}</p>')
    return f'''
<details class="card" data-neighbor="{case["id"]}"{" open" if show_open else ""}>
<summary>{esc(document)} · стр. {page} · {esc(", ".join(case["fields"]))}
 · {metrics["area_ratio"]:.2f}× · IoU {metrics["iou"]:.3f} · {badge(case["criteria"]["ocr_strict"])}</summary>
<h4>Рамка захватила соседнюю строку</h4>
{main_view}
<div class="quotes">
<p><strong>Эталон</strong><br>{esc(case["reference_text"])}</p>
<p><strong>Соседнее поле</strong><br>{esc(case["neighbor_text"])}</p>
</div>
<p>Coverage {metrics["coverage"]:.0%} · IoU {metrics["iou"]:.3f} · Площадь {metrics["area_ratio"]:.2f}× от OCR-эталона</p>
<p>{" · ".join(esc(CRITERIA[key]) + " " + badge(value) for key, value in case["criteria"].items())}</p>
{matched}
</details>'''


def owner_view(group, show_open=False):
    title, description = OWNERS[group["id"]]
    document = group["document"]
    cards = []
    for source in group["sources"]:
        header = source_view(document, source["page"], source["header_box"], []) if source["header_box"] else ""
        line = source_view(document, source["page"], source["context_box"], [("candidate", source["box"])])
        claim = source["value"] or source["state"]
        cards.append(f'''
<div class="owner"><h4>{esc(source["owner"])} · стр. {source["page"]}</h4>
{header}{line}<p>Цитата <code>{esc(source["quote"])}</code></p><p>Заявленный ответ <code>{esc(claim)}</code></p></div>''')
    rows = []
    for case in group["pairs"]:
        axes = case["axes"]
        rows.append(
            f'<tr class="{"correct" if case["expected"] else "swap"}">'
            f'<td>{esc(case["requested_owner"])}</td><td>{esc(case["cited_owner"])}</td>'
            + "".join(f'<td>{badge(axes[axis])}</td>' for axis in ("value", "page", "span", "bbox", "support"))
            + f'<td>{badge(case["joint"])}</td></tr>'
        )
    return f'''
<details class="card" data-owner="{group["id"]}"{" open" if show_open else ""}>
<summary>{esc(document)} · {esc(title)}</summary>
<p>{esc(description)}</p>
<div class="owners">{"".join(cards)}</div>
<div class="table"><table>
<thead><tr><th>Спрашиваем про</th><th>Цитируем</th><th>Value</th><th>Page</th><th>Span</th><th>BBox</th><th>Support</th><th>Joint</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div></details>'''


def main():
    raw = SOURCE.read_bytes()
    proof = json.loads((LOG / "verification.json").read_text())
    assert proof["result_sha256"] == sha256(raw).hexdigest()
    data = json.loads(raw)
    assert data["split"] == "dev"
    stats = data["summary"]
    geometry = "".join(geometry_view(case, i == 0) for i, case in enumerate(data["geometry"]))
    ownership = "".join(owner_view(group, group["id"] == "cas-same-value") for group in data["ownership"])
    scores = "".join(
        f'<tr><td>{esc(CRITERIA[key])}</td><td>{count}</td><td>{stats["neighbor_controls"] - count}</td><td>0</td></tr>'
        for key, count in stats["neighbor_pass"].items()
    )
    html = f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>EXP-10 · Рамки у порога и принадлежность цитаты</title>
<style>
:root {{color-scheme:light;--ink:#172a37;--muted:#506673;--line:#d9e4eb;--paper:#f2f6f8}}
* {{box-sizing:border-box}}
body {{margin:0;color:var(--ink);background:var(--paper);font:15px/1.58 system-ui,sans-serif}}
header {{background:#183547;color:white;padding:22px 0}}
.wrap {{max-width:1170px;margin:auto;padding:0 23px}}
h1 {{font-size:clamp(25px,4vw,39px);line-height:1.14;margin:7px 0}}
h2 {{font-size:23px;margin:27px 0 8px}}
h4 {{margin:12px 0 8px}}
p {{margin:8px 0 13px}}
header p {{color:#dcebf2;margin-bottom:0}}
a {{color:#1757a4;text-underline-offset:3px}}
nav,.legend {{display:flex;flex-wrap:wrap;gap:8px 15px;padding:10px 0}}
.legend {{font-size:13px;align-items:center}}
.legend label {{cursor:pointer}}
main {{padding-bottom:40px!important}}
.card,.table {{border:1px solid var(--line);border-radius:8px;background:white;margin:9px 0;min-width:0}}
.card {{padding:10px 15px}}
summary {{cursor:pointer;font-weight:650;overflow-wrap:anywhere}}
.source {{display:block;max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px;background:white}}
.quotes,.owners {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}}
.quotes p,.owner {{padding:9px;background:#f5f8fa;border-radius:6px;overflow-wrap:anywhere}}
.owner .source {{margin:6px 0}}
.badge {{display:inline-block;font:12px/1.4 system-ui,sans-serif;padding:2px 6px;border-radius:5px;background:#eaf1f5;white-space:nowrap}}
.badge.pass {{color:#245c46;background:#e6f2ec}}
.badge.fail {{color:#7d4118;background:#f9ede2}}
.table {{overflow:auto}}
table {{width:100%;border-collapse:collapse;font-size:13px;text-align:left}}
th,td {{padding:7px 9px;border-bottom:1px solid var(--line)}}
th {{background:#eaf1f5}}
tr.swap td:first-child {{border-left:3px solid #d89457}}
.note {{padding:10px 13px;background:#e9f1f5;border-left:3px solid #69899e}}
body.hide-reference [data-overlay=reference],body.hide-candidate [data-overlay=candidate],body.hide-neighbor [data-overlay=neighbor] {{display:none}}
@media(max-width:650px) {{.wrap{{padding-left:12px;padding-right:12px}}.quotes,.owners{{grid-template-columns:1fr}}.card{{padding:9px}}}}
</style></head>
<body><header><div class="wrap"><small>EXP-10 · DEV · КОНТРОЛЬНЫЕ ПРИМЕРЫ</small>
<h1>Рамки у порога и принадлежность цитаты</h1>
<p>Исходные строки SDS, соседние поля и подмены на одной странице.</p></div></header>
<main class="wrap">
<nav aria-label="Разделы"><a href="#geometry">Расширенные рамки</a><a href="#owners">Подмены владельца</a></nav>
<div class="legend" role="group" aria-label="Показываемые рамки">
<label><input type="checkbox" data-show="reference" checked> <span style="color:#168154">Зелёная</span> · OCR-эталон</label>
<label><input type="checkbox" data-show="candidate" checked> <span style="color:#155fc8">Синяя</span> · рамка цитаты</label>
<label><input type="checkbox" data-show="neighbor" checked> <span style="color:#a4550c">Оранжевая</span> · соседняя строка</label>
</div>
<section id="geometry"><h2>Расширенные рамки</h2>
<p>В каждом примере синяя рамка полностью содержит эталон и целую строку про другое поле.
Случаи подобраны около порога IoU. Сводка относится к этим контрольным рамкам.</p>
<div class="table"><table><thead><tr><th>BBox-критерий</th><th>Pass</th><th>Fail</th><th>Unresolved</th></tr></thead>
<tbody>{scores}</tbody></table></div>
<p class="note">В {stats["matched_whitespace"]} примерах можно сравнить две рамки одинаковой площади. Одна захватывает соседнее поле, другая расширяется в пустое место. Их OCR coverage и IoU совпадают.</p>
{geometry}
</section>
<section id="owners"><h2>Подмены на одной странице</h2>
<p>В каждой группе две цитаты относятся к разным объектам. Ответ сохраняется, меняется только предъявленная цитата. Эталон задан для объекта, о котором спрашиваем.</p>
<div class="table"><table><thead><tr><th>Joint при заданном объекте</th><th>Pass</th><th>Fail</th><th>Unresolved</th></tr></thead>
<tbody><tr><td>Правильный объект</td><td>{stats["owner_pairs"]["correct_joint_pass"]}</td><td>0</td><td>0</td></tr>
<tr><td>Подменённый объект</td><td>{stats["owner_pairs"]["wrong_joint_pass"]}</td><td>{stats["owner_pairs"]["wrong"]}</td><td>0</td></tr></tbody></table></div>
<p class="note">Ось Support пропустила {stats["owner_pairs"]["wrong_support_pass"]} из {stats["owner_pairs"]["wrong"]} подмен. В паре с одинаковым CAS совпали и слова цитаты. Различить эти вхождения позволяет рамка в строке нужного компонента.</p>
{ownership}
</section>
</main><script>
for (const input of document.querySelectorAll("[data-show]")) {{
  input.addEventListener("change", () => document.body.classList.toggle("hide-" + input.dataset.show, !input.checked));
}}
</script></body></html>'''
    OUT.write_text(html)
    (LOG / "viewer.json").write_text(json.dumps({
        "html_sha256": sha256(OUT.read_bytes()).hexdigest(), "source_sha256": sha256(raw).hexdigest(),
        "geometry_cases": len(data["geometry"]), "owner_groups": len(data["ownership"]),
    }, indent=2) + "\n")
    print(f"{OUT} · {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
