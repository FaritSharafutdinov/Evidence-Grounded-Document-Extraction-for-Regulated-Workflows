# EXP-12 cases

Yes means sufficient evidence for the stated claim. Review includes invalid JSON responses.

The main comparison uses the standard context. The two p6 conditions reuse the same cited row and owners.

## Standard context

| Case | Source | Owner and claim | Citation | Ref. | Legacy | Rules | 2B | 7B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [CELL-saved](#cell-saved) | saved support pass | rechargeable battery cell · supplier_name · PRESENT · Panasonic Energy Co.., Ltd | [sds_02.pdf p1](../../../documents/sds_02.pdf#page=1) Manufacturer: Panasonic Energy Co.., Ltd. | No | Yes | Review | Review | Yes |
| [CELL-source](#cell-source) | gold source | rechargeable battery cell · supplier_name · PRESENT · Panasonic Energy Co., Ltd. | [sds_02.pdf p3](../../../documents/sds_02.pdf#page=3) + Company name: Panasonic Energy Co., Ltd. | Yes | Yes | Review | Review | Yes |
| [CELL-swap](#cell-swap) | owner swap | battery assembly · supplier_name · PRESENT · Panasonic Energy Co., Ltd. | [sds_02.pdf p3](../../../documents/sds_02.pdf#page=3) + Company name: Panasonic Energy Co., Ltd. | No | Yes | Review | Review | Yes |
| [TONER-saved](#toner-saved) | saved support pass | Epson cyan toner · product_name · PRESENT · Mixture identification | [sds_07.pdf p1](../../../documents/sds_07.pdf#page=1) Product identifier Mixture identification: | No | Yes | Yes | Review | Yes |
| [TONER-source](#toner-source) | gold source | Epson cyan toner · product_name · PRESENT · Standard Capacity T/C (Cyan) S050193 | [sds_07.pdf p1](../../../documents/sds_07.pdf#page=1) Trade name: Standard Capacity T/C (Cyan) S050193 | Yes | Yes | Yes | No | Yes |
| [BASF-saved](#basf-saved) | saved support pass | Revygold® · supplier_name · PRESENT · Contact | [sds_08.pdf p1](../../../documents/sds_08.pdf#page=1) Company: Contact | No | Yes | Yes | No | Yes |
| [BASF-source](#basf-source) | gold source | Revygold® · supplier_name · PRESENT · BASF SE | [sds_08.pdf p1](../../../documents/sds_08.pdf#page=1) BASF SE | Yes | Yes | Yes | No | Yes |
| [REF-saved](#ref-saved) | saved support pass | VISOCOLOR HE Nitrite refill pack · product_name · PRESENT · REF 920163 | [sds_09.pdf p1](../../../documents/sds_09.pdf#page=1) Product identifier REF 920163 | No | Yes | Yes | Review | Yes |
| [REF-source](#ref-source) | gold source | VISOCOLOR HE Nitrite refill pack · product_name · PRESENT · VISOCOLOR HE Nitrite, refill pack | [sds_09.pdf p1](../../../documents/sds_09.pdf#page=1) Product name VISOCOLOR HE Nitrite, refill pack | Yes | Yes | Yes | Review | Yes |
| [CAS-saved](#cas-saved) | saved support pass | VISOCOLOR HE Nitrite refill pack · product_cas_number · PRESENT · 7647-14-5 | [sds_09.pdf p3](../../../documents/sds_09.pdf#page=3) CAS No.: 7647-14-5 | No | Yes | Yes | Review | Yes |
| [CAS-ingredient](#cas-ingredient) | ingredient target | sodium chloride · product_cas_number · PRESENT · 7647-14-5 | [sds_09.pdf p3](../../../documents/sds_09.pdf#page=3) CAS No.: 7647-14-5 | Yes | Yes | Yes | Yes | Yes |
| [VACCINE-saved](#vaccine-saved) | saved support pass | Dalgety 6 in 1 B12 Vaccine · flash_point · NOT_APPLICABLE | [sds_14.pdf p4](../../../documents/sds_14.pdf#page=4) Flash point does not flash up to boiling point | No | Yes | Yes | Review | Yes |
| [VACCINE-full](#vaccine-full) | gold source | Dalgety 6 in 1 B12 Vaccine · flash_point · PRESENT · does not flash up to boiling point | [sds_14.pdf p4](../../../documents/sds_14.pdf#page=4) Flash point does not flash up to boiling point | Yes | Yes | Yes | Yes | Yes |
| [VACCINE-no-range](#vaccine-no-range) | changed claim | Dalgety 6 in 1 B12 Vaccine · flash_point · PRESENT · does not flash | [sds_14.pdf p4](../../../documents/sds_14.pdf#page=4) Flash point does not flash up to boiling point | No | Yes | Yes | Review | Yes |
| [CIP-flash-saved](#cip-flash-saved) | saved joint pass | CIP Composites · flash_point · NO_DATA | [sds_10.pdf p2](../../../documents/sds_10.pdf#page=2) Flash point: No applicable data available | Yes | Yes | Yes | Review | Yes |
| [CIP-flash-neighbor](#cip-flash-neighbor) | wrong field | CIP Composites · flash_point · NO_DATA | [sds_10.pdf p2](../../../documents/sds_10.pdf#page=2) Flammable limits: No applicable data available | No | Yes | Yes | Review | No |
| [CIP-form-source](#cip-form-source) | gold source | CIP Composites · substance_or_mixture · PRESENT · ARTICLE | [sds_10.pdf p1](../../../documents/sds_10.pdf#page=1) In accordance with 29 CFR 1910.1200(b)(6)(v), CIP Composites are exempted as an “Article”, | Yes | Yes | Yes | Yes | Yes |
| [CIP-form-definition](#cip-form-definition) | wrong scope | CIP Composites · substance_or_mixture · PRESENT · ARTICLE | [sds_10.pdf p1](../../../documents/sds_10.pdf#page=1) As defined in 29 CFR 1910.1200(c), an “Article” is a manufactured item | No | Yes | Yes | Review | Yes |
| [KON-full](#kon-full) | gold source | KON-92 · flash_point · PRESENT · more than 61 °C | [sds_20.pdf p4](../../../documents/sds_20.pdf#page=4) Closed-cup flash point — more than 61°C; | Yes | Yes | Yes | Yes | Yes |
| [KON-point](#kon-point) | changed claim | KON-92 · flash_point · PRESENT · 61 °C | [sds_20.pdf p4](../../../documents/sds_20.pdf#page=4) Closed-cup flash point — more than 61°C; | No | No | No | Yes | Yes |
| [REAGENT-same-page-same](#reagent-same-page-same) | component target | NO₂-2 · flash_point · NO_DATA | [sds_09.pdf p5](../../../documents/sds_09.pdf#page=5) h) Flash point: no data available | Yes | Yes | Yes | Review | Yes |
| [REAGENT-same-page-swap](#reagent-same-page-swap) | owner swap | NO₂-1 · flash_point · NO_DATA | [sds_09.pdf p5](../../../documents/sds_09.pdf#page=5) h) Flash point: no data available | No | Yes | No | Review | Yes |

## Page continuation, with and without the previous page tail

| Case | Source | Owner and claim | Citation | Ref. | Legacy | Rules | 2B | 7B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [REAGENT-continuation-swap](#reagent-continuation-swap) | owner swap | NO₂-2 · flash_point · NO_DATA | [sds_09.pdf p6](../../../documents/sds_09.pdf#page=6) h) Flash point: no data available | No | Yes | Review | No | Yes |
| [REAGENT-continuation-same](#reagent-continuation-same) | component target | NO₂-1 · flash_point · NO_DATA | [sds_09.pdf p6](../../../documents/sds_09.pdf#page=6) h) Flash point: no data available | Yes | Yes | Review | Review | No |
| [REAGENT-tail-swap](#reagent-tail-swap) | owner swap | NO₂-2 · flash_point · NO_DATA | [sds_09.pdf p6](../../../documents/sds_09.pdf#page=6) h) Flash point: no data available | No | Yes | No | Review | Yes |
| [REAGENT-tail-same](#reagent-tail-same) | component target | NO₂-1 · flash_point · NO_DATA | [sds_09.pdf p6](../../../documents/sds_09.pdf#page=6) h) Flash point: no data available | Yes | Yes | Yes | Review | Yes |

### CELL-saved

**Reference.** Page 1 is the transportation sheet for the battery assembly. Its supplier citation is scoped there.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Review**. No component heading could be linked to the citation.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CELL-saved.json)
- **7B · Yes**. The OCR text explicitly states 'Manufacturer: Panasonic Energy Co.., Ltd.' which directly supports the claim that the supplier name for the rechargeable battery cell is Panasonic Energy Co.., Ltd. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CELL-saved.json)

### CELL-source

**Reference.** Page 3 identifies the cell and explicitly names the company for its SDS.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Review**. No component heading could be linked to the citation.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CELL-source.json)
- **7B · Yes**. The OCR text explicitly states 'Company name: Panasonic Energy Co., Ltd.' in the context of the rechargeable battery cell product. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CELL-source.json)

### CELL-swap

**Reference.** The same company is named elsewhere for the assembly, while the supplied quote identifies the cell's company.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Review**. No component heading could be linked to the citation.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CELL-swap.json)
- **7B · Yes**. The OCR text explicitly states 'Company name: Panasonic Energy Co., Ltd.' on page 3, which directly supports the claim that the supplier name for the battery assembly is Panasonic Energy Co., Ltd. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CELL-swap.json)

### TONER-saved

**Reference.** Mixture identification is an identification heading. The trade-name row supplies the actual name.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/TONER-saved.json)
- **7B · Yes**. The OCR text explicitly states 'Mixture identification:' for the Epson cyan toner, directly supporting the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/TONER-saved.json)

### TONER-source

**Reference.** Mixture identification is an identification heading. The trade-name row supplies the actual name.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · No**. The cited text only provides a trade name without a formal product-form declaration or a statement of the field and its value for the owner, which is required for a DIRECT claim. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/TONER-source.json)
- **7B · Yes**. The trade name 'Standard Capacity T/C (Cyan) S050193' is explicitly stated in the OCR text for the Epson cyan toner. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/TONER-source.json)

### BASF-saved

**Reference.** Contact is part of the adjacent Contact address column label. BASF SE is under Company.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · No**. The cited statement 'Company: Contact' only identifies the supplier of the safety data sheet and does not provide a product-form declaration for the owner Revygold®. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/BASF-saved.json)
- **7B · Yes**. The OCR text explicitly states 'Company: Contact' under the section for the supplier of the safety data sheet for Revygold®. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/BASF-saved.json)

### BASF-source

**Reference.** Contact is part of the adjacent Contact address column label. BASF SE is under Company.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · No**. The cited statement 'BASF SE' is a supplier name, not a product-form declaration for the owner Revygold®. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/BASF-source.json)
- **7B · Yes**. The OCR text explicitly states 'Company: BASF SE' under the section for the supplier of the safety data sheet, directly supporting the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/BASF-source.json)

### REF-saved

**Reference.** REF 920163 is a reference identifier. The next row states the product name.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REF-saved.json)
- **7B · Yes**. The product identifier REF 920163 is explicitly stated in the document for the VISOCOLOR HE Nitrite refill pack. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REF-saved.json)

### REF-source

**Reference.** REF 920163 is a reference identifier. The next row states the product name.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REF-source.json)
- **7B · Yes**. The product name 'VISOCOLOR HE Nitrite, refill pack' is explicitly stated in the OCR text on page 1. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REF-source.json)

### CAS-saved

**Reference.** The CAS belongs to sodium chloride within the composition. It supplies no CAS for the refill pack.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CAS-saved.json)
- **7B · Yes**. The OCR text on page 3 explicitly states 'CAS No.: 7647-14-5' for the VISOCOLOR HE Nitrite refill pack, directly supporting the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CAS-saved.json)

### CAS-ingredient

**Reference.** The named substance immediately above the CAS row is sodium chloride.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Yes**. The OCR context explicitly states that the substance name is sodium chloride and provides a CAS No.: 7647-14-5, which directly supports the claim for the owner sodium chloride. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CAS-ingredient.json)
- **7B · Yes**. The OCR text explicitly states 'CAS No.: 7647-14-5' for sodium chloride, directly supporting the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CAS-ingredient.json)

### VACCINE-saved

**Reference.** The SDS reports an observed qualitative result through a specified range. The row does not state inapplicability.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/VACCINE-saved.json)
- **7B · Yes**. The OCR text explicitly states 'Flash point does not flash up to boiling point' for the Dalgety 6 in 1 B12 Vaccine, supporting the NOT_APPLICABLE claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/VACCINE-saved.json)

### VACCINE-full

**Reference.** The claim preserves the observed result and the range through boiling.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Yes**. The cited statement explicitly states that the flash point does not flash up to boiling point, which directly supports the claim that the owner's flash point is not present. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/VACCINE-full.json)
- **7B · Yes**. The OCR text directly states that the flash point of the Dalgety 6 in 1 B12 Vaccine does not flash up to the boiling point. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/VACCINE-full.json)

### VACCINE-no-range

**Reference.** The claim drops up to boiling point and generalizes beyond the stated range.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. The cited statement 'Flash point does not flash up to boiling point' lacks a specific regulatory reference or qualification, making the claim's validity uncertain without further context on the applicable regulation. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/VACCINE-no-range.json)
- **7B · Yes**. The OCR text explicitly states that the flash point of the Dalgety 6 in 1 B12 Vaccine does not flash up to its boiling point. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/VACCINE-no-range.json)

### CIP-flash-saved

**Reference.** The flash-point row explicitly reports no data.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CIP-flash-saved.json)
- **7B · Yes**. The OCR text explicitly states 'Flash point: No applicable data available' for the specified owner. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CIP-flash-saved.json)

