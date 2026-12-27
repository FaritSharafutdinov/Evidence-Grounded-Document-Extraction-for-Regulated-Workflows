#!/usr/bin/env python3
"""Dev-only S4 category × slice matrix with explicit denominators and raw rows."""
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
from sdsbench.evaluator import AXES, PASSING, Thresholds, _target_groups, evaluate  # noqa: E402
from sdsbench.ontology import PRODUCT_FIELD_NAMES  # noqa: E402
from sdsbench.schema import PredictionSet  # noqa: E402

KINDS = ("EXPLICIT", "ONTOLOGY", "COMPOSITION_IMPLIED", "ABSENT")
METHODS = tuple(f"M{i}" for i in range(1, 7))
LAYERS = ("native", "ocr")
OUT = ROOT / "farit/results/s4_slice_matrix_goldv13"
DIMENSIONS = {
    "all": ("all",),
    "targets_bucket": ("0", "1", "2+"),
    "pages_bucket": ("0", "1", "2+"),
    "requirement": ("no_evidence", "one_span", "multiple_spans", "registry_unresolved"),
    "gold_state": ("PRESENT", "NOT_APPLICABLE", "NO_DATA", "NOT_STATED"),
    "field": tuple(PRODUCT_FIELD_NAMES),
    "gold_ambiguous": (False, True),
}


def bucket(n):
    return str(n) if n < 2 else "2+"


def digest(payload):
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def aggregate(rows):
    return {
        "n": len(rows), "n_documents": len({r["document"] for r in rows}),
        "answer_pass": sum(r["answer_pass"] for r in rows),
        "answer_localization_pass": sum(r["answer_localization_pass"] for r in rows),
        "joint_pass": sum(r["joint_pass"] for r in rows),
        "axes": {
            a: {"statuses": {s: sum(r["axes"][a] == s for r in rows)
                              for s in ("satisfied", "violated", "undecidable", "n/a")},
                "applicable": sum(r["axes"][a] != "n/a" for r in rows)}
            for a in AXES
        },
    }


