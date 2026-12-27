# Что изменил парсер · MLX 4-bit (dev) · pilot

Учитываются три буквальных маркера P2 из formats.json. Их нет в переданных текстах документов. Эхо в ответе охватывает весь сырой текст, включая ингредиенты. Эхо в полях — только точное совпадение значения одного из семи полей продукта с маркером. Показаны пары состояние/значение до и после стандартной обработки, без правок к эталону.

|Слой|Промпт|Вызовы|С эхом|Поля|Эхо в полях|Осталось|Удалено и SV зачтён|Δ пары|SV|SV без Δ пары|
|---|---|---|---|---|---|---|---|---|---|---|
|native|P0|5|0|35|0|0|0|0|16|16|
|ocr|P0|5|0|35|0|0|0|0|16|16|
|native|P1|5|0|35|0|0|0|0|21|21|
|ocr|P1|5|0|35|0|0|0|0|22|22|
|native|P2|5|2|35|7|0|3|9|26|22|
|ocr|P2|5|2|35|6|0|3|8|25|21|

SV без Δ пары считает зачтённые поля, где восстановление не изменило саму пару. Это дополнительная диагностика. Она не требует корректного JSON целиком и не означает, что исходная цитата прошла проверку.

## Все изменения пар и буквальные подстановки в поля

|SDS|Слой|Промпт|Поле|До|После|SV|
|---|---|---|---|---|---|---|
|sds_04|native|P2|flash_point|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_16|native|P2|flash_point|['NO_DATA', 'No information available']|['NO_DATA', None]|✓|
|sds_06|native|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|native|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|native|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|native|P2|flash_point|['NO_DATA', '00000-00-0']|['NO_DATA', None]|×|
|sds_01|native|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|native|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|native|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_04|ocr|P2|flash_point|['NO_DATA', 'N/A']|['NO_DATA', None]|×|
|sds_16|ocr|P2|flash_point|['NO_DATA', 'No information available']|['NO_DATA', None]|✓|
|sds_06|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_06|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|×|
|sds_01|ocr|P2|product_cas_number|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|ocr|P2|chemical_formula|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
|sds_01|ocr|P2|molecular_weight|['NOT_APPLICABLE', '00000-00-0']|['NOT_APPLICABLE', None]|✓|
