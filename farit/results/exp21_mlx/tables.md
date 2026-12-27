# Проверка M5 после смены примера · MLX 4-bit (dev)

120 запусков M1 из EXP-17, из них 113 с разобранным результатом. Проверяем только семь полей продукта. Маркер учитывается при точном совпадении значения с синтетическим примером P2 после обработки M1. Авто — положительный вердикт с непустой цитатой в симуляции EXP-19. Сбои M1 не считаются отсутствием.

|Слой|Промпт|N|M1 SV|Старый M5 SV|Авто|Авто SV|Авто Joint|Маркеры|No|Авто с маркером|Без вызова с маркером|
|---|---|---|---|---|---|---|---|---|---|---|---|
|native|P0|140|88|50|56|45|22|0|0|0|0|
|ocr|P0|140|107|56|63|50|12|0|0|0|0|
|native|P1|140|76|47|67|45|24|0|0|0|0|
|ocr|P1|140|82|55|74|50|12|0|0|0|0|
|native|P2|140|68|63|79|52|26|16|11|0|5|
|ocr|P2|140|71|55|76|50|13|10|1|1|8|

|SDS|Слой|Поле|Маркер|Вердикт|Проверка|
|---|---|---|---|---|---|
|sds_03|native|product_cas_number|00000-00-0|skipped|missing_evidence|
|sds_03|native|chemical_formula|Xy2Z|skipped|missing_evidence|
|sds_03|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_08|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_10|native|product_cas_number|00000-00-0|no|unsupported_by_verifier|
|sds_10|native|chemical_formula|Xy2Z|no|unsupported_by_verifier|
|sds_10|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_12|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_15|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_17|native|product_cas_number|00000-00-0|skipped|missing_evidence|
|sds_18|native|product_cas_number|00000-00-0|no|unsupported_by_verifier|
|sds_18|native|chemical_formula|Xy2Z|no|unsupported_by_verifier|
|sds_18|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_19|native|product_cas_number|00000-00-0|skipped|missing_evidence|
|sds_19|native|chemical_formula|Xy2Z|skipped|missing_evidence|
|sds_19|native|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
|sds_03|ocr|product_cas_number|00000-00-0|skipped|missing_evidence|
|sds_03|ocr|chemical_formula|Xy2Z|skipped|missing_evidence|
|sds_03|ocr|molecular_weight|987.65 g/mol|skipped|missing_evidence|
|sds_10|ocr|product_cas_number|00000-00-0|skipped|missing_evidence|
|sds_10|ocr|chemical_formula|Xy2Z|skipped|missing_evidence|
|sds_10|ocr|molecular_weight|987.65 g/mol|skipped|missing_evidence|
|sds_19|ocr|product_cas_number|00000-00-0|skipped|missing_evidence|
|sds_19|ocr|chemical_formula|Xy2Z|skipped|missing_evidence|
|sds_19|ocr|molecular_weight|987.65 g/mol|yes|supported_by_verifier|
|sds_20|ocr|molecular_weight|987.65 g/mol|no|unsupported_by_verifier|
