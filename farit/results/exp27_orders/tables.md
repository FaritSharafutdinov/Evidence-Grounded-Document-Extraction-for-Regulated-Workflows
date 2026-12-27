# EXP-27 · M5 automatic candidates by page order

Cells show candidate count (SV-correct count). Each span must be found on its cited page. Mixed requires the union across spans. Missing includes any failed span. Original M5 inputs are identical across the page checks. P0/P1/P2 use local MLX. bf16 uses the frozen EXP-19 replay.

|Arm|Layer|N|Both|Reading only|Rows only|Mixed|Missing|
|---|---|---|---|---|---|---|---|
|P0|native|56|43 (37)|0 (0)|8 (6)|0 (0)|5 (2)|
|P0|ocr|63|53 (44)|0 (0)|0 (0)|0 (0)|10 (6)|
|P1|native|67|49 (35)|0 (0)|9 (5)|0 (0)|9 (5)|
|P1|ocr|74|64 (45)|0 (0)|0 (0)|0 (0)|10 (5)|
|P2|native|79|51 (40)|1 (0)|11 (6)|0 (0)|16 (6)|
|P2|ocr|76|59 (44)|0 (0)|0 (0)|0 (0)|17 (6)|
|bf16|native|67|50 (46)|0 (0)|9 (7)|0 (0)|8 (8)|
|bf16|ocr|66|56 (51)|0 (0)|0 (0)|0 (0)|10 (10)|
