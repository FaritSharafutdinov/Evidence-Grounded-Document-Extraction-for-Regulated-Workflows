# Поиск опоры · два протокола dev

Пересчитано по per_instance с фильтром manifest split = dev. Для каждого бюджета указано число полей, для которых найдены все страницы. Между сериями менялись эталон, веса и скоринг. Сравнения методов допустимы внутри серии.

## 125 полей · EXP-05 · Qwen2.5-7B

| Слой | Метод | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|
| native | naive | 58 | 75 | 87 | 116 | 124 |
| native | bm25 | 44 | 68 | 75 | 90 | 112 |
| native | dense | 41 | 67 | 79 | 100 | 119 |
| native | llm | 88 | 101 | 108 | 114 | 125 |
| ocr | naive | 58 | 75 | 87 | 116 | 124 |
| ocr | bm25 | 45 | 65 | 74 | 89 | 113 |
| ocr | dense | 43 | 65 | 86 | 101 | 119 |
| ocr | llm | 82 | 99 | 107 | 115 | 125 |

## 134 полей · EXP-06 · Qwen3.5-2B v2

| Слой | Метод | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|
| native | naive | 70 | 84 | 96 | 124 | 133 |
| native | bm25 | 48 | 74 | 82 | 97 | 123 |
| native | dense | 47 | 74 | 84 | 103 | 125 |
| native | llm | 49 | 73 | 93 | 108 | 126 |
| ocr | naive | 70 | 84 | 96 | 124 | 133 |
| ocr | bm25 | 50 | 71 | 82 | 96 | 124 |
| ocr | dense | 48 | 72 | 90 | 105 | 125 |
| ocr | llm | 53 | 74 | 88 | 104 | 127 |

Расчёт в farit/src/research_explorer/lessons.py, функция retrieval. Файлы в farit/results/ — bm25_baseline.json, dense_baseline.json, llm_reranker_qwen7b.json, bm25_baseline_goldv13.json, dense_baseline_goldv13.json, llm_reranker_hub_Qwen_Qwen3.5-2B_v2.json.