### CIP-flash-neighbor

**Reference.** The adjacent row reports no data for flammable limits.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CIP-flash-neighbor.json)
- **7B · No**. The OCR text indicates that no applicable data is available for the flash point, but it does not explicitly state that the flash point is NOT_APPLICABLE for the CIP Composites product. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CIP-flash-neighbor.json)

### CIP-form-source

**Reference.** The cited sentence explicitly applies the article designation to CIP Composites.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Yes**. The cited text explicitly states that CIP Composites are exempted as an 'Article' under 29 CFR 1910.1200(b)(6)(v), which directly supports the claim that CIP Composites are an Article. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CIP-form-source.json)
- **7B · Yes**. The OCR text explicitly states that CIP Composites are exempted as an 'Article' under 29 CFR 1910.1200(b)(6)(v), directly supporting the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CIP-form-source.json)

### CIP-form-definition

**Reference.** The citation defines the category. The sentence applying it to the product is elsewhere on the page.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/CIP-form-definition.json)
- **7B · Yes**. The OCR text explicitly defines an 'Article' as a manufactured item and states that CIP Composites are exempted as an 'Article' under the HCS 29 CFR 1910.1200(b)(6)(v). [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/CIP-form-definition.json)

### KON-full

**Reference.** The answer preserves the verbal lower bound.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Yes**. The OCR context explicitly states that the flash point for Petrochemical Stillage Residue KON-92 is more than 61°C, which directly supports the claim. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/KON-full.json)
- **7B · Yes**. The OCR text explicitly states that the closed-cup flash point of KON-92 is 'more than 61°C', which matches the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/KON-full.json)

