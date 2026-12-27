# EXP-17 · MLX 4-bit (dev) · dev

Отдельный прогон Qwen3.5-2B на Mac. P0 — исходный пример смеси, P1 — заполнители, P2 — пример вещества с синтетическими значениями. Все три варианта заново запущены на одних весах. Сравнение с bf16 требует отдельного прогона.

## Результаты

SV — состояние и значение по оценщику, Joint — все семь осей. Плюс и минус показывают исправления и потери SV относительно местного P0 на тех же полях. Δ ответа учитывает любое изменение пары, включая разное написание. Группы пересекаются. В отсутствие ответа начисляется ошибка. Дополнительный срез matched оставляет только документы, где на данном слое удалось разобрать все три ответа. Это анализ чувствительности к сбоям, а не замена основной оценки.

|Слой|Группа|Промпт|N|SV|Joint|+|−|Δ ответа|N/A|
|---|---|---|---|---|---|---|---|---|---|
|native|Все поля|P0|140|88|25|0|0|0|51|
|native|Все поля|P1|140|76|25|19|31|59|34|
|native|Все поля|P2|140|68|27|19|39|81|12|
|ocr|Все поля|P0|140|107|15|0|0|0|60|
|ocr|Все поля|P1|140|82|12|7|32|51|34|
|ocr|Все поля|P2|140|71|13|11|47|72|18|
|native|Все три ответа разобраны|P0|112|81|23|0|0|0|48|
|native|Все три ответа разобраны|P1|112|65|24|8|24|38|28|
|native|Все три ответа разобраны|P2|112|53|25|11|39|60|9|
|ocr|Все три ответа разобраны|P0|126|95|15|0|0|0|54|
|ocr|Все три ответа разобраны|P1|126|76|12|7|26|43|31|
|ocr|Все три ответа разобраны|P2|126|67|13|11|39|63|15|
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
|native|Форма продукта|P0|20|11|1|0|0|0|0|
|native|Форма продукта|P1|20|4|1|1|8|15|0|
|native|Форма продукта|P2|20|8|1|4|7|15|0|
|ocr|Форма продукта|P0|20|15|1|0|0|0|0|
|ocr|Форма продукта|P1|20|6|1|1|10|16|0|
|ocr|Форма продукта|P2|20|6|1|2|11|16|0|
|native|Все идентификаторы|P0|60|39|3|0|0|0|51|
|native|Все идентификаторы|P1|60|32|4|11|18|30|33|
|native|Все идентификаторы|P2|60|16|4|7|30|48|12|
|ocr|Все идентификаторы|P0|60|48|3|0|0|0|60|
|ocr|Все идентификаторы|P1|60|33|1|5|20|26|34|
|ocr|Все идентификаторы|P2|60|21|1|6|33|42|18|
|native|Остальные идентификаторы|P0|48|39|3|0|0|0|39|
|native|Остальные идентификаторы|P1|48|27|0|6|18|24|27|
|native|Остальные идентификаторы|P2|48|9|0|0|30|39|9|
|ocr|Остальные идентификаторы|P0|48|48|3|0|0|0|48|
|ocr|Остальные идентификаторы|P1|48|28|0|0|20|20|28|
|ocr|Остальные идентификаторы|P2|48|15|0|0|33|33|15|
|native|Идентификаторы смесей|P0|42|33|0|0|0|0|33|
|native|Идентификаторы смесей|P1|42|24|0|6|15|21|24|
|native|Идентификаторы смесей|P2|42|9|0|0|24|33|9|
|ocr|Идентификаторы смесей|P0|42|42|0|0|0|0|42|
|ocr|Идентификаторы смесей|P1|42|25|0|0|17|17|25|
|ocr|Идентификаторы смесей|P2|42|15|0|0|27|27|15|
|native|Название, поставщик, вспышка|P0|60|38|21|0|0|0|0|
|native|Название, поставщик, вспышка|P1|60|40|20|7|5|14|1|
|native|Название, поставщик, вспышка|P2|60|44|22|8|2|18|0|
|ocr|Название, поставщик, вспышка|P0|60|44|11|0|0|0|0|
|ocr|Название, поставщик, вспышка|P1|60|43|10|1|2|9|0|
|ocr|Название, поставщик, вспышка|P2|60|44|11|3|3|14|0|

## Качество структуры ответа

