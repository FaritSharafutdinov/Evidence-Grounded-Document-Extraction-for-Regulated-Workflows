# Что изменил парсер · MLX 4-bit (dev) · dev

Учитываются три буквальных маркера P2 из formats.json. Их нет в переданных текстах документов. Эхо в ответе охватывает весь сырой текст, включая ингредиенты. Эхо в полях — только точное совпадение значения одного из семи полей продукта с маркером. Показаны пары состояние/значение до и после стандартной обработки, без правок к эталону.

|Слой|Промпт|Вызовы|С эхом|Поля|Эхо в полях|Осталось|Удалено и SV зачтён|Δ пары|SV|SV без Δ пары|
|---|---|---|---|---|---|---|---|---|---|---|
|native|P0|20|0|140|0|0|0|0|88|88|
|ocr|P0|20|0|140|0|0|0|0|107|107|
|native|P1|20|0|140|0|0|0|6|76|76|
|ocr|P1|20|0|140|0|0|0|5|82|82|
|native|P2|20|12|140|29|16|9|19|68|57|
|ocr|P2|20|11|140|30|10|16|25|71|53|

SV без Δ пары считает зачтённые поля, где восстановление не изменило саму пару. Это дополнительная диагностика. Она не требует корректного JSON целиком и не означает, что исходная цитата прошла проверку.

## Все изменения пар и буквальные подстановки в поля

|SDS|Слой|Промпт|Поле|До|После|SV|
|---|---|---|---|---|---|---|
|sds_08|native|P1|product_cas_number|[None, None]|['NOT_STATED', None]|×|
|sds_08|native|P1|chemical_formula|[None, None]|['NOT_STATED', None]|×|
|sds_08|native|P1|molecular_weight|[None, None]|['NOT_STATED', None]|×|
|sds_08|native|P1|flash_point|[None, None]|['NOT_STATED', None]|×|
|sds_20|native|P1|molecular_weight|[None, None]|['NOT_STATED', None]|×|
|sds_20|native|P1|flash_point|[None, None]|['NOT_STATED', None]|×|
|sds_08|ocr|P1|product_cas_number|[None, None]|['NOT_STATED', None]|×|
|sds_08|ocr|P1|chemical_formula|[None, None]|['NOT_STATED', None]|×|
|sds_08|ocr|P1|molecular_weight|[None, None]|['NOT_STATED', None]|×|
|sds_08|ocr|P1|flash_point|[None, None]|['NOT_STATED', None]|×|
|sds_17|ocr|P1|molecular_weight|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_04|native|P2|flash_point|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_16|native|P2|flash_point|['NO_DATA', 'No information available']|['NO_DATA', None]|✓|
|sds_06|native|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|native|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|native|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|native|P2|flash_point|['NO_DATA', '00000-00-0']|['NO_DATA', None]|×|
|sds_01|native|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|native|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|native|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_02|native|P2|flash_point|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_03|native|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_03|native|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_03|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_05|native|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_05|native|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_05|native|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_07|native|P2|molecular_weight|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_07|native|P2|flash_point|['NOT_STATED', 'N/A']|['NOT_STATED', None]|×|
|sds_08|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_09|native|P2|flash_point|['NO_DATA', 'no data available']|['NO_DATA', None]|✓|
|sds_10|native|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_10|native|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_10|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_12|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_14|native|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_14|native|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_14|native|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_15|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_17|native|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_18|native|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_18|native|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_18|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_19|native|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_19|native|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_19|native|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_04|ocr|P2|flash_point|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_16|ocr|P2|flash_point|['NO_DATA', 'No information available']|['NO_DATA', None]|✓|
|sds_06|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_01|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_02|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_02|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_02|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_02|ocr|P2|flash_point|['NO_DATA', '00000-00-0']|['NO_DATA', None]|×|
|sds_03|ocr|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_03|ocr|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_03|ocr|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_05|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_05|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_05|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_07|ocr|P2|molecular_weight|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_07|ocr|P2|flash_point|['NOT_STATED', 'N/A']|['NOT_STATED', None]|×|
|sds_09|ocr|P2|flash_point|['NO_DATA', 'no data available']|['NO_DATA', None]|✓|
|sds_10|ocr|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_10|ocr|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_10|ocr|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_14|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_14|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_14|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_15|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_15|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_15|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_15|ocr|P2|flash_point|['NO_DATA', '00000-00-0']|['NO_DATA', None]|✓|
|sds_19|ocr|P2|product_cas_number|['PRESENT', '00000-00-0']|['PRESENT', '00000-00-0']|×|
|sds_19|ocr|P2|chemical_formula|['PRESENT', 'Xy2Z']|['PRESENT', 'Xy2Z']|×|
|sds_19|ocr|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
|sds_20|ocr|P2|molecular_weight|['PRESENT', '987.65 g/mol']|['PRESENT', '987.65 g/mol']|×|
