# ADR-0009: RBAC + RLS แบบ school-mode

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — อ้างอิง docs/v2/plans/RBAC_SCHOOL_MODE_PLAN.md)

## บริบท (Context)

ระบบมีผู้ใช้หลายบทบาท (admin ระบบ, admin โรงเรียน, ครู, นักเรียน?) — ถ้า filter ด้วยโค้ดอย่างเดียว (application-level) มีความเสี่ยง:
- เผลอไม่ filter → ครูเห็นข้อมูลโรงเรียนอื่น / นักเรียนคนอื่น
- query แบบ raw SQL หรือ report เจาะ RLS ไม่ได้

## การตัดสินใจ (Decision)

สองชั้น: **RBAC (บทบาท) + RLS (แถว)**:

- RBAC: `app/api/dependencies/rbac.py` — role check บน endpoint (admin/teacher) + scope per school
- RLS: `app/database/` — PostgreSQL Row-Level Security บังคับที่ระดับ DB (กันพลาดจาก query ที่ลืม filter)
- ครูผูกกับโรงเรียนผ่าน `Teacher.school_id` → ข้อมูลทุกอย่าง scope ด้วย school/teacher (AGENTS.md ข้อ 4)

แผนเต็ม: `docs/v2/plans/RBAC_SCHOOL_MODE_PLAN.md`

## ผลที่ตามมา (Consequences)

- ดี: กันข้อมูลข้ามโรงเรียนแม้ query พลาด; audit/ความน่าเชื่อถือ (สำคัญต่อ B2G)
- เสี่ยง: RLS กับ SQLite (test) ใช้ไม่ได้ → logic ต้องมี fallback/ทดสอบอีกทาง; RLS + raw SQL ต้องระวัง syntax
- ต้องจำ: endpoint ใหม่ที่คืนข้อมูลครู/นักเรียน ต้องมี RBAC dependency + scope filter; เพิ่ม role ใหม่ต้องอัปเดตทั้ง RBAC และ RLS

## ทางเลือกที่ปฏิเสธ (Alternatives)

- filter ในโค้ดอย่างเดียว — พลาดจุดเดียว = รั่วทั้งโรงเรียน (และตอนนี้หลาย query เป็น raw SQL)
- ไม่มี RLS รอ "ทีหลัง" — ยิ่งโค้ดโตยิ่งแก้ยาก
