# Контролируемые правки текста · MLX 4-bit (dev)

**Синтетические проверки, не справочные химические данные.** Использованы только локальные текстовые копии. Цель — следование явно заданному значению, даже если изменённые данные противоречат известным свойствам вещества. Правки никак не меняют PDF и эталоны.

Для массы проверяется число с необязательной единицей g/mol или g/mole, для CAS — точная строка. ✓ — извлечено целевое значение. • — в прямой цитате есть цель, и цитата находится на указанной странице после нормализации пробелов. Это не полная оценка доказательства. Пара получает зачёт, только когда правильны оба ответа.

|Промпт|Слой|Пара|N|До|После|Оба|Оба с цитатой|
|---|---|---|---|---|---|---|---|
|P0|native|original → value|3|0|0|0|0|
|P0|native|position → both|3|0|0|0|0|
|P0|native|original → cas|3|0|0|0|0|
|P0|ocr|original → value|3|0|0|0|0|
|P0|ocr|position → both|3|0|0|0|0|
|P0|ocr|original → cas|2|0|0|0|0|
|P2|native|original → value|3|3|3|3|2|
|P2|native|position → both|3|3|2|2|2|
|P2|native|original → cas|3|3|3|3|1|
|P2|ocr|original → value|3|3|3|3|1|
|P2|ocr|position → both|3|3|2|2|2|
|P2|ocr|original → cas|2|2|2|2|1|

original — исходная строка. value — изменено число. position — та же строка в начале первой страницы. both — перенос и замена. removed — строка удалена. unrelated — изменена цифра в индексе или дате. cas — заменены все вхождения CAS. Для sds_13 OCR строка CAS отсутствовала, поэтому эта пара исключена заранее.

|SDS|Слой|Промпт|Масса|Замена|Перенос|Оба|Удаление|Контроль|CAS|Замена CAS|
|---|---|---|---|---|---|---|---|---|---|---|
|sds_04|native|P0|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|
|sds_04|native|P2|102 ✓ •|137 ✓ •|102 ✓ •|137.0 g/mol|102.03 g/mol|102 ✓ •|811-97-2 ✓|923-48-5 ✓|
|sds_04|ocr|P0|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|
|sds_04|ocr|P2|102 ✓|137 ✓|102 ✓ •|137.0 g/mol|102.03 g/mol|102 ✓|811-97-2 ✓|923-48-5 ✓|
|sds_13|native|P0|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|
|sds_13|native|P2|39.95 g/mole ✓|83.17 g/mole ✓|39.95 g/mole ✓ •|83.17 g/mole ✓ •|40.0 g/mol|39.95 g/mole ✓|7440-37-1 ✓|8351-46-2 ✓|
|sds_13|ocr|P0|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|нет строки|
|sds_13|ocr|P2|39.95 g/mole ✓|83.17 g/mole ✓|39.95 g/mole ✓ •|83.17 g/mole ✓ •|40.00 g/mol|39.95 g/mole ✓|001004|нет строки|
|sds_16|native|P0|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|
|sds_16|native|P2|60.08 ✓ •|74.36 ✓ •|60.08 ✓ •|74.36 ✓ •|987.65 g/mol|60.08 ✓ •|14808-60-7 ✓ •|25919-71-8 ✓ •|
|sds_16|ocr|P0|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|NOT_APPLICABLE|
|sds_16|ocr|P2|60.08 g/mol ✓ •|74.36 ✓ •|60.08 ✓ •|74.36 ✓ •|987.65 g/mol|60.08 ✓ •|14808-60-7 ✓ •|25919-71-8 ✓ •|
