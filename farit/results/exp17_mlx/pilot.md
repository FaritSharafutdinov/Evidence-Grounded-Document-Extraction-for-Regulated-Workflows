# EXP-17 · MLX 4-bit (dev) · pilot

Отдельный прогон Qwen3.5-2B на Mac. P0 — исходный пример смеси, P1 — заполнители, P2 — пример вещества с синтетическими значениями. Все три варианта заново запущены на одних весах. Сравнение с bf16 требует отдельного прогона.

## Результаты

SV — состояние и значение по оценщику, Joint — все семь осей. Плюс и минус показывают исправления и потери SV относительно местного P0 на тех же полях. Δ ответа учитывает любое изменение пары, включая разное написание. Группы пересекаются. В отсутствие ответа начисляется ошибка. Дополнительный срез matched оставляет только документы, где на данном слое удалось разобрать все три ответа. Это анализ чувствительности к сбоям, а не замена основной оценки.

|Слой|Группа|Промпт|N|SV|Joint|+|−|Δ ответа|N/A|
|---|---|---|---|---|---|---|---|---|---|
|native|Все поля|P0|35|16|6|0|0|0|15|
|native|Все поля|P1|35|21|10|5|0|8|9|
|native|Все поля|P2|35|26|11|10|0|16|6|
|ocr|Все поля|P0|35|16|3|0|0|0|15|
|ocr|Все поля|P1|35|22|4|6|0|9|9|
|ocr|Все поля|P2|35|25|4|9|0|15|6|
|native|Все три ответа разобраны|P0|35|16|6|0|0|0|15|
|native|Все три ответа разобраны|P1|35|21|10|5|0|8|9|
|native|Все три ответа разобраны|P2|35|26|11|10|0|16|6|
|ocr|Все три ответа разобраны|P0|35|16|3|0|0|0|15|
|ocr|Все три ответа разобраны|P1|35|22|4|6|0|9|9|
|ocr|Все три ответа разобраны|P2|35|25|4|9|0|15|6|
|native|Пять пропусков EXP-16|P0|5|0|0|0|0|0|5|
|native|Пять пропусков EXP-16|P1|5|2|1|2|0|3|2|
|native|Пять пропусков EXP-16|P2|5|4|1|4|0|5|0|
|ocr|Пять пропусков EXP-16|P0|5|0|0|0|0|0|5|
|ocr|Пять пропусков EXP-16|P1|5|2|0|2|0|3|2|
|ocr|Пять пропусков EXP-16|P2|5|3|0|3|0|5|0|
|native|Положительный контроль|P0|3|0|0|0|0|0|3|
|native|Положительный контроль|P1|3|3|3|3|0|3|0|
|native|Положительный контроль|P2|3|3|3|3|0|3|0|
|ocr|Положительный контроль|P0|3|0|0|0|0|0|3|
|ocr|Положительный контроль|P1|3|3|1|3|0|3|0|
|ocr|Положительный контроль|P2|3|3|1|3|0|3|0|
|native|Отсутствующие идентификаторы|P0|4|0|0|0|0|0|4|
|native|Отсутствующие идентификаторы|P1|4|0|0|0|0|0|4|
|native|Отсутствующие идентификаторы|P2|4|0|0|0|0|1|3|
|ocr|Отсутствующие идентификаторы|P0|4|0|0|0|0|0|4|
|ocr|Отсутствующие идентификаторы|P1|4|0|0|0|0|0|4|
|ocr|Отсутствующие идентификаторы|P2|4|0|0|0|0|1|3|
|native|Форма продукта|P0|5|2|0|0|0|0|0|
|native|Форма продукта|P1|5|2|0|0|0|2|0|
|native|Форма продукта|P2|5|4|0|2|0|3|0|
|ocr|Форма продукта|P0|5|2|0|0|0|0|0|
|ocr|Форма продукта|P1|5|3|0|1|0|3|0|
|ocr|Форма продукта|P2|5|4|0|2|0|3|0|
|native|Все идентификаторы|P0|15|3|0|0|0|0|15|
|native|Все идентификаторы|P1|15|8|4|5|0|6|9|
|native|Все идентификаторы|P2|15|10|4|7|0|9|6|
|ocr|Все идентификаторы|P0|15|3|0|0|0|0|15|
|ocr|Все идентификаторы|P1|15|8|1|5|0|6|9|
|ocr|Все идентификаторы|P2|15|9|1|6|0|9|6|
|native|Остальные идентификаторы|P0|3|3|0|0|0|0|3|
|native|Остальные идентификаторы|P1|3|3|0|0|0|0|3|
|native|Остальные идентификаторы|P2|3|3|0|0|0|0|3|
|ocr|Остальные идентификаторы|P0|3|3|0|0|0|0|3|
|ocr|Остальные идентификаторы|P1|3|3|0|0|0|0|3|
|ocr|Остальные идентификаторы|P2|3|3|0|0|0|0|3|
|native|Идентификаторы смесей|P0|3|3|0|0|0|0|3|
|native|Идентификаторы смесей|P1|3|3|0|0|0|0|3|
|native|Идентификаторы смесей|P2|3|3|0|0|0|0|3|
|ocr|Идентификаторы смесей|P0|3|3|0|0|0|0|3|
|ocr|Идентификаторы смесей|P1|3|3|0|0|0|0|3|
|ocr|Идентификаторы смесей|P2|3|3|0|0|0|0|3|
|native|Название, поставщик, вспышка|P0|15|11|6|0|0|0|0|
|native|Название, поставщик, вспышка|P1|15|11|6|0|0|0|0|
|native|Название, поставщик, вспышка|P2|15|12|7|1|0|4|0|
|ocr|Название, поставщик, вспышка|P0|15|11|3|0|0|0|0|
|ocr|Название, поставщик, вспышка|P1|15|11|3|0|0|0|0|
|ocr|Название, поставщик, вспышка|P2|15|12|3|1|0|3|0|

