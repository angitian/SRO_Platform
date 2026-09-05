# ADR-0002: Extraction แบบ Deterministic-first (LLM เป็นตัวสำรอง)

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — ตัดสินใจจริงช่วง P1/P5, ก.ค. 2026)

## บริบท (Context)

เดิมการสกัดข้อสอบ/แผนการสอนส่งเข้า LLM หมดทุกอย่าง — แพง, ช้า, ผลไม่ deterministic (ข้อเดียวกันสกัดได้ไม่เหมือนกัน), และ LLM เดา structure ผิดบ่อย (นับข้อผิด, section หาย, อ่านตารางผิด)

## การตัดสินใจ (Decision)

สกัดแบบ deterministic ก่อน (กฎ/โครงสร้างชัดเจน ไม่ใช้ AI) แล้วค่อยเรียก LLM เฉพาะที่ติด:

```
ไฟล์ → parser (PDF spatial graph / DOCX Mammoth) → structured payload
     → extraction_validator.py (ตรวจ deterministic: นับข้อ, section, ตาราง)
     → ผ่าน → ข้าม LLM ไปเลย
     → ตก  → llm_verifier.py (LLM ช่วยแก้เฉพาะจุด)
```

อ้างอิง: `plugins/kru/extraction_validator.py`, `plugins/kru/llm_verifier.py`, `plugins/kru/docx_payload.py` และ FINAL_REPORT: "Deterministic-first — LLM verifier เรียกเฉพาะเคสที่ deterministic ติด"

## ผลที่ตามมา (Consequences)

- ดี: ถูก (ประหยัด token), เร็ว, ผลซ้ำได้ (deterministic), validation ฟรีโดยไม่ต้องรอ LLM
- เสี่ยง: ไฟล์รูปแบบใหม่ๆ ที่ parser รู้จักไม่ครบจะตก validation → ต้องเพิ่มกฎ parser มากกว่าเพิ่ม prompt
- ต้องจำ: ก่อนเพิ่ม "ขั้นตอน AI" ใหม่ ให้ถามก่อนว่า deterministic ทำได้ไหม — AI ต้องเป็นตัวสุดท้ายไม่ใช่ตัวแรก

## ทางเลือกที่ปฏิเสธ (Alternatives)

- LLM-first (เดิม): แพง/ช้า/ไม่ deterministic/โครงสร้างพลาดบ่อย — ต้นตอของ bug หลายตัว
