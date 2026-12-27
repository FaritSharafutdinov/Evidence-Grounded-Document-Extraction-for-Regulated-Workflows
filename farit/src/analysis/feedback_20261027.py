#!/usr/bin/env python3
"""Dev-only rescore for professor's 2026-10-27 feedback; never edits old outputs."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sdsbench import annotations  # noqa: E402
from sdsbench.evaluator import AXES, PASSING, Thresholds, evaluate  # noqa: E402
from sdsbench.ontology import PRODUCT_FIELD_NAMES  # noqa: E402
from sdsbench.schema import PredictionSet  # noqa: E402
from sdsbench.textlayer import bbox_containment, bbox_iou  # noqa: E402

OUT = ROOT / "farit/results/feedback_20261027"
METHODS = [f"M{i}" for i in range(1, 7)]
LAYERS = ("native", "ocr")
KINDS = ("EXPLICIT", "ONTOLOGY", "COMPOSITION_IMPLIED", "ABSENT")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    gold = annotations.load_gold(split="dev")
    documents = {d.document for d in gold}
    assert len(documents) == 20
    assert all(d.split == "dev" for d in gold)
    source = ROOT / "farit/results/s5_cases.json"
    selection = json.loads(source.read_text())["cases"]
    assert len(selection) == 24
    hashes = {str(source.relative_to(ROOT)): sha(source)}
    for relative in ("farit/src/analysis/feedback_20261027.py", "sdsbench/evaluator.py",
                     "sdsbench/annotations.py", "sdsbench/schema.py", "sdsbench/textlayer.py",
                     "sdsbench/matching.py", "sdsbench/ontology.py", "sdsbench/derivation.py"):
        hashes[relative] = sha(ROOT / relative)
    resolved_dev_digest = hashlib.sha256(json.dumps(
        [asdict(d) for d in sorted(gold, key=lambda d: d.document)],
        ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    # Hash only dev source annotations: no audit document analysis.
    for name in sorted(documents):
        path = ROOT / "data/annotations/source" / name.replace(".pdf", ".json")
        hashes[str(path.relative_to(ROOT))] = sha(path)
    cells, metrics, diagnostics = {}, {}, {}
    for layer in LAYERS:
        for method in METHODS:
            path = ROOT / f"farit/data/predictions/s4_{method}_{layer}.json"
            hashes[str(path.relative_to(ROOT))] = sha(path)
            predictions = PredictionSet.load(path)
            assert predictions.split == "dev"
            assert set(predictions.document_names) == documents
            summary = evaluate(gold, predictions)
            assert len(summary.instances) == 140
            assert len(summary.evidence_bearing) == 134
            # Sensitivity analysis only; strict original metric is the headline.
            relaxed = evaluate(gold, predictions, thresholds=Thresholds(bbox_coverage=0.5))
            rows = {}
            for item, alt in zip(summary.instances, relaxed.instances):
                assert (item.document, item.field) == (alt.document, alt.field)
                row = asdict(item)
                row["joint"] = item.joint_correct
                row["no_bbox"] = item.conjunction_of([a for a in AXES if a != "bbox"])
                row["bbox_coverage_05_joint"] = alt.joint_correct
                row["failed_axes"] = [a for a in AXES if item.axes[a] not in PASSING]
                rows[(item.document, item.field)] = row
            cells[method, layer] = rows
            key = f"{method}/{layer}"
            metrics[key] = {}
            for kind in KINDS:
                subset = [i for i in summary.instances if i.gold_derivation == kind]
                metrics[key][kind] = {
                    "n": len(subset), "joint_pass": sum(i.joint_correct for i in subset),
                    "state_pass": sum(i.axes["state"] in PASSING for i in subset),
                    "joint_rate": sum(i.joint_correct for i in subset) / len(subset),
                }
            diagnostics[key] = {
                metric: sum(r[metric] for r in rows.values())
                for metric in ("joint", "no_bbox", "bbox_coverage_05_joint")
            }
    cases = []
    for old in selection:
        pair = old["document"], old["field"]
        assert pair[0] in documents and pair[1] in PRODUCT_FIELD_NAMES
        per_layer = {layer: {m: cells[m, layer][pair] for m in METHODS} for layer in LAYERS}
        solvers = {
            metric: {layer: [m for m in METHODS if per_layer[layer][m][metric]] for layer in LAYERS}
            for metric in ("joint", "no_bbox", "bbox_coverage_05_joint")
        }
        common = [m for m in METHODS if all(per_layer[l][m]["joint"] for l in LAYERS)]
        assert common == old["solved_by"]
        cases.append({
            "case_id": old["case_id"], "document": pair[0], "field": pair[1],
            "old_category": old["taxonomy"], "gold": old["gold"],
            "same_method_both_layers": common, "solvers": solvers, "per_layer": per_layer,
        })
    totals = {
        "strict_unsolved_by_layer": {
            layer: [c["case_id"] for c in cases if not c["solvers"]["joint"][layer]] for layer in LAYERS
        },
        "no_bbox_unsolved_by_layer": {
            layer: [c["case_id"] for c in cases if not c["solvers"]["no_bbox"][layer]] for layer in LAYERS
        },
        "coverage05_unsolved_by_layer": {
            layer: [c["case_id"] for c in cases if not c["solvers"]["bbox_coverage_05_joint"][layer]] for layer in LAYERS
        },
        "old_unsolved": [c["case_id"] for c in cases if not c["same_method_both_layers"]],
        "no_strict_solver_on_either_layer": [
            c["case_id"] for c in cases if not any(c["solvers"]["joint"].values())
        ],
    }
    counts = Counter(r["gold_derivation"] for r in cells["M1", "native"].values())
    assert counts == {"EXPLICIT": 91, "ONTOLOGY": 39, "COMPOSITION_IMPLIED": 4, "ABSENT": 6}
    # Same-fragment native vs OCR box audit; diagnostic on seven cases, not
    # a replacement whole-corpus evaluator. OCR references are corpus mappings.
    corpus_path = ROOT / "farit/data/corpus/gold_evidence.jsonl"
    corpus = {}
    for line in corpus_path.read_text().splitlines():
        row = json.loads(line)
        if row.get("split") == "dev" and row.get("field") in PRODUCT_FIELD_NAMES:
            corpus[row["document"], row["field"]] = row
    dev_corpus_digest = hashlib.sha256(json.dumps(
        [corpus[k] for k in sorted(corpus)], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    layer_boxes = []
    ocr_rules = PredictionSet.load(ROOT / "farit/data/predictions/s4_M4_ocr.json").by_document()
    for c in cases:
        if c["case_id"] not in (8, 13, 14, 15, 20, 22, 23):
            continue
        pair = c["document"], c["field"]
        cited = ocr_rules[pair[0]].fields[pair[1]].cited_spans[0]
        candidates = [e for e in corpus[pair]["evidence_set"] if e["page"] == cited.page]
        target = max(candidates, key=lambda e: bbox_iou(tuple(cited.bbox), tuple(e["bbox"])))
        assert target["ocr_exact"] and target["ocr_bbox"]
        cov, _ = bbox_containment(tuple(cited.bbox), tuple(target["ocr_bbox"]))
        iou = bbox_iou(tuple(cited.bbox), tuple(target["ocr_bbox"]))
        layer_boxes.append({"case_id": c["case_id"], "document": pair[0], "field": pair[1],
            "method": "M4", "page": cited.page, "quote": cited.text,
            "native_gold_box": target["bbox"], "ocr_reference_box": target["ocr_bbox"],
            "predicted_ocr_box": cited.bbox, "ocr_exact_mapping": target["ocr_exact"],
            "coverage_against_ocr_reference": cov, "iou_against_ocr_reference": iou,
            "same_box_as_ocr_reference": list(cited.bbox) == target["ocr_bbox"]})
    result = {
        "configuration": {"split": "dev", "gold": "v1.3", "selection": "fixed original 24 S5 cases",
            "strict_thresholds": asdict(Thresholds()),
            "sensitivity": "bbox coverage 0.5 only; and omit bbox axis (ablation); not replacement metrics",
            "resolved_dev_payload_sha256": resolved_dev_digest,
            "dev_corpus_product_fields_payload_sha256": dev_corpus_digest,
            "input_sha256": hashes},
        "category_counts": dict(counts), "metrics": metrics,
        "all_dev_diagnostics": diagnostics, "case_summary": totals,
        "seven_cases_layer_box_audit": layer_boxes, "cases": cases,
    }
    OUT.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    lines = ["# Пересчёт по замечаниям профессора от 27 октября", "",
        "Рабочий анализ, dev only, gold v1.3. Повторная оценка сохранённых ответов; нового inference нет.",
        "Состав исходных 24 кейсов сохранён. Это выборка для диагностики, не оценка частоты ошибок во всём корпусе.", "",
        "## 1. Разные категории gold вместо общей группы derived", "",
        "В каждой ячейке: строгий joint = прошли / всего (процент). ABSENT не является выводом из состава.", "",
        "| Метод / слой | EXPLICIT | ONTOLOGY | COMPOSITION_IMPLIED | ABSENT |",
        "|---|---:|---:|---:|---:|"]
    for key, kinds in metrics.items():
        values = [f"{kinds[k]['joint_pass']}/{kinds[k]['n']} ({100*kinds[k]['joint_rate']:.1f}%)" for k in KINDS]
        lines.append("| " + " | ".join([key] + values) + " |")
    lines += ["", "ONTOLOGY — применение правила к форме продукта. COMPOSITION_IMPLIED — метка в gold; её корректность для отдельных случаев оспаривается. Четыре instances не равны четырём подтверждённым тестам сложного рассуждения.", "",
        "## 2. Строгие результаты исходных кейсов по слоям", "",
        "В таблице указаны методы, прошедшие joint; — означает, что ни один из шести методов его не прошёл.", "",
        "| Кейс | Документ / поле | native | OCR | Один метод прошёл оба слоя |", "|---|---|---|---|---|"]
    for c in cases:
        fmt = lambda ms: ", ".join(ms) or "—"
        lines.append(f"| {c['case_id']} | {c['document']} / {c['field']} | {fmt(c['solvers']['joint']['native'])} | {fmt(c['solvers']['joint']['ocr'])} | {fmt(c['same_method_both_layers'])} |")
    lines += ["", f"Строго не решены на native: {totals['strict_unsolved_by_layer']['native']}.",
        f"Строго не решены на OCR: {totals['strict_unsolved_by_layer']['ocr']}.",
        f"Нет решателя ни на одном слое: {totals['no_strict_solver_on_either_layer']}.",
        f"Прежнее условие «один метод должен решить оба слоя»: нерешённые {totals['old_unsolved']}.", "",
        "## 3. Чувствительность к bbox — только диагностика", "",
        "Исходный strict joint сохранён. Без bbox — абляция, которая перестаёт требовать правильную рамку. Coverage 0.5 — диагностический пересчёт с прежним bbox IoU 0.5 и всеми остальными требованиями. Уменьшение числа ошибок здесь не доказывает семантическую правильность или дефект исходного порога.", "",
        "| Кейс | native strict → coverage 0.5 → без bbox | OCR strict → coverage 0.5 → без bbox |",
        "|---|---|---|"]
    for c in cases:
        if c["same_method_both_layers"]:
            continue
        vals = [" → ".join("да" if c["solvers"][metric][layer] else "нет" for metric in ("joint", "bbox_coverage_05_joint", "no_bbox")) for layer in LAYERS]
        lines.append(f"| {c['case_id']} | {vals[0]} | {vals[1]} |")
    lines += ["", f"Без bbox не решены: native {totals['no_bbox_unsolved_by_layer']['native']}; OCR {totals['no_bbox_unsolved_by_layer']['ocr']}.",
        f"При диагностическом coverage 0.5 не решены: native {totals['coverage05_unsolved_by_layer']['native']}; OCR {totals['coverage05_unsolved_by_layer']['ocr']}.", "",
        "## 4. Сопоставление рамок одного фрагмента в разных слоях", "",
        "Для семи OCR-only кейсов отдельно сравнили рамку M4 с OCR-рамкой соответствующего gold-фрагмента из corpus mapping. Это не новая независимая разметка: OCR-reference и predictions используют общий textlayer. Сравнение показывает происхождение расхождения координат, но не является независимым доказательством качества локализации.", "",
        "| Кейс | Рамка M4 совпала с OCR reference | Coverage / IoU относительно OCR reference |",
        "|---|---|---|"]
    for b in layer_boxes:
        lines.append(f"| {b['case_id']} | {b['same_box_as_ocr_reference']} | {b['coverage_against_ocr_reference']:.4f} / {b['iou_against_ocr_reference']:.4f} |")
    lines += ["", "Визуальные crops: `farit/logs/TASK-024/case-N-bbox.png`; красная рамка — native gold, синяя — OCR prediction M4. Это семь field cases, но не семь независимых документов; кейсы 14 и 23 используют один фрагмент.", "",
        "Все per-instance оценки, цитаты и хеши входов — в соседнем JSON. Gold и старые результаты не изменялись."]
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"counts": dict(counts), "case_summary": totals}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