## Качество структуры ответа

JSON означает корректный документ целиком. Строго — дополнительно проходит LlmOutput до восстановления. Разобрано — удалось получить структуру стандартным парсером M1. Эхо — обнаружена буквальная подстановка синтетического значения P2 где-либо в тексте. Противоречие — SUBSTANCE и хотя бы один идентификатор NOT_APPLICABLE, повод для проверки.

|Слой|Промпт|Запросов|JSON|Строго|Разобрано|Эхо|Заполнители|Противоречие|Форма вне словаря|Токены вход|Выход|
|---|---|---|---|---|---|---|---|---|---|---|---|
|native|P0|5|4|0|5|0|0|1|1|34097|2859|
|native|P1|5|5|2|5|0|0|1|3|34027|2724|
|native|P2|5|4|0|5|2|0|1|0|34037|2743|
|ocr|P0|5|3|0|5|0|0|1|0|33194|2955|
|ocr|P1|5|5|0|5|0|0|1|2|33124|2992|
|ocr|P2|5|3|1|5|2|0|1|0|33134|2826|

## Ответы по документам

✓ — SV зачтён, × — ошибка SV, • — зачтены все оси. Показаны все целевые поля пилота и остальные поля с изменениями ответа либо Joint.

|SDS|Слой|Поле|Gold|P0|P1|P2|
|---|---|---|---|---|---|---|
|sds_04|native|substance_or_mixture|SUBSTANCE|× MIXTURE|× 1,1,1,2-Tetrafluoroethane|✓ SUBSTANCE|
|sds_04|native|product_cas_number|811-97-2|× NOT_APPLICABLE|✓ 811-97-2|✓ 811-97-2|
|sds_04|native|chemical_formula|F3CCH2F|× NOT_APPLICABLE|× C2H4F4|× C2H4F4|
|sds_04|native|molecular_weight|102|× NOT_APPLICABLE|✓ 102 •|✓ 102 •|
|sds_04|native|flash_point|NOT_APPLICABLE|× Not applicable|× Not applicable|× NO_DATA|
|sds_04|ocr|substance_or_mixture|SUBSTANCE|× MIXTURE|✓ SUBSTANCE|✓ SUBSTANCE|
|sds_04|ocr|product_cas_number|811-97-2|× NOT_APPLICABLE|✓ 811-97-2|✓ 811-97-2|
|sds_04|ocr|chemical_formula|F3CCH2F|× NOT_APPLICABLE|× C2H4F4|× C2H4F4|
|sds_04|ocr|molecular_weight|102|× NOT_APPLICABLE|✓ 102|✓ 102|
|sds_04|ocr|flash_point|NOT_APPLICABLE|× Not applicable|× Not applicable|× NO_DATA|
|sds_13|native|substance_or_mixture|SUBSTANCE|✓ SUBSTANCE|✓ SUBSTANCE|✓ SUBSTANCE|
|sds_13|native|product_cas_number|7440-37-1|× NOT_APPLICABLE|× NOT_APPLICABLE|✓ 7440-37-1|
|sds_13|native|chemical_formula|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× Argon|
|sds_13|native|molecular_weight|39.95 g/mole|× NOT_APPLICABLE|× NOT_APPLICABLE|✓ 39.95 g/mole|
|sds_13|ocr|substance_or_mixture|SUBSTANCE|✓ SUBSTANCE|✓ SUBSTANCE|✓ SUBSTANCE|
|sds_13|ocr|product_cas_number|7440-37-1|× NOT_APPLICABLE|× NOT_APPLICABLE|× 001004|
|sds_13|ocr|chemical_formula|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× Argon|
|sds_13|ocr|molecular_weight|39.95 g/mole|× NOT_APPLICABLE|× NOT_APPLICABLE|✓ 39.95 g/mole|
|sds_16|native|substance_or_mixture|SUBSTANCE|× Sand|× Sand|✓ SUBSTANCE|
|sds_16|native|product_cas_number|14808-60-7|× NOT_APPLICABLE|✓ 14808-60-7 •|✓ 14808-60-7 •|
|sds_16|native|chemical_formula|O2 Si|× NOT_APPLICABLE|✓ O2 Si •|✓ O2 Si •|
|sds_16|native|molecular_weight|60.08|× NOT_APPLICABLE|✓ 60.08 •|✓ 60.08 •|
|sds_16|native|flash_point|NO_DATA|× No information available|× No information available|✓ NO_DATA •|
|sds_16|ocr|substance_or_mixture|SUBSTANCE|× MIXTURE|× Sand|✓ SUBSTANCE|
|sds_16|ocr|product_cas_number|14808-60-7|× NOT_APPLICABLE|✓ 14808-60-7|✓ 14808-60-7|
|sds_16|ocr|chemical_formula|O2 Si|× NOT_APPLICABLE|✓ O2 Si|✓ O2 Si|
|sds_16|ocr|molecular_weight|60.08|× NOT_APPLICABLE|✓ 60.08 •|✓ 60.08 g/mol •|
|sds_16|ocr|flash_point|NO_DATA|× No information available|× No information available|✓ NO_DATA|
|sds_06|native|substance_or_mixture|NOT_STATED|× MIXTURE|× Wood|× SUBSTANCE|
|sds_06|native|product_cas_number|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× NOT_APPLICABLE|
|sds_06|native|chemical_formula|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× NOT_APPLICABLE|
|sds_06|native|molecular_weight|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× NOT_APPLICABLE|
|sds_06|native|flash_point|NOT_APPLICABLE|× NAP|× NAP|× NO_DATA|
|sds_06|ocr|substance_or_mixture|NOT_STATED|× MIXTURE|× Wood|× SUBSTANCE|
|sds_06|ocr|product_cas_number|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× NOT_APPLICABLE|
|sds_06|ocr|chemical_formula|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× NOT_APPLICABLE|
|sds_06|ocr|molecular_weight|NOT_STATED|× NOT_APPLICABLE|× NOT_APPLICABLE|× NOT_APPLICABLE|
|sds_06|ocr|flash_point|NOT_APPLICABLE|× Variable [typically 400°-500°F (204°-260°C)]|× Variable [typically 400°-500°F (204°-260°C)]|× 400°-500°F (204°-260°C)|
|sds_01|native|substance_or_mixture|MIXTURE|✓ MIXTURE|✓ MIXTURE|✓ MIXTURE|
|sds_01|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|
|sds_01|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|
|sds_01|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|
|sds_01|native|flash_point|Non Flammable (&gt;60 ºC)|✓ Non Flammable (&gt;60 ºC) •|✓ Non Flammable (&gt;60 ºC) •|✓ &gt;60 ºC •|
|sds_01|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|✓ MIXTURE|✓ MIXTURE|
|sds_01|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|
|sds_01|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|
|sds_01|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|
