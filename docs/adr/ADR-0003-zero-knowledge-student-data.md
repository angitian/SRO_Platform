# ADR-0003: Zero-knowledge ข้อมูลนักเรียน (PDPA)

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — อ้างอิง STUDENT_ANONYMIZATION_PDPA_PLAN)

## บริบท (Context)

ระบบเก็บข้อมูลนักเรียน (ชื่อ, เลขประจำตัว) ซึ่งเป็นข้อมูลส่วนบุคคลตาม พ.ร.บ. คุ้มครองข้อมูลส่วนบุคคล (PDPA) — ถ้า DB รั่ว ชื่อจริงนักเรียนจะรั่วด้วย และถ้า key เข้ารหัสอยู่กับ data ที่เดียวกันก็กันขโมยไม่ได้

## การตัดสินใจ (Decision)

**ห้ามเก็บ plaintext ชื่อ/เลขประจำตัวนักเรียนใน DB** (AGENTS.md ข้อ 3):

- `students` table: ใช้ `anonymized_id` + `encrypted_name` / `encrypted_student_id` เท่านั้น
- เข้ารหัสแบบ zero-knowledge: key ของครูแยกจาก data, ฝั่ง client มีส่วน (ดู `frontend/lib/aes-gcm.ts`, `keyring.ts`, `reencryption.ts`)
- มี consent tracking (`teacher_consents`) + audit log + data retention policy

ไฟล์หลัก: `app/api/v1/students/`, `app/api/v1/teacher_consents/`, `app/services/encryption.py`, `docs/DATA_RETENTION_POLICY.md`, `docs/v2/plans/STUDENT_ANONYMIZATION_PDPA_PLAN.md`

## ผลที่ตามมา (Consequences)

- ดี: DB รั่ว ≠ ข้อมูลนักเรียนรั่ว; ผ่านเกณฑ์ PDPA/สพฐ.; สร้างความน่าเชื่อถือ B2G
- เสี่ยง: ระบบซับซ้อน (key management, re-encryption, key recovery — ดู `docs/KEY_RECOVERY.md`); dev ใหม่เผลอใส่ plaintext ได้ → ต้องมี rule ใน AGENTS.md + code review
- ต้องจำ: ทุกครั้งที่แตะ student data ต้องทำตาม skill `pdpa-compliance`; ห้าม log ชื่อจริง

## ทางเลือกที่ปฏิเสธ (Alternatives)

- เก็บ plaintext + เข้ารหัสทั้ง DB (rest) — กันได้แค่ไฟล์ที่ขโมย ไม่กันคนใน/query ผิด
- ไม่เก็บข้อมูลนักเรียนเลย — ขัดกับฟีเจอร์ gradebook/analytics
