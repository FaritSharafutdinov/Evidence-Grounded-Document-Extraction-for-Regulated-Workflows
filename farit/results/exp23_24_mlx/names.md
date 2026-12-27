# EXP-23 · gold name cross-product

|Field|Same sheet|Yes|Value in quote|Yes + native|Yes + OCR|
|---|---|---|---|---|---|
|product_name|True|20/20|20/20|20|20|
|product_name|False|34/380|0/380|34|34|
|supplier_name|True|20/20|19/20|20|18|
|supplier_name|False|33/380|0/380|33|33|

Page check uses the sheet supplying the quote. For a different test, reassign each intact answer and quote to every other dev sheet. No new model requests.

|Layer|Reassigned|Yes|Yes + page|
|---|---|---|---|
|native|760|760|0|
|ocr|760|760|0|

## Disagreements with intended labels

|Field|Quote source|Claim source|Yes|
|---|---|---|---|
|product_name|sds_04.pdf|sds_08.pdf|True|
|product_name|sds_06.pdf|sds_07.pdf|True|
|product_name|sds_06.pdf|sds_08.pdf|True|
|product_name|sds_06.pdf|sds_10.pdf|True|
|product_name|sds_06.pdf|sds_15.pdf|True|
|product_name|sds_06.pdf|sds_16.pdf|True|
|product_name|sds_06.pdf|sds_17.pdf|True|
|product_name|sds_06.pdf|sds_19.pdf|True|
|product_name|sds_06.pdf|sds_01.pdf|True|
|product_name|sds_06.pdf|sds_03.pdf|True|
|product_name|sds_06.pdf|sds_05.pdf|True|
|product_name|sds_07.pdf|sds_08.pdf|True|
|product_name|sds_07.pdf|sds_10.pdf|True|
|product_name|sds_07.pdf|sds_16.pdf|True|
|product_name|sds_07.pdf|sds_17.pdf|True|
|product_name|sds_09.pdf|sds_10.pdf|True|
|product_name|sds_09.pdf|sds_16.pdf|True|
|product_name|sds_09.pdf|sds_17.pdf|True|
|product_name|sds_09.pdf|sds_19.pdf|True|
|product_name|sds_09.pdf|sds_04.pdf|True|
|product_name|sds_09.pdf|sds_07.pdf|True|
|product_name|sds_09.pdf|sds_08.pdf|True|
|product_name|sds_12.pdf|sds_16.pdf|True|
|product_name|sds_12.pdf|sds_17.pdf|True|
|product_name|sds_12.pdf|sds_07.pdf|True|
|product_name|sds_12.pdf|sds_08.pdf|True|
|product_name|sds_18.pdf|sds_01.pdf|True|
|product_name|sds_18.pdf|sds_04.pdf|True|
|product_name|sds_18.pdf|sds_05.pdf|True|
|product_name|sds_18.pdf|sds_08.pdf|True|
|product_name|sds_18.pdf|sds_10.pdf|True|
|product_name|sds_18.pdf|sds_15.pdf|True|
|product_name|sds_18.pdf|sds_16.pdf|True|
|product_name|sds_18.pdf|sds_17.pdf|True|
|supplier_name|sds_06.pdf|sds_17.pdf|True|
|supplier_name|sds_07.pdf|sds_18.pdf|True|
|supplier_name|sds_11.pdf|sds_12.pdf|True|
|supplier_name|sds_11.pdf|sds_15.pdf|True|
|supplier_name|sds_11.pdf|sds_16.pdf|True|
|supplier_name|sds_11.pdf|sds_17.pdf|True|
|supplier_name|sds_11.pdf|sds_18.pdf|True|
|supplier_name|sds_11.pdf|sds_19.pdf|True|
|supplier_name|sds_11.pdf|sds_01.pdf|True|
|supplier_name|sds_11.pdf|sds_03.pdf|True|
|supplier_name|sds_11.pdf|sds_04.pdf|True|
|supplier_name|sds_11.pdf|sds_06.pdf|True|
|supplier_name|sds_11.pdf|sds_08.pdf|True|
|supplier_name|sds_11.pdf|sds_10.pdf|True|
|supplier_name|sds_12.pdf|sds_15.pdf|True|
|supplier_name|sds_12.pdf|sds_16.pdf|True|
|supplier_name|sds_12.pdf|sds_17.pdf|True|
|supplier_name|sds_12.pdf|sds_18.pdf|True|
|supplier_name|sds_12.pdf|sds_19.pdf|True|
|supplier_name|sds_12.pdf|sds_03.pdf|True|
|supplier_name|sds_12.pdf|sds_06.pdf|True|
|supplier_name|sds_12.pdf|sds_08.pdf|True|
|supplier_name|sds_12.pdf|sds_10.pdf|True|
|supplier_name|sds_14.pdf|sds_18.pdf|True|
|supplier_name|sds_15.pdf|sds_18.pdf|True|
|supplier_name|sds_15.pdf|sds_20.pdf|True|
|supplier_name|sds_15.pdf|sds_01.pdf|True|
|supplier_name|sds_15.pdf|sds_03.pdf|True|
|supplier_name|sds_15.pdf|sds_04.pdf|True|
|supplier_name|sds_15.pdf|sds_06.pdf|True|
|supplier_name|sds_15.pdf|sds_10.pdf|True|
|supplier_name|sds_15.pdf|sds_11.pdf|True|
|supplier_name|sds_17.pdf|sds_04.pdf|True|