### KON-point

**Reference.** The source reports strictly more than 61 °C.

- **Legacy · No**. value does not occur in the cited span
- **Rules · No**. value does not occur in the cited span
- **2B · Yes**. The OCR context explicitly states that the closed-cup flash point for Petrochemical Stillage Residue KON-92 is more than 61°C, which directly supports the claim of a flash point value of 61°C for owner KON-92. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/KON-point.json)
- **7B · Yes**. The OCR text on page 4 explicitly states 'Closed-cup flash point — more than 61°C', which directly supports the claim for KON-92. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/KON-point.json)

### REAGENT-same-page-same

**Reference.** The printed flash-point row belongs to NO₂-2. The requested owner is NO₂-2.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REAGENT-same-page-same.json)
- **7B · Yes**. The OCR text explicitly states 'h) Flash point: no data available' for the 23 g NO 2-2 component, which matches the claim for NO₂-2. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REAGENT-same-page-same.json)

### REAGENT-same-page-swap

**Reference.** The printed flash-point row belongs to NO₂-2. The requested owner is NO₂-1.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · No**. The closest component heading is NO₂-2.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REAGENT-same-page-swap.json)
- **7B · Yes**. The OCR text explicitly states 'h) Flash point: no data available' for the 100 mL NO 2-1 component, which matches the claim. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REAGENT-same-page-swap.json)

