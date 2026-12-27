# M5 · проверка с сохранением ответа

Замороженные M1 и M5, Qwen3.5-2B bf16, dev v1.3. Переиграна только политика обработки вердикта. В строке candidates хранятся все исходные кандидаты. В выдачу автоматически идут только Yes. Остальные требуют проверки. Строки пересекаются.

|Слой|Группа|N|Верно по состоянию и значению|Все оси|Support satisfied|
|---|---|---|---|---|---|
|native|M1|140|119|26|63|
|native|M5 original|140|66|29|52|
|native|M5 review · candidates|140|119|26|63|
|native|Auto · Yes|67|61|24|52|
|native|Review · all|73|58|2|11|
|native|Review · No|72|58|2|11|
|native|Review · skipped|1|0|0|0|
|ocr|M1|140|118|16|62|
|ocr|M5 original|140|67|22|49|
|ocr|M5 review · candidates|140|118|16|62|
|ocr|Auto · Yes|66|61|16|49|
|ocr|Review · all|74|57|0|13|
|ocr|Review · No|73|57|0|13|
|ocr|Review · skipped|1|0|0|0|

## Что было бы потеряно при замене на NOT_STATED

No — вердикт M5 о цитате. Оценка support проверяет собственное утверждение системы. Она не устанавливает совпадение с эталоном. Для полей без обязательной цитаты возможен joint без support.

|Слой|SDS|Поле|Кандидат M1|Исходный M5|SV M1|Joint M1|SV M5|
|---|---|---|---|---|---|---|---|
|native|sds_01|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_01|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_01|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_02|substance_or_mixture|SUBSTANCE|NOT_STATED|0|0|0|
|native|sds_02|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_02|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_02|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_02|flash_point|NO_DATA|NOT_STATED|0|0|1|
|native|sds_03|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_03|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_03|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_04|substance_or_mixture|SUBSTANCE|NOT_STATED|1|0|0|
|native|sds_04|chemical_formula|NOT_APPLICABLE|NOT_STATED|0|0|0|
|native|sds_04|molecular_weight|NOT_APPLICABLE|NOT_STATED|0|0|0|
|native|sds_04|flash_point|NO_DATA|NOT_STATED|0|0|0|
|native|sds_05|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|native|sds_05|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_05|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_05|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_06|product_cas_number|NOT_APPLICABLE|NOT_STATED|0|0|1|
|native|sds_06|chemical_formula|NOT_APPLICABLE|NOT_STATED|0|0|1|
|native|sds_06|molecular_weight|NOT_APPLICABLE|NOT_STATED|0|0|1|
|native|sds_06|flash_point|NO_DATA|NOT_STATED|0|0|0|
|native|sds_07|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_07|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_07|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_08|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|native|sds_08|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_08|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_08|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_09|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|native|sds_09|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_09|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_09|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_10|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_10|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_10|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_10|flash_point|NO_DATA|NOT_STATED|1|1|0|
|native|sds_11|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_11|flash_point|NO_DATA|NOT_STATED|1|0|0|
|native|sds_12|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|native|sds_12|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_12|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_12|flash_point|NO_DATA|NOT_STATED|1|0|0|
|native|sds_13|product_cas_number|NOT_APPLICABLE|NOT_STATED|0|0|0|
|native|sds_13|chemical_formula|NOT_APPLICABLE|NOT_STATED|0|0|1|
|native|sds_13|molecular_weight|NOT_APPLICABLE|NOT_STATED|0|0|0|
|native|sds_13|flash_point|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_14|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_14|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_14|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_14|flash_point|NO_DATA|NOT_STATED|0|0|0|
|native|sds_15|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_15|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_15|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_16|substance_or_mixture|SUBSTANCE|NOT_STATED|1|0|0|
|native|sds_16|flash_point|NO_DATA|NOT_STATED|1|0|0|
|native|sds_17|substance_or_mixture|MIXTURE|NOT_STATED|0|0|0|
|native|sds_17|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_17|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_17|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_18|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|native|sds_18|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_18|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_18|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_19|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|native|sds_19|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_19|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_19|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_19|flash_point|NO_DATA|NOT_STATED|1|1|0|
|native|sds_20|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|native|sds_20|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_01|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|ocr|sds_01|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_01|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_01|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_02|substance_or_mixture|SUBSTANCE|NOT_STATED|0|0|0|
|ocr|sds_02|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_02|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_02|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_02|flash_point|NO_DATA|NOT_STATED|0|0|1|
|ocr|sds_03|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|ocr|sds_03|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_03|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_03|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_04|substance_or_mixture|SUBSTANCE|NOT_STATED|1|0|0|
|ocr|sds_04|product_cas_number|NOT_APPLICABLE|NOT_STATED|0|0|0|
|ocr|sds_04|chemical_formula|NOT_APPLICABLE|NOT_STATED|0|0|0|
|ocr|sds_04|molecular_weight|NOT_APPLICABLE|NOT_STATED|0|0|0|
|ocr|sds_04|flash_point|NO_DATA|NOT_STATED|0|0|0|
|ocr|sds_05|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|ocr|sds_05|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_05|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_05|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_06|substance_or_mixture|MIXTURE|NOT_STATED|0|0|1|
|ocr|sds_06|product_cas_number|NOT_APPLICABLE|NOT_STATED|0|0|1|
|ocr|sds_06|chemical_formula|NOT_APPLICABLE|NOT_STATED|0|0|1|
|ocr|sds_06|molecular_weight|NOT_APPLICABLE|NOT_STATED|0|0|1|
|ocr|sds_07|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_07|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_07|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_08|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_08|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_08|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_09|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|ocr|sds_09|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_09|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_09|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_10|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_10|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_10|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_11|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_11|flash_point|NO_DATA|NOT_STATED|1|0|0|
|ocr|sds_12|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|ocr|sds_12|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_12|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_12|flash_point|NO_DATA|NOT_STATED|1|0|0|
|ocr|sds_13|product_cas_number|NOT_APPLICABLE|NOT_STATED|0|0|0|
|ocr|sds_13|chemical_formula|NOT_APPLICABLE|NOT_STATED|0|0|1|
|ocr|sds_13|molecular_weight|NOT_APPLICABLE|NOT_STATED|0|0|0|
|ocr|sds_13|flash_point|NO_DATA|NOT_STATED|0|0|0|
|ocr|sds_14|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_14|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_14|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_14|flash_point|NO_DATA|NOT_STATED|0|0|0|
|ocr|sds_15|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_15|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_15|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_16|substance_or_mixture|SUBSTANCE|NOT_STATED|1|0|0|
|ocr|sds_16|flash_point|NO_DATA|NOT_STATED|1|0|0|
|ocr|sds_17|substance_or_mixture|MIXTURE|NOT_STATED|0|0|0|
|ocr|sds_17|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_17|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_17|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_18|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_18|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_18|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_19|substance_or_mixture|MIXTURE|NOT_STATED|1|0|0|
|ocr|sds_19|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_19|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_19|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_19|flash_point|NO_DATA|NOT_STATED|1|0|0|
|ocr|sds_20|product_cas_number|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_20|chemical_formula|NOT_APPLICABLE|NOT_STATED|1|0|0|
|ocr|sds_20|molecular_weight|NOT_APPLICABLE|NOT_STATED|1|0|0|