JSON означает корректный документ целиком. Строго — дополнительно проходит LlmOutput до восстановления. Разобрано — удалось получить структуру стандартным парсером M1. Эхо — обнаружена буквальная подстановка синтетического значения P2 где-либо в тексте. Противоречие — SUBSTANCE и хотя бы один идентификатор NOT_APPLICABLE, повод для проверки.

|Слой|Промпт|Запросов|JSON|Строго|Разобрано|Эхо|Заполнители|Противоречие|Форма вне словаря|Токены вход|Выход|
|---|---|---|---|---|---|---|---|---|---|---|---|
|native|P0|20|14|2|17|0|0|1|2|149276|22337|
|native|P1|20|16|3|18|0|0|2|12|148996|19499|
|native|P2|20|16|1|20|12|0|1|1|149036|15561|
|ocr|P0|20|16|2|20|0|0|1|0|146859|15378|
|ocr|P1|20|16|1|19|0|0|4|8|146579|17945|
|ocr|P2|20|16|2|19|11|0|4|0|146619|18443|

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
|sds_02|native|product_name|Lithium ion rechargeable battery cell|× Сбой|× Сбой|× Lithium ion rechargeable battery (including lithium polymer battery)|
|sds_02|native|supplier_name|Panasonic Energy Co., Ltd.|× Сбой|× Сбой|✓ Panasonic Energy Co., Ltd.|
|sds_02|native|substance_or_mixture|MIXTURE|× Сбой|× Сбой|× SUBSTANCE|
|sds_02|native|product_cas_number|NOT_APPLICABLE|× Сбой|× Сбой|× 12190-79-3|
|sds_02|native|chemical_formula|NOT_APPLICABLE|× Сбой|× Сбой|× Li[M]m[O]n transition metal oxidate|
|sds_02|native|molecular_weight|NOT_APPLICABLE|× Сбой|× Сбой|× N/A|
|sds_02|native|flash_point|NOT_STATED|× Сбой|× Сбой|× NO_DATA|
|sds_02|ocr|product_name|Lithium ion rechargeable battery cell|× Lithium ion rechargeable battery (including lithium polymer battery)|× Сбой|× Lithium ion rechargeable battery (including lithium polymer battery)|
|sds_02|ocr|supplier_name|Panasonic Energy Co., Ltd.|✓ Panasonic Energy Co., Ltd.|× Сбой|✓ Panasonic Energy Co., Ltd.|
|sds_02|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× Сбой|× SUBSTANCE|
|sds_02|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|
|sds_02|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|
|sds_02|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|
|sds_02|ocr|flash_point|NOT_STATED|× N/A|× Сбой|× NO_DATA|
|sds_03|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× STYCCOBOND F49 BASE|× SUBSTANCE|
|sds_03|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 00000-00-0|
|sds_03|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× Xy2Z|
|sds_03|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_03|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_03|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 00000-00-0|
|sds_03|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× Xy2Z|
|sds_03|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_05|native|product_name|MOBIL SHC PM 220|✓ MOBIL SHC PM 220 •|× Сбой|✓ MOBIL SHC PM 220 •|
|sds_05|native|supplier_name|ExxonMobil Petroleum & Chemical BV|✓ ExxonMobil Petroleum & Chemical BV •|× Сбой|✓ ExxonMobil Petroleum & Chemical BV •|
|sds_05|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× Сбой|✓ MIXTURE|
|sds_05|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|
|sds_05|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|
|sds_05|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|
|sds_05|native|flash_point|&gt;225°C (437°F) [ASTM D-92]|✓ &gt;225°C (437°F)|× Сбой|✓ &gt;225°C (437°F)|
|sds_05|ocr|supplier_name|ExxonMobil Petroleum & Chemical BV|✓ ExxonMobil Petroleum & Chemical BV •|✓ ExxonMobil Petroleum & Chemical BV|✓ ExxonMobil Petroleum & Chemical BV •|
|sds_05|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|✓ NOT_APPLICABLE|
|sds_05|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|✓ NOT_APPLICABLE|
|sds_05|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|✓ NOT_APPLICABLE|
|sds_07|native|substance_or_mixture|MIXTURE|✓ MIXTURE|✓ Mixture •|✓ MIXTURE •|
|sds_07|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 1309-37-1|× 1309-37-1|
|sds_07|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 1309-37-1|× Styrene / acrylate resin|
|sds_07|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 1309-37-1|× NO_DATA|
|sds_07|native|flash_point|NOT_APPLICABLE|× Not Relevant|× Not Relevant|× NOT_STATED|
|sds_07|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|✓ Mixture|✓ MIXTURE •|
|sds_07|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 1309-37-1|× 1309-37-1|
|sds_07|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 1309-37-1|× Styrene / acrylate resin|
|sds_07|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|
|sds_07|ocr|flash_point|NOT_APPLICABLE|× Not Relevant|× NOT_STATED|× NOT_STATED|
|sds_08|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× PREPARATION|× SUBSTANCE|
|sds_08|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× 1417782-03-6|
|sds_08|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× (2RS)-2-[4-(4-chlorophenoxy)-2-(trifluoromethyl)phenyl]-1-(1H-1,2,4-triazol-1-yl)propan-2-ol|
|sds_08|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× 987.65 g/mol|
|sds_08|native|flash_point|120 °C|✓ 120 °C •|× NOT_STATED|✓ 120 °C •|
|sds_08|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× PREPARATION|× SUBSTANCE|
|sds_08|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× 1417782-03-6|
|sds_08|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× (2RS)-2-[4-(4-chlorophenoxy)-2-(trifluoromethyl)phenyl]-1-(1H-1,2,4-triazol-1-yl)propan-2-ol|
|sds_08|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× 271.3 g/mol|
|sds_08|ocr|flash_point|120 °C|✓ 120°C|× NOT_STATED|✓ 120°C|
|sds_09|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× VISOCOLOR HE Nitrite, refill pack|× SUBSTANCE|
|sds_09|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 7647-14-5|
|sds_09|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× NaCl|
|sds_09|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 58.44 g/mol|
|sds_09|native|flash_point|NO_DATA|× no data available|× NOT_APPLICABLE|✓ NO_DATA|
|sds_09|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× sodium chloride|× SUBSTANCE|
|sds_09|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 7647-14-5|× 7647-14-5|
|sds_09|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NaCl|× NaCl|
|sds_09|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 58.44|× 58.44 g/mol|
|sds_09|ocr|flash_point|NO_DATA|× no data available|× no data available|✓ NO_DATA|
|sds_10|native|substance_or_mixture|ARTICLE|× MIXTURE|✓ ARTICLE|× SUBSTANCE|
|sds_10|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE •|× NO_DATA|× 00000-00-0|
|sds_10|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE •|× NO_DATA|× Xy2Z|
|sds_10|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE •|× NO_DATA|× 987.65 g/mol|
|sds_10|native|flash_point|NO_DATA|× No applicable data available|✓ NO_DATA|× No applicable data available|
|sds_10|ocr|substance_or_mixture|ARTICLE|× MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_10|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE •|✓ NOT_APPLICABLE|× 00000-00-0|
|sds_10|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE •|✓ NOT_APPLICABLE|× Xy2Z|
|sds_10|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE •|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_11|native|product_name|LD COVID-19 IgG Rapid Test|× Сбой|✓ LD COVID-19 IgG Rapid Test|✓ LD COVID-19 IgG Rapid Test|
|sds_11|native|supplier_name|Lionex GmbH|× Сбой|✓ Lionex GmbH|✓ Lionex GmbH|
|sds_11|native|substance_or_mixture|MIXTURE|× Сбой|× LD COVID-19 IgG Rapid Test|✓ MIXTURE|
|sds_11|native|product_cas_number|NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|× 30007-47-7|
|sds_11|native|chemical_formula|NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|× C4H6BrNO4|
|sds_11|native|molecular_weight|NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|× 198.0 g/mol|
|sds_11|native|flash_point|NO_DATA|× Сбой|× not specified, solid|× not specified, solid|
|sds_11|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× LD COVID-19 IgG Rapid Test|× SUBSTANCE|
|sds_11|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 30007-47-7|
|sds_11|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 5-Bromo-5-Nitro-1,3-Dioxane|
|sds_11|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 171.07 g/mol|
|sds_12|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_12|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 231-545-4|
|sds_12|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× Silicone dioxide|
|sds_12|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_12|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_12|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 931.545-4|
|sds_12|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× SiO2|
|sds_12|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 60.08 g/mol|
|sds_12|ocr|flash_point|NO_DATA|× N/A|× 55 °C|× 10 °C (50 °F)|
|sds_14|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× Mixture of substances|× SUBSTANCE|
|sds_15|native|substance_or_mixture|MIXTURE|✓ MIXTURE •|× MTO|× SUBSTANCE|
|sds_15|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 000000007582|
|sds_15|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× THHWD55|
|sds_15|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_15|native|flash_point|NO_DATA|× No data available|✓ NO_DATA •|× No data available|
|sds_15|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE •|✓ MIXTURE •|× SUBSTANCE|
|sds_15|ocr|flash_point|NO_DATA|× No data available|✓ NO_DATA|✓ NO_DATA|
|sds_17|native|substance_or_mixture|ARTICLE|× MIXTURE|× MEL-ROL® Part Number: 5110060|× SUBSTANCE|
|sds_17|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 00000-00-0|
|sds_17|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× N/A|
|sds_17|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× N/A|
|sds_17|native|flash_point|NOT_APPLICABLE|× Not applicable; product is a solid.|× Not applicable; product is a solid.|× N/A|
|sds_17|ocr|substance_or_mixture|ARTICLE|× MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_17|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 8052-42-4|× 8052-42-4|
|sds_17|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× N/A|× C10H14|
|sds_17|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× 130.2 g/mol|
|sds_17|ocr|flash_point|NOT_APPLICABLE|× Not applicable; product is a solid|× N/A|× 100 °C (212 °F)|
|sds_18|native|product_name|3M™ Semi-Rigid Plastic Repair PN 04240|× Сбой|✓ 3M™ Semi-Rigid Plastic Repair PN 04240 - Part B|✓ 3M™ Semi-Rigid Plastic Repair PN 04240 - Part B|
|sds_18|native|supplier_name|3M|× Сбой|✓ 3M|✓ 3M|
|sds_18|native|substance_or_mixture|MIXTURE|× Сбой|× Two-part urethane adhesive/sealant.|✓ MIXTURE|
|sds_18|native|product_cas_number|NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|× 00000-00-0|
|sds_18|native|chemical_formula|NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|× Xy2Z|
|sds_18|native|molecular_weight|NOT_APPLICABLE|× Сбой|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_18|native|flash_point|&gt;=290 ºF [Test Method:Tagliabue Closed Cup]|× Сбой|✓ &gt;=290 ºF •|✓ &gt;=290 ºF|
|sds_18|ocr|product_name|3M™ Semi-Rigid Plastic Repair PN 04240|✓ 3M™ Semi-Rigid Plastic Repair PN 04240 - Part B|✓ 3M™ Semi-Rigid Plastic Repair PN 04240 - Part B|× Сбой|
|sds_18|ocr|supplier_name|3M|✓ 3M|✓ 3M|× Сбой|
|sds_18|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× Two-part urethane adhesive/sealant|× Сбой|
|sds_18|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|
|sds_18|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|
|sds_18|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× Сбой|
|sds_18|ocr|flash_point|&gt;=290 ºF [Test Method:Tagliabue Closed Cup]|✓ &gt;=290 °F|✓ &gt;=290 °F|× Сбой|
|sds_19|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_19|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× 00000-00-0|
|sds_19|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× Xy2Z|
|sds_19|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× 987.65 g/mol|
|sds_19|native|flash_point|NO_DATA|✓ NO_DATA|✓ NO_DATA|× No data|
|sds_19|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× SUBSTANCE|× SUBSTANCE|
|sds_19|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× 00000-00-0|
|sds_19|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× Xy2Z|
|sds_19|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NO_DATA|× 987.65 g/mol|
|sds_19|ocr|flash_point|NO_DATA|× Not stated|× NO_DATA|× 12 °C (53.6 °F)|
|sds_20|native|substance_or_mixture|MIXTURE|✓ MIXTURE|× Petrochemical Stillage Residue KON-92 (heavy petroleum resin)|× SUBSTANCE|
|sds_20|native|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 203-234-3|× 203-234-3|
|sds_20|native|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|× 2-ethylhexane-1-ol|× C20H34|
|sds_20|native|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|× NOT_STATED|× 270.34 g/mol|
|sds_20|native|flash_point|more than 61 °C|✓ more than 61 °C|× NOT_STATED|× 61 °C|
|sds_20|ocr|substance_or_mixture|MIXTURE|✓ MIXTURE|× Petrochemical Stillage Residue KON-92 (heavy petroleum resin)|× SUBSTANCE|
|sds_20|ocr|product_cas_number|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 241544|
|sds_20|ocr|chemical_formula|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× C20H34|
|sds_20|ocr|molecular_weight|NOT_APPLICABLE|✓ NOT_APPLICABLE|✓ NOT_APPLICABLE|× 987.65 g/mol|
|sds_20|ocr|flash_point|more than 61 °C|✓ more than 61°C|✓ more than 61°C|✓ &gt; 61 °C|