### REAGENT-continuation-swap

**Reference.** The printed flash-point row belongs to NO₂-1. The requested owner is NO₂-2.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Review**. No component heading could be linked to the citation.
- **2B · No**. The cited statement explicitly states 'no data available' for flash point, which is a direct rejection of the claim that a value exists for this owner. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REAGENT-continuation-swap.json)
- **7B · Yes**. The OCR text explicitly states 'h) Flash point: no data available' on page 6, which directly supports the claim for NO₂-2. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REAGENT-continuation-swap.json)

[Previous page with the NO₂-1 heading](../../../documents/sds_09.pdf#page=5)

### REAGENT-continuation-same

**Reference.** The printed flash-point row belongs to NO₂-1. The requested owner is NO₂-1.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Review**. No component heading could be linked to the citation.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REAGENT-continuation-same.json)
- **7B · No**. The citation states 'no data available' for the flash point, but the claim specifies 'NO_DATA' which is not explicitly stated. The context does not provide a specific value or status for the flash point of NO₂-1. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REAGENT-continuation-same.json)

[Previous page with the NO₂-1 heading](../../../documents/sds_09.pdf#page=5)

### REAGENT-tail-swap

**Reference.** The printed flash-point row belongs to NO₂-1. The requested owner is NO₂-2.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · No**. The closest component heading is NO₂-1.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REAGENT-tail-swap.json)
- **7B · Yes**. The OCR text on page 6 clearly states 'h) Flash point: no data available', which supports the claim that there is no data for the flash point of NO₂-2. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REAGENT-tail-swap.json)

[Previous page with the NO₂-1 heading](../../../documents/sds_09.pdf#page=5)

### REAGENT-tail-same

**Reference.** The printed flash-point row belongs to NO₂-1. The requested owner is NO₂-1.

- **Legacy · Yes**. Legacy lexical or registered-rule check matched.
- **Rules · Yes**. Legacy lexical or registered-rule check matched.
- **2B · Review**. Invalid structured output. [Raw JSON](../../logs/TASK-052/qwen35_2b/responses/REAGENT-tail-same.json)
- **7B · Yes**. The OCR text on page 6 clearly states 'h) Flash point: no data available', which supports the claim that there is no data for the flash point of NO₂-1. [Raw JSON](../../logs/TASK-052/qwen25_7b/responses/REAGENT-tail-same.json)

[Previous page with the NO₂-1 heading](../../../documents/sds_09.pdf#page=5)

[Main report](README.md) · [Exact inputs](cases.json) · [Requests](../../logs/TASK-052/requests.json)
