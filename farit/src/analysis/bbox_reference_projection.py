"""Prediction-independent OCR projection for frozen development gold targets."""
from dataclasses import asdict
from functools import lru_cache

from sdsbench import textlayer


@lru_cache
def project_target(document, page_number, gold_text, native_box):
    page = textlayer.load(document, textlayer.OCR).page(page_number)
    if page is None:
        return {"status": "missing_page", "candidates": [], "anchor": None, "tokens": []}
    matches = textlayer.find_all_in_page(page, gold_text)
    candidates = [
        {"text": match.text, "start": match.char_start, "end": match.char_end,
         "bbox": match.bbox, "native_iou": textlayer.bbox_iou(match.bbox, native_box)}
        for match in matches
    ]
    overlapping = [i for i, item in enumerate(candidates) if item["native_iou"] > 0]
    if len(overlapping) != 1:
        status = "no_exact_match" if not matches else (
            "no_position_match" if not overlapping else "ambiguous_position"
        )
        return {"status": status, "candidates": candidates, "anchor": None, "tokens": []}
    index = overlapping[0]
    match = matches[index]
    return {
        "status": "mapped_by_position" if len(matches) > 1 else "mapped_unique",
        "candidates": candidates, "anchor": candidates[index],
        "tokens": [asdict(token) for token in page.tokens_in_char_range(match.char_start, match.char_end)],
    }
