# DOCX vs PDF Extraction Benchmark

Generated: 8 paired files from `C:\Users\admin\Downloads\Project\SRO_app_V2\ข้อมูลทดสอบ\ข้อสอบ`.

| ไฟล์ | DOCX ข้อ | PDF layout | PDF stream | fuzzy % | token-sort % | parts | opts ok |
|---|---|---|---|---|---|---|---|
| T.1 Final P.5 Conver.docx | 19 | MIXED | 91 | 63 | 66 | 1 | 19 |
| T.1 Final P.5 Eng ข้อเขียน.docx | 20 | INLINE_BLOCK | 37 | 55 | 43 | 4 | 0 |
| T.1 Final P.5 English.docx | 20 | SINGLE_LINE | 100 | 66 | 68 | 1 | 20 |
| T.2 Final P.5 Conver สอบในห้อง.docx | 44 | MIXED | 126 | 63 | 66 | 3 | 19 |
| T.2 Final P.5 conver.docx | 26 | INLINE_BLOCK | 105 | 69 | 70 | 1 | 18 |
| T.2 Final P.5 English.docx | 25 | INLINE_BLOCK | 112 | 69 | 70 | 1 | 25 |
| T.2 Mid P.3.docx | 27 | BROKEN_CHOICE | 108 | 53 | 58 | 1 | 9 |
| T.2Final conver2.docx | 16 | INLINE_BLOCK | 59 | 69 | 70 | 1 | 11 |

## สรุป

- คู่ไฟล์ที่เปรียบเทียบ: 8
- ค่าเฉลี่ย fuzzy ratio (ข้อความตรงกัน DOCX↔PDF): **63.4%**
- ค่าเฉลี่ย token-sort ratio: **63.9%**

หมายเหตุ: PDF path ต้องพึ่ง LLM ในการนับข้อจริง (endpoint wave-2) — ตัวเลข stream/fuzzy ข้างบนวัดจาก raw payload ที่ยังไม่ผ่าน LLM จึงเป็น การเปรียบเทียบขั้นต้น (lower bound) เท่านั้น