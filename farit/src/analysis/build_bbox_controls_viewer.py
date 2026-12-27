"""Build an offline browser for the non-clipping controls of EXP-09."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from build_bbox_clipping_viewer import DEV_DOCUMENTS, PAGES, ROOT, SOURCE, source_crop

sys.path.insert(0, str(ROOT))
from sdsbench import textlayer  # noqa: E402

OUT = ROOT / "farit/results/exp09_negative_controls_viewer_20261106.html"
TEMPLATE = Path(__file__).with_name("bbox_controls_viewer") / "index.html"
LOG = ROOT / "farit/logs/TASK-044"
COMPONENTS = {"Part A": 8, "Part B": 19}


def tally(values):
    counts = Counter(values)
    return {"pass": counts[True], "fail": counts[False], "unresolved": counts[None]}


def axes_result(value):
    return {
        "satisfied": True, "n/a": True, "violated": False, "undecidable": False,
        "unresolved_reference": None,
    }[value]


def prepare(source):
    crops = {}
    page_hashes = {}

    def crop(document, page, box):
        if document not in DEV_DOCUMENTS:
            raise ValueError(f"Not a dev document: {document}")
        key = f"{document}|{page}|" + ",".join(str(point) for point in box)
        if key not in crops:
            path = PAGES / Path(document).stem / f"page-{page:03}.jpg"
            if path not in page_hashes:
                page_hashes[path] = sha256(path.read_bytes()).hexdigest()
            region = {"projection": {"anchor": {"bbox": box}}}
            crops[key] = {
                "document": document, "page": page,
                **source_crop(region, path, lossless_webp=True),
            }
        return key

    negations = []
    for n, row in enumerate(source["negation_controls"], 1):
        negations.append({
            **row, "id": f"neg-{n:03}", "image": crop(row["document"], row["page"], row["box"]),
        })

    oversized = []
    for row in source["geometry_controls"]:
        if row["kind"] != "oversized":
            continue
        region = source["regions"][row["region_id"]]
        assert (row["document"], row["page"]) == (region["document"], region["page"])
        oversized.append({
            **row, "id": f"large-{len(oversized) + 1:03}",
            "reference": region["projection"]["anchor"]["bbox"],
            "fields": sorted(set(region["uses"])),
            "image": crop(row["document"], row["page"], row["box"]),
        })

    owner_document = "sds_18.pdf"
    owner_field = next(row for row in source["rows"]
                       if row["document"] == owner_document and row["field"] == "flash_point")
    targets = {t["page"]: t for group in owner_field["groups"] for t in group["targets"]}
    parts = {}
    for owner, page_number in COMPONENTS.items():
        box = targets[page_number]["projection"]["anchor"]["bbox"]
        page = textlayer.load(owner_document, textlayer.NATIVE).page(page_number)
        header = page.text.splitlines()[0]
        assert owner in header
        anchors = textlayer.find_all_in_page(page, header)
        assert len(anchors) == 1 and anchors[0].bbox
        parts[owner] = {
            "page": page_number, "header": header, "box": box,
            "header_image": crop(owner_document, page_number, anchors[0].bbox),
            "line_image": crop(owner_document, page_number, box),
        }
    owners = []
    for n, row in enumerate(source["ownership_controls"], 1):
        assert row["document"] == owner_document and row["page"] == COMPONENTS[row["cited_owner"]]
        owners.append({**row, "id": f"owner-{n:03}"})

    clips = [row for row in source["geometry_controls"] if row["kind"] in {"clip_left_token", "clip_right_token"}]
    wrong = [row for row in owners if not row["expected"]]
    same = [row for row in owners if row["expected"]]
    assert (len(clips), len(negations), len(wrong), len(same), len(oversized)) == (208, 14, 2, 2, 106)
    stats = {
        "clip": [
            ("BBox по OCR-эталону", tally(row["criteria"]["ocr_strict"] for row in clips)),
        ],
        "negation": [
            ("BBox по OCR-эталону", tally(axes_result(row["axes"]["bbox"]) for row in negations)),
            ("Полный ответ · joint", tally(row["joint"] for row in negations)),
        ],
        "owner": [
            ("Две подмены · bbox с эталоном нужного компонента", tally(axes_result(row["scoped_axes"]["bbox"]) for row in wrong)),
            ("Две подмены · joint с эталоном нужного компонента", tally(row["scoped_joint"] for row in wrong)),
            ("Две подмены · joint по текущему gold комплекта", tally(row["current_kit_gold_joint"] for row in wrong)),
            ("Две пары с правильным компонентом · joint", tally(row["scoped_joint"] for row in same)),
        ],
        "oversized": [
            ("BBox по OCR-эталону", tally(row["criteria"]["ocr_strict"] for row in oversized)),
        ],
    }
    return {
        "cases": {"negation": negations, "owner": owners, "oversized": oversized},
        "crops": crops, "parts": parts, "stats": stats,
        "counts": {"clip": len(clips), "negation": len(negations), "owner": len(owners), "oversized": len(oversized)},
    }, page_hashes


def main():
    raw = SOURCE.read_bytes()
    digest = sha256(raw).hexdigest()
    verified = json.loads((ROOT / "farit/logs/TASK-042/verification.json").read_text())
    assert digest == verified["result_sha256"]
    source = json.loads(raw)
    assert source["split"] == "dev"
    data, pages = prepare(source)
    data["source_sha256"] = digest
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = TEMPLATE.read_text()
    assert template.count("@@CONTROLS_DATA@@") == 1
    OUT.write_text(template.replace("@@CONTROLS_DATA@@", packed))
    (LOG / "build.json").write_text(json.dumps({
        "artifact_sha256": sha256(OUT.read_bytes()).hexdigest(), "source_sha256": digest,
        "counts": data["counts"], "statistics": data["stats"], "crops": len(data["crops"]),
        "pages": {path.relative_to(ROOT).as_posix(): value for path, value in pages.items()},
    }, indent=2, ensure_ascii=False) + "\n")
    print(f"{OUT} · {OUT.stat().st_size:,} bytes · {len(data['crops'])} source crops")


if __name__ == "__main__":
    main()
