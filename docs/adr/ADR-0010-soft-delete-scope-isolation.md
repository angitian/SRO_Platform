# ADR-0010: Soft-delete ต้องมี scope isolation (document_id เสมอ)

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — จากบั๊กจริง AGENTS.md ข้อ 10)

## บริบท (Context)

`AssessmentItem` มี soft-delete (deactivate) — เดิมมีโค้ด soft-delete โดย filter แค่ `lesson_plan_id`:

```
AssessmentItem.lesson_plan_id == X  → deactivate
```

แต่ lesson plan หนึ่งอันผูกกับหลาย document → **deactivate ข้อสอบของ document อื่นที่ใช้ lesson plan ร่วมกันไปด้วย** = ข้อมูลนักเรียน/ข้อสอบหายจากหน้าจอแบบไม่รู้ตัว

## การตัดสินใจ (Decision)

**Soft-delete ต้อง scope ด้วย `document_id` เสมอ** (AGENTS.md ข้อ 10):

```python
AssessmentItem.document_id.in_([str(doc_uuid), doc_uuid.hex])  # + both-format (ADR-0004)
```

ห้าม soft-delete ด้วย `lesson_plan_id` เพียงลำพัง; หลักการเดียวกันกับ entity อื่น: filter `is_active` + scope (`teacher_id`/`school_id`/`document_id`)

## ผลที่ตามมา (Consequences)

- ดี: การ deactivate ไม่รั่วข้าม document; ข้อมูลไม่ "หาย" แบบเงียบๆ
- เสี่ยง: ลืมใส่ scope ใน query ใหม่ → ต้องมี code review + test ต่อ soft-delete
- ต้องจำ: เขียน query ที่เป็น "ลบ/ปิด/deactivate" ทุกครั้ง ให้ถามตัวเองว่า "scope ครบไหม" — ดู rule ข้อ 10 ใน AGENTS.md

## ทางเลือกที่ปฏิเสธ (Alternatives)

- Hard delete จริงๆ — เสียประวัติ/audit, กู้คืนไม่ได้
- Soft-delete แบบ global (id อย่างเดียว) — เดิม, รั่วข้าม document ตามที่เจอ
