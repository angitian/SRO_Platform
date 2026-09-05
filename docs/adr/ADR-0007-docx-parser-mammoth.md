# ADR-0007: DOCX parser = Mammoth + BeautifulSoup

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — ตัดสินใจจริงช่วง P1, FINAL_REPORT)

## บริบท (Context)

เดิมสกัดเฉพาะ PDF (PyMuPDF + spatial graph) — อัปโหลด `.docx` แล้วได้ HTTP 500 เพราะ PyMuPDF อ่าน DOCX ไม่ได้ และ:
- ตารางในแผน/ข้อสอบหาย (อ่านเฉพาะ paragraph)
- ไม่มี structured JSON เก็บไว้ใช้ต่อ (item bank, exam assembly)

## การตัดสินใจ (Decision)

เพิ่ม pipeline DOCX ขนานกับ PDF (FINAL_REPORT: "Mammoth → HTML → BeautifulSoup"):

- ตรวจสกุลไฟล์ก่อน → `.pdf` ไป PyMuPDF เดิม, `.docx` ไป `docx_to_payload` (Mammoth แปลงเป็น HTML → BeautifulSoup สกัด structure)
- เก็บ `structured_json` (exam) / `sections` (lesson plan) ลง column เฉพาะ พร้อม `pipeline_version`
- Payload contract เดียวกับ PDF → downstream (LLM/OBEC/save) ไม่ต้องแก้

ไฟล์: `plugins/kru/docx_payload.py`, `plugins/kru/document_processor.py`, `plugins/kru/docx_exporter.py` (+ benchmark ใน `docs/DOCX_PDF_BENCHMARK.md`)

## ผลที่ตามมา (Consequences)

- ดี: รับ DOCX ได้, รักษา table/section/รูป, เก็บ structured JSON ต่อยอด item bank, round-trip export/reimport ได้
- เสี่ยง: parser 2 ชุดต้องรักษาให้ behavior ตรงกัน (มี benchmark คุม); ไฟล์รูปแบบใหม่ (ตารางซ้อน, text box) อาจหลุด
- ต้องจำ: เปลี่ยน parser ต้องรัน benchmark (`docs/DOCX_PDF_BENCHMARK.md`) ก่อน merge

## ทางเลือกที่ปฏิเสธ (Alternatives)

- แปลง DOCX → PDF ก่อนแล้วค่อยสกัด PDF — เสียคุณภาพ (ตาราง/รูปเพี้ยน), เสียเวลา
- ใช้ไลบรารีอื่น (python-docx อ่านตรง) — ยุ่งกับ layout/ตารางซับซ้อน; Mammoth ให้ HTML กลางที่สกัดง่ายกว่า
