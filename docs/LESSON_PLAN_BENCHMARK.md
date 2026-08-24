# Lesson-Plan Extraction Benchmark: DOCX vs PDF

Generated: 9 paired lesson-plan files from `C:\Users\admin\Downloads\Project\SRO_app_V2\ข้อมูลทดสอบ\แผน 18 แผน ล่าสุด`.

## วิธีการทดสอบ

1. แปลงไฟล์แผนการสอน `.docx` เป็น `.pdf` ด้วย Microsoft Word COM (เนื้อหาเหมือนกันเป๊ะ — เป็น ground-truth คู่กัน)
2. รัน **DOCX extractor** (`docx_to_payload` mode=`lesson_plan`) → ได้ `sections` (typed: objectives/activities/assessment/...)
3. รัน **PDF extractor** (`process_pdf_to_payload` mode=`lesson_plan`) → ได้ `document_stream` (flat, ไม่มี section structure)
4. เปรียบเทียบ: จำนวน section, ประเภท section, ความครบของเนื้อหา, การรักษาตาราง, โครงสร้าง

## ผลการทดสอบ

| ไฟล์ | DOCX sections | DOCX section types | DOCX ตาราง | DOCX ตัวอักษร | PDF layout | PDF nodes | PDF ตัวอักษร | fuzzy % | token-sort % | partial % | coverage |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ส่วนนำแผน.docx | 3 | header, objectives, activities | 16 | 23,451 | INLINE_BLOCK | 296 | 30,631 | 79 | 81 | 76 | 41.7% |
| แผนที่-1.docx | 6 | header, objectives, activities, assessment, activities, conclusion | 8 | 14,033 | MIXED | 145 | 16,444 | 76 | 80 | 72 | 45.0% |
| แผนที่-11.docx | 6 | header, objectives, activities, activities, assessment, assessment | 7 | 12,641 | MIXED | 133 | 15,083 | 73 | 76 | 69 | 34.8% |
| แผนที่-12.docx | 5 | header, objectives, activities, activities, assessment | 12 | 20,760 | MIXED | 232 | 24,730 | 72 | 75 | 70 | 32.8% |
| แผนที่-13.docx | 6 | header, objectives, activities, activities, assessment, activities | 5 | 10,542 | MIXED | 113 | 12,702 | 77 | 81 | 74 | 48.8% |
| แผนที่-2.docx | 7 | header, objectives, activities, resources, conclusion, assessment, activities | 7 | 15,519 | MIXED | 211 | 19,975 | 73 | 77 | 73 | 43.6% |
| แผนที่-5.docx | 6 | header, objectives, activities, conclusion, assessment, activities | 7 | 12,593 | MIXED | 157 | 15,676 | 73 | 78 | 69 | 37.1% |
| แผนที่-6.docx | 6 | header, objectives, activities, conclusion, assessment, activities | 6 | 11,769 | MIXED | 149 | 14,434 | 73 | 77 | 68 | 35.2% |
| แผนที่-8.docx | 8 | header, objectives, activities, activities, assessment, assessment, conclusion, assessment | 11 | 18,888 | MIXED | 242 | 23,821 | 71 | 75 | 65 | 38.9% |

## สรุปความแม่นยำ

|  metric | DOCX | PDF |
|---|---|---|
| คู่ไฟล์ที่เปรียบเทียบ | 9 | 9 |
| ค่าเฉลี่ย section ที่สกัดได้ | **5.9** | 0 (flat stream) |
| ค่าเฉลี่ยตารางที่รักษาไว้ | **8.8** (Markdown) | ไม่ตรวจพบ |
| ค่าเฉลี่ย fuzzy ratio | — | **74.1%** |
| ค่าเฉลี่ย token-sort ratio | — | **77.8%** |
| ค่าเฉลี่ย partial ratio | — | **70.7%** |
| ค่าเฉลี่ย content coverage | — | **39.8%** |
| structure score (typed sections, no LLM) | **1.0** | **0.0** |