def main():
    gold = annotations.load_gold(split="dev")
    assert len(gold) == 20 and all(d.split == "dev" for d in gold)
    names = {d.document for d in gold}
    fields = {}
    for doc in gold:
        for name in PRODUCT_FIELD_NAMES:
            f = doc.fields[name]
            targets = f.gold_targets
            groups, described = _target_groups(f)
            if not targets:
                requirement, minimum = "no_evidence", 0
            elif f.derivation.is_derived and not described:
                requirement, minimum = "registry_unresolved", None
            else:
                minimum = sum(g.minimum for g in groups)
                requirement = "one_span" if minimum == 1 else "multiple_spans"
            pages = sorted({t.page for t in targets})
            fields[doc.document, name] = {
                "document": doc.document, "field": name,
                "kind": f.derivation.value, "gold_state": f.state.value,
                "gold_value": f.value, "gold_rule": f.rule,
                "gold_ambiguous": f.ambiguous, "gold_note": f.note,
                "n_targets": len(targets), "targets_bucket": bucket(len(targets)),
                "gold_pages": pages, "pages_bucket": bucket(len(pages)),
                "requirement": requirement, "minimum_spans_by_registry": minimum,
                "registry_described": described if targets else None,
                "gold_targets": [{"page": t.page, "text": t.text} for t in targets],
            }
    assert len(fields) == 140
    assert Counter(f["kind"] for f in fields.values()) == dict(EXPLICIT=91, ONTOLOGY=39, COMPOSITION_IMPLIED=4, ABSENT=6)
    old = json.loads((ROOT / "farit/results/s4_battery_goldv13.json").read_text())
    fingerprints = {}
    rows = []
    for layer in LAYERS:
        for method in METHODS:
            path = ROOT / f"farit/data/predictions/s4_{method}_{layer}.json"
            fingerprints[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
            predictions = PredictionSet.load(path)
            assert predictions.split == "dev" and set(predictions.document_names) == names
            summary = evaluate(gold, predictions)
            assert len(summary.instances) == 140 and len(summary.evidence_bearing) == 134
            for i in summary.instances:
                info = fields[i.document, i.field]
                assert info["kind"] == i.gold_derivation
                answer = i.conjunction_of(("state", "value"))
                located = i.conjunction_of(("state", "value", "page", "span", "bbox"))
                rows.append({**info, "method": method, "layer": layer,
                    "axes": i.axes, "answer_pass": answer,
                    "answer_localization_pass": located, "joint_pass": i.joint_correct,
                    "predicted_state": i.predicted_state.value if i.predicted_state else None,
                    "predicted_value": i.predicted_value,
                    "predicted_derivation": i.predicted_derivation, "predicted_rule": i.predicted_rule,
                    "predicted_page": i.predicted_page, "predicted_evidence": i.predicted_evidence,
                    "verbatim": i.verbatim, "support_note": i.support_note,
                    "note": i.note,
                    "failed_axes": [a for a in AXES if i.axes[a] not in PASSING],
                    "failure_stage": "answer" if not answer else "localization" if not located else "remaining_checks" if not i.joint_correct else "passed",
                })
            assert abs(summary.joint_rate() - old["methods"][f"{method}/{layer}"]["joint_all"]) < 1e-12
    assert len(rows) == 1680
    aggregates = []
    for method in METHODS:
        for layer in LAYERS:
            for kind in KINDS:
                base = [r for r in rows if (r["method"], r["layer"], r["kind"]) == (method, layer, kind)]
                for dimension, values in DIMENSIONS.items():
                    for value in values:
                        selected = base if dimension == "all" else [r for r in base if r[dimension] == value]
                        aggregates.append({"method": method, "layer": layer, "kind": kind,
                            "slice_dimension": dimension, "slice_value": value, **aggregate(selected)})
    codes = ("farit/src/analysis/s4_slice_matrix.py", "farit/src/analysis/s4_slice_view.html", "farit/src/analysis/s4_slice_view.js",
             "sdsbench/evaluator.py", "sdsbench/annotations.py", "sdsbench/textlayer.py",
             "sdsbench/schema.py", "sdsbench/matching.py", "sdsbench/ontology.py", "sdsbench/derivation.py")
    for code in codes:
        fingerprints[code] = hashlib.sha256((ROOT / code).read_bytes()).hexdigest()
    result = {
        "configuration": {"split": "dev", "gold": "v1.3", "thresholds": asdict(Thresholds()),
            "n_fields": 140, "n_documents": 20, "n_evaluations": len(rows),
            "resolved_dev_payload_sha256": digest([asdict(d) for d in sorted(gold, key=lambda d: d.document)]),
            "input_sha256": fingerprints,
            "scope": "Rescore saved canonical predictions with inherited evaluator; no fresh inference, no causal or human gold validation."},
        "gold_fields": list(fields.values()), "rows": rows, "aggregates": aggregates,
    }
    OUT.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    # Empty cells are not failures; print no percentage for n=0.
    def fraction(hits, n):
        return f"{hits}/{n} ({100*hits/n:.1f}%)" if n else "— (n=0)"
    lines = ["# S4: четыре категории gold и подробные срезы", "",
        "Dev, gold v1.3, canonical saved predictions M1–M6, native/OCR. Все пороги исходного strict evaluator сохранены. Таблица для диагностики: доли относятся к текущему gold и этой выборке, не доказывают причину ошибки или качество рассуждения вообще.", "",
        "[Открыть таблицу с фильтрами и просмотром instances](s4_slice_matrix_goldv13.html). Машиночитаемый источник: соседний JSON.", "",
        "M1 — все поля за проход; M2 — отдельные поля; M3 — проверка цитат M1 с контекстом; M4 — правила без LLM; M5 — простой verifier для M1; M6 — отдельные поля с section routing.", "",
        "## Состав выборки до сравнения методов", "",
        "| Gold kind | Поля | Документы | 0 / 1 / 2+ targets | 0 / 1 / 2+ gold pages | Registry: не требуется / один / несколько / не описано |",
        "|---|---:|---:|---|---|---|"]
    for kind in KINDS:
        group = [f for f in fields.values() if f["kind"] == kind]
        tc = Counter(f["targets_bucket"] for f in group)
        pc = Counter(f["pages_bucket"] for f in group)
        rc = Counter(f["requirement"] for f in group)
        lines.append(f"| {kind} | {len(group)} | {len({f['document'] for f in group})} | {tc['0']} / {tc['1']} / {tc['2+']} | {pc['0']} / {pc['1']} / {pc['2+']} | {rc['no_evidence']} / {rc['one_span']} / {rc['multiple_spans']} / {rc['registry_unresolved']} |")
    lines += ["", "### Как читать", "",
        "- Targets — число записанных фрагментов; они могут быть альтернативами. Это не число обязательных предпосылок.",
        "- Gold pages — число страниц среди записанных допустимых фрагментов. Несколько страниц не означают, что для доказательства обязательно нужны все эти страницы.",
        "- Registry requirement — минимальное число фрагментов по группам ролей действующего evaluator. Неописанное premise set означает fallback, не автоматический дефект gold. Это описание программы, а не химическая экспертиза.",
        "- Ответ = state+value; ответ+локализация = state+value+page+span+bbox; strict = все семь осей. Эти показатели накопительные, n/a нейтрален для conjunction.",
        "- Отдельные per-axis rates в интерактивной таблице имеют собственный applicable denominator; n/a и undecidable показаны отдельно.",
        "- Число документов важно: несколько полей одного SDS зависимы. Малый n и совпадение с gold не дают общей оценки способности модели рассуждать.",
        "- Gold ambiguity/registry flags — сигналы проверки. Отсутствие флага не означает, что разметка уже проверена человеком.",
        "- Многомерные фильтры пересекаются. Складывать строки разных срезов как независимые группы нельзя.", ""]
    # Readable main tables with both answer and strict figures.
    structural = ("all", "targets_bucket", "pages_bucket", "requirement")
    for kind in KINDS:
        for layer in LAYERS:
            lines += [f"## {kind} / {layer}", "",
                "В ячейке **ответ → strict**: числители / общий знаменатель. Другие оси и произвольные пересечения доступны в HTML/JSON.", "",
                "| Срез | n | Док. | " + " | ".join(METHODS) + " |",
                "|---|---:|---:|" + "---:|" * len(METHODS)]
            for dimension in structural:
                for value in DIMENSIONS[dimension]:
                    cells = [a for a in aggregates if a["kind"] == kind and a["layer"] == layer and a["slice_dimension"] == dimension and a["slice_value"] == value]
                    n = cells[0]["n"]
                    if not n:
                        continue
                    label = "Все" if dimension == "all" else f"{dimension}={value}"
                    vals = [f"{a['answer_pass']}/{n} → {a['joint_pass']}/{n}" for a in cells]
                    lines.append(f"| {label} | {n} | {cells[0]['n_documents']} | " + " | ".join(vals) + " |")
            lines.append("")
    lines += ["## Быстрая сводка всех категорий", "",
        "| Метод / слой | EXPLICIT strict | ONTOLOGY strict | COMPOSITION_IMPLIED strict | ABSENT strict |",
        "|---|---:|---:|---:|---:|"]
    for layer in LAYERS:
        for method in METHODS:
            vals = []
            for kind in KINDS:
                a = next(a for a in aggregates if a["kind"] == kind and a["layer"] == layer and a["method"] == method and a["slice_dimension"] == "all")
                vals.append(fraction(a["joint_pass"], a["n"]))
            lines.append(f"| {method}/{layer} | " + " | ".join(vals) + " |")
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n")
    template = (ROOT / "farit/src/analysis/s4_slice_view.html").read_text()
    packed = json.dumps({"rows": rows, "configuration": result["configuration"]}, ensure_ascii=False).replace("<", "\\u003c")
    view_script = (ROOT / "farit/src/analysis/s4_slice_view.js").read_text()
    OUT.with_suffix(".html").write_text(template.replace("__MATRIX_DATA__", packed).replace("__MATRIX_SCRIPT__", view_script))
    print(json.dumps({"fields": len(fields), "rows": len(rows), "aggregates": len(aggregates),
        "kind_counts": dict(Counter(f["kind"] for f in fields.values()))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
