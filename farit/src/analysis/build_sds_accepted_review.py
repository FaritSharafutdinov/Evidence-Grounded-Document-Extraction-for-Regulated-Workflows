"""Build the offline source-review packet from the pinned selection."""
from base64 import b64encode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

from build_bbox_clipping_viewer import DEV_DOCUMENTS, PAGES, ROOT

OUT = ROOT / "farit/results/sds_accepted_review_20261107"
TEMPLATE = Path(__file__).with_name("sds_accepted_review") / "index.html"
LOG = ROOT / "farit/logs/TASK-046"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    selection_path = OUT / "selection.json"
    manifest_path = OUT / "freeze_manifest.json"
    first_pass_path = OUT / "first_pass.json"
    selection = json.loads(selection_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    notes = json.loads(first_pass_path.read_text())["cases"]
    assert selection["split"] == manifest["split"] == "dev"
    assert digest(selection_path) == manifest["selection_sha256"]
    pages = {}
    displayed = {}
    page_hashes = {}
    for group in ("random", "disputed"):
        for case in selection[group]:
            case_id = case["id"]
            document = case["document"]
            assert document in DEV_DOCUMENTS
            record = notes[case_id]
            if "same_as" in record:
                other_id = record["same_as"]
                original = displayed[other_id]
                assert (document, case["field"]) == (original["document"], original["field"])
                record = notes[other_id]
            page_numbers = sorted(set(record["pages"]).union(
                item["page"] for item in case["citations"] + case["gold"]["targets"]
            ))
            assert page_numbers
            for number in page_numbers:
                key = f"{document}|{number}"
                if key in pages:
                    continue
                path = PAGES / Path(document).stem / f"page-{number:03}.jpg"
                raw = path.read_bytes()
                with Image.open(path) as image:
                    width, height = image.size
                pages[key] = {
                    "image": "data:image/jpeg;base64," + b64encode(raw).decode(),
                    "width": width, "height": height,
                }
                page_hashes[path.relative_to(ROOT).as_posix()] = sha256(raw).hexdigest()
            displayed[case_id] = {
                **case, "group": group, "pages": page_numbers, "first_pass": record,
                "review_key": f"{document}|{case['field']}",
            }
    assert set(notes) == set(displayed)
    counts = {
        "random": len(selection["random"]), "disputed": len(selection["disputed"]),
        "unique": len({case["review_key"] for case in displayed.values()}),
    }
    data = {
        "cases": displayed, "pages": pages, "counts": counts, "sampling": selection["sampling"],
        "pool_size": len(selection["pool"]), "gold_version": manifest["gold_version"],
        "freeze_sha256": digest(manifest_path), "selection_sha256": digest(selection_path),
    }
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = TEMPLATE.read_text()
    assert template.count("@@REVIEW_DATA@@") == 1
    result = OUT / "index.html"
    result.write_text(template.replace("@@REVIEW_DATA@@", packed))
    proof = {
        "html_sha256": digest(result), "selection_sha256": digest(selection_path),
        "first_pass_sha256": digest(first_pass_path), "displayed_cases": counts,
        "page_hashes": page_hashes,
        "random_first_pass": dict(Counter(
            c["first_pass"]["disposition"] for c in displayed.values() if c["group"] == "random"
        )),
    }
    (LOG / "viewer.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(f"{result} · {result.stat().st_size:,} bytes · {len(pages)} unique pages")
    print(json.dumps(proof["random_first_pass"]))


if __name__ == "__main__":
    main()
