"""Build an offline viewer of EXP-09's saved clipping controls."""
from base64 import b64encode
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from math import ceil, floor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "farit/results/bbox_negative_controls_20261105.json"
TEMPLATE = Path(__file__).with_name("bbox_clipping_viewer") / "index.html"
OUT = ROOT / "farit/results/exp09_clipping_viewer_20261106.html"
PAGES = ROOT / "farit/data/bbox_inspector_goldv13/pages"
LOG = ROOT / "farit/logs/TASK-043"
DEV_DOCUMENTS = {f"sds_{n:02}.pdf" for n in range(1, 21)}
CLIPPING = {"clip_left_token", "clip_right_token"}


def source_crop(region, source_image, *, lossless_webp=False):
    reference = region["projection"]["anchor"]["bbox"]
    with Image.open(source_image) as image:
        width, height = image.size
        x0, y0, x1, y1 = reference
        left = max(0, floor((x0 - .035) * width))
        top = max(0, floor((y0 - .012) * height))
        right = min(width, ceil((x1 + .035) * width))
        bottom = min(height, ceil((y1 + .012) * height))
        crop = image.crop((left, top, right, bottom)).convert("RGB")
    output = BytesIO()
    if lossless_webp:
        crop.save(output, format="WEBP", lossless=True, method=4)
    else:
        crop.save(output, format="PNG", optimize=True)
    media_type = "image/webp" if lossless_webp else "image/png"
    return {
        "image": f"data:{media_type};base64," + b64encode(output.getvalue()).decode("ascii"),
        "width": crop.width,
        "height": crop.height,
        "window": [left / width, top / height, right / width, bottom / height],
    }


def has_intersection(first, second):
    return (
        max(first[0], second[0]) < min(first[2], second[2])
        and max(first[1], second[1]) < min(first[3], second[3])
    )


def main():
    source_bytes = SOURCE.read_bytes()
    source_hash = sha256(source_bytes).hexdigest()
    verified = json.loads((ROOT / "farit/logs/TASK-042/verification.json").read_text())
    if verified["result_sha256"] != source_hash:
        raise ValueError("EXP-09 result differs from the independently verified artifact")
    source = json.loads(source_bytes)
    if source["split"] != "dev":
        raise ValueError("Expected development data")

    controls = [row for row in source["geometry_controls"] if row["kind"] in CLIPPING]
    regions = {}
    cases = []
    page_hashes = {}
    for number, control in enumerate(controls, start=1):
        region_id = control["region_id"]
        region = source["regions"][region_id]
        document = region["document"]
        page = region["page"]
        if document not in DEV_DOCUMENTS or (document, page) != (control["document"], control["page"]):
            raise ValueError(f"Invalid control/source binding for {region_id}")
        if region_id not in regions:
            page_path = PAGES / Path(document).stem / f"page-{page:03}.jpg"
            if page_path not in page_hashes:
                page_hashes[page_path] = sha256(page_path.read_bytes()).hexdigest()
            regions[region_id] = {
                "document": document,
                "page": page,
                "text": region["text"],
                "fields": sorted(set(region["uses"])),
                "reference": region["projection"]["anchor"]["bbox"],
                **source_crop(region, page_path),
            }
        omitted = [
            {"text": token["text"], "box": token["bbox"]}
            for token in region["projection"]["tokens"]
            if not has_intersection(control["box"], token["bbox"])
        ]
        if not omitted:
            raise ValueError(f"Control {region_id}/{control['kind']} omits no full token")
        cases.append({
            "id": f"clip-{number:03}",
            "region": region_id,
            "side": "left" if control["kind"] == "clip_left_token" else "right",
            "box": control["box"],
            "omitted": omitted,
            "coverage": control["metrics"]["ocr"]["coverage"],
            "iou": control["metrics"]["ocr"]["iou"],
            "criteria": control["criteria"],
        })

    accepted = sum(case["criteria"]["ocr_strict"] for case in cases)
    counts_by_side = Counter(case["side"] for case in cases)
    assert len(cases) == 208 and accepted == 155 and len(regions) == 104
    assert counts_by_side == {"left": 104, "right": 104}
    assert len({(case["region"], case["side"]) for case in cases}) == len(cases)
    payload = {
        "regions": regions,
        "cases": cases,
        "counts": {"total": len(cases), "accepted": accepted, "rejected": len(cases) - accepted},
        "source_sha256": source_hash,
    }
    packed = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = TEMPLATE.read_text()
    if template.count("@@CLIPPING_DATA@@") != 1:
        raise ValueError("Template must contain exactly one data marker")
    OUT.write_text(template.replace("@@CLIPPING_DATA@@", packed))
    LOG.mkdir(exist_ok=True)
    manifest = {
        "result_path": OUT.relative_to(ROOT).as_posix(),
        "result_sha256": sha256(OUT.read_bytes()).hexdigest(),
        "source_sha256": source_hash,
        "counts": payload["counts"],
        "regions": len(regions),
        "pages": {path.relative_to(ROOT).as_posix(): digest for path, digest in page_hashes.items()},
    }
    (LOG / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{OUT} · {OUT.stat().st_size:,} bytes · {len(cases)} controls")


if __name__ == "__main__":
    main()