## การวิเคราะห์

### 1. การตรวจจับ Section (โครงสร้างแผน)

- **DOCX**: สกัด section ได้ **5.9 ส่วนเฉลี่ยต่อแผน** แบบ deterministic (ไม่ต้องเรียก LLM) — แต่ละ section มี `section_key` ที่ typed (objectives, activities, assessment, conclusion, ...) พร้อม `content_markdown` ที่แก้ไขได้ทีละส่วนผ่าน HITL
- **PDF**: สกัดเป็น flat `document_stream` (ไม่มี section structure) — ต้องส่งให้ LLM ทำ section detection ทั้งหมด (structure score = **0.0**)

### 2. การรักษาตาราง

- **DOCX**: ตารางในแผนถูกแปลงเป็น Markdown table อยู่ใน `content_markdown` ของ section ที่เกี่ยวข้อง (เฉลี่ย **8.8 ตาราง/แผน**)
- **PDF**: ตรวจจับ layout เป็น `TABLE_GRID` ได้ แต่ใน mode `lesson_plan` ไม่ได้ serialize โครงสร้างตาราง เป็น Markdown — ต้องพึ่ง LLM อ่านจาก stream

### 3. ความครบของเนื้อหา (Content Coverage)

- **DOCX → PDF coverage**: เฉลี่ย **39.8%** ของเนื้อหา DOCX ปรากฏใน PDF stream (ส่วนที่หายไปส่วนใหญ่เป็นเซลล์ในตารางและเนื้อหาในรูป)
- **Fuzzy ratio**: เฉลี่ย **74.1%** (lower bound — PDF text ผ่าน spatial graph อาจมี noise/reflow)

### 4. ข้อสรุป

- **DOCX extraction** สำหรับแผนการสอน **แม่นกว่า** PDF ทุกมิติ: มี section structure (typed), รักษาตารางเป็น Markdown, ไม่ต้องพึ่ง LLM ในการตรวจจับโครงสร้าง
- **PDF extraction** สำหรับแผนการสอนยังต้องพึ่ง LLM ในการ ตรวจจับ section และอ่านตาราง — เหมาะสำหรับกรณีที่มีแค่ PDF เท่านั้น ไม่ใช่ทางเลือกแรก
- ค่า coverage **39.8%** แสดงว่า PDF สูญเสีย เนื้อหาประมาณ 60.2% ของแผน (ส่วนใหญ่เป็นเซลล์ในตารางและเนื้อหาในรูปภาพ)

## คู่ไฟล์ที่ใช้

- `ส่วนนำแผน.docx` → sections: 3 (header, objectives, activities), tables: 16, coverage: 41.7%
- `แผนที่-1.docx` → sections: 6 (header, objectives, activities, assessment, activities, conclusion), tables: 8, coverage: 45.0%
- `แผนที่-11.docx` → sections: 6 (header, objectives, activities, activities, assessment, assessment), tables: 7, coverage: 34.8%
- `แผนที่-12.docx` → sections: 5 (header, objectives, activities, activities, assessment), tables: 12, coverage: 32.8%
- `แผนที่-13.docx` → sections: 6 (header, objectives, activities, activities, assessment, activities), tables: 5, coverage: 48.8%
- `แผนที่-2.docx` → sections: 7 (header, objectives, activities, resources, conclusion, assessment, activities), tables: 7, coverage: 43.6%
- `แผนที่-5.docx` → sections: 6 (header, objectives, activities, conclusion, assessment, activities), tables: 7, coverage: 37.1%
- `แผนที่-6.docx` → sections: 6 (header, objectives, activities, conclusion, assessment, activities), tables: 6, coverage: 35.2%
- `แผนที่-8.docx` → sections: 8 (header, objectives, activities, activities, assessment, assessment, conclusion, assessment), tables: 11, coverage: 38.9%