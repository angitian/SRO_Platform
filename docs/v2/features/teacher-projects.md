# Feature: โครงการครู / งบประมาณ (Teacher Projects)

> แผนย่อยของ [PLAN.md](../PLAN.md) Phase D

## 1. วัตถุประสงค์
ให้ครูเสนอโครงการ (กิจกรรม/สื่อ/อบรม) พร้อมงบประมาณ → school_admin อนุมัติ → ตามเบิกจ่าย/สรุป ใช้ RBAC workflow 2 ชั้นที่มีอยู่แล้ว ไม่ต้องสร้างระบบสิทธิ์ใหม่

> **v2.0 MVP (sro 2.01 มิติ 4 — Personal Portal):** ข้อมูลโครงการ/งบนี้เป็น 1 ใน 4 การ์ดของหน้า **Personal Portal** (ตารางวันนี้ · สอนแทน · เวร/กรรมการ · โครงการ/งบ) — ฟีเจอร์นี้ทำส่วน "โครงการ/งบ" ส่วน portal รวมข้อมูลมาจาก timetable + substitute_logs + teacher_projects (ดู [sro-v2-gap-analysis.md](sro-v2-gap-analysis.md) §5)

## 2. Data Model (ใหม่ใน `plugins/kru/models.py`)

| ตาราง | คอลัมน์หลัก | FK |
|---|---|---|
| `teacher_projects` | school_id, teacher_id, title, description, category, budget_amount, budget_spent, status, fiscal_year, start_date, end_date, approved_by, approved_at, is_active | → school, teachers, users (approved_by) |
| `project_expenses` | project_id, amount, description, expense_date, receipt_path, recorded_by | → teacher_projects, users |

Status flow: `draft → submitted → approved / rejected → completed` (+ `cancelled`)
Scope: ทุก query filter `school_id` + `is_active` (AGENTS ข้อ 4) + `fiscal_year` (กันปีปนกันเหมือน academic_year)

## 3. งาน Backend

- **API** (RBAC ทุก endpoint):
  - `POST /kru/projects` — ครูสร้าง (draft/submitted) — `require_role(["teacher","school_admin"])`
  - `PUT /kru/projects/{id}` — เจ้าของแก้; submitted แล้วแก้ไม่ได้
  - `POST /kru/projects/{id}/submit` — ส่งอนุมัติ (เจ้าของ)
  - `POST /kru/projects/{id}/approve` / `/reject` — **school_admin/admin เท่านั้น** (`require_role(["school_admin","admin"])`)
  - `POST /kru/projects/{id}/expenses` — บันทึกค่าใช้จ่าย (เจ้าของ, หลัง approved)
  - `GET /kru/projects` — รายการ (ครูเห็นของตัวเอง + ของโรงเรียนถ้า school mode; school_admin เห็นทั้งหมดในโรงเรียน)
  - `GET /kru/projects/summary?fiscal_year` — รวมงบ/เบิกต่อหมวด (school_admin)
- **ยอดงบ:** `budget_spent` อัปเดตจาก `project_expenses` (sum) — ห้ามเกิน `budget_amount` (validation)
- **Audit:** ทุก approve/reject → `audit_log` (ใคร/เมื่อไหร่/สถานะ)

## 4. Frontend
- หน้า `frontend/app/plugins/kru/projects/` — รายการ + สร้าง + ฟอร์มอนุมัติ (ปุ่มเฉพาะ role) + สรุปงบ
- หน้า summary: การ์ด งบรวม/เบิกแล้ว/คงเหลือ + ตารางรายโครงการ (filter ปีงบ/หมวด/สถานะ)
- UI แสดง role-based action ตาม `user.role` (มีใน auth-store อยู่แล้ว)

## 5. จุดเชื่อมกับระบบเดิม
- RBAC (`require_role`, `get_current_teacher`) ← workflow อนุมัติ
- `Teacher.school_id` ← scope
- `audit_log` / `file_activity` ← log การอนุมัติ (ถ้ามีใบเสร็จ → เก็บ pattern `DocumentAsset`)

## 6. Acceptance Criteria
- [ ] ครูสร้าง/ส่งโครงการ → school_admin อนุมัติ → ครูเห็นสถานะอัปเดต (เต็ม flow ผ่าน proxy)
- [ ] ครูคนอื่น/ครูต่างโรงเรียน เปิดโครงการคนอื่นไม่ได้ (403) + เปลี่ยนสถานะไม่ได้
- [ ] บันทึกค่าใช้จ่ายเกินงบ → 400 พร้อมข้อความ
- [ ] สรุปงบ `fiscal_year` ถูก (ไม่ปนปี)
- [ ] ทุก approve/reject มี audit log

## 7. ประมาณการ
Models + API + workflow + summary: ~1–2 wk · Frontend 2 หน้า: ~1–2 wk (คนเดียว + AI)

## 8. ADR ที่ต้องเขียน
ไม่จำเป็นต้องแยก ADR ถ้าไม่มี decision ใหม่ — ใช้กฎ RBAC/audit เดิม; ถ้ามี "งบหลายปี/rollover" ค่อยเขียน ADR เพิ่ม
