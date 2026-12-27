# Post-hoc diagnostic · surviving product CAS claims

|Stage|Outputs|SV|Wrong ingredient|Other errors|Sheets with correct outputs|
|---|---|---|---|---|---|
|All|38|9|14|15|3|
|Shape only|31|9|14|8|3|
|Yes|26|8|12|6|2|
|Yes + page|18|4|9|5|1|
|Yes + page + shape|13|4|9|0|1|

Shape only is a separate branch applied directly to all PRESENT answers. The shape probe checks only [0-9]{2,7}-[0-9]{2}-[0-9] over the full string. The choice followed inspection of the errors. This is neither registry verification nor an estimate on fresh cases.

The following pairs survived Yes + page, before applying the shape check.

|SDS|Form|Value|Repeats|Gold match|Shape|Literal native pages|
|---|---|---|---|---|---|---|
|sds_07.pdf|MIXTURE|1309-37-1|4|Ingredient · Iron oxide(Fe2O3)|True|1, 3|
|sds_08.pdf|MIXTURE|1417782-03-6|2|Ingredient · mefentrifluconazole|True|4|
|sds_09.pdf|MIXTURE|7647-14-5|1|Ingredient · sodium chloride|True|3, 4, 6, 7|
|sds_12.pdf|MIXTURE|231-545-4|1|Other|False|1|
|sds_15.pdf|MIXTURE|000000007582|1|Other|False|1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11|
|sds_16.pdf|SUBSTANCE|14808-60-7|4|Correct product|True|1, 2, 8, 9|
|sds_17.pdf|ARTICLE|8052-42-4|2|Ingredient · Petroleum Asphalt|True|1|
|sds_20.pdf|MIXTURE|203-234-3|2|Other|False|1, 4|
|sds_20.pdf|MIXTURE|241544|1|Other|False|1|

Native page locations are leads for manual inspection. The M1 input may instead have used OCR. A failing format screen does not prove which neighboring field supplied a value.
