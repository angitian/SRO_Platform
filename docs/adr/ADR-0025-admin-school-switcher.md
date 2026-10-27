# ADR-0025: Admin school switcher (`?school_id=`) — super admin จัดการหลายโรงเรียนโดยไม่ผูก Teacher profile

- **สถานะ:** Accepted
- **วันที่:** 2026-10-20
- **ตัดสินใจ:** ให้ `admin` (platform-level) เลือกโรงเรียนที่ต้องการจัดการผ่าน `?school_id=` — ไม่บังคับสร้าง/ผูก Teacher profile อีกต่อไป; non-admin **ถูก ignore** พารามิเตอร์นี้เสมอ (กันเลื่อนขั้นสิทธิ์ข้ามโรงเรียน)

## บริบท/ปัญหา

- `resolve_school_scope` เดิมนับ `admin` เป็น manager ผูกโรงเรียน (ร่วมกับ `school_admin`/`academic_head`) — เมื่อมี **หลาย** โรงเรียนที่ `school_mode_enabled` และ admin ไม่มี Teacher profile → 403 "พบหลายโรงเรียน… โปรดผูก Teacher profile" ในทุกโมดูลที่ resolve อัตโนมัติ (staff, timetable, govdoc, calendar)
- ผู้ใช้ยืนยัน: super admin ไม่ควรถูกบังคับกรอกโปรไฟล์ตัวเองเพื่อจัดการโรงเรียน
- หน้า admin (RBAC/permissions matrix) รับ `?school_id=` อยู่แล้ว — ปัญหาอยู่ที่โมดูล KRU ที่ผูกโรงเรียนเท่านั้น

## การตัดสินใจ

### 1. Resolver (`app/services/school_context.py`)
- เพิ่ม branch `role == "admin"`: (1) `explicit_school_id` ที่ validate กับตาราง `School` (ต้อง `is_active`) → (2) Teacher profile ที่ผูกอยู่ (ถ้ามี) → (3) unique enabled school → (4) error "กรุณาเลือกโรงเรียน" (ไม่ใช่ "ผูก Teacher profile")
- `explicit_school_id` **ถูก ignore สำหรับทุก role อื่น** — privilege-escalation guard: school-scoped account ชี้ไปโรงเรียนอื่นไม่ได้
- เพิ่ม contextvar `_REQUEST_SCHOOL_ID` + `set/get_request_school_id` — `get_current_user` เก็บ `?school_id=` ไว้ตอน auth เพื่อให้ body-call resolvers (เช่น `_resolve_school_id(db, user)` ของ timetable) เห็นค่านี้ **โดยไม่ต้องแก้ signature ของ endpoint หลายสิบตัว**

### 2. Shared dependency (`app/api/dependencies/rbac.py`)
- `require_school_scope` อ่าน `?school_id=` จาก Query หรือ contextvar, parse UUID, แล้ว delegate ให้ `resolve_school_scope`
- admin ไม่เลือก/เลือกผิด → 400; non-admin scope หาย → 403 (พฤติกรรมเดิม)

### 3. โมดูลที่ wire
- `staff_assignments.py`, `timetable.py`, `timetable_schedules.py`, `timetable_variants.py`, `govdoc.py`, `calendar.py` — ทั้งหมด delegate ไปที่ shared resolver
- **calendar พิเศษ:** teacher/`mep_head` ยัง self-scope ด้วย `teacher.id` ของตัวเอง (daily/tasks/complete) — แยก helper สำหรับ "โรงเรียนที่ดูแล" vs "ครูที่เป็นเจ้าของงาน"
- `_shared.py`/`classroom.py`/scoring/assessment — **ไม่แตะ** เป็น teacher-personal flow (auto-provision profile บน write เท่านั้น)

### 4. Frontend
- `lib/context/admin-school-context.tsx` (`AdminSchoolProvider`, persist `localStorage["sro-admin-school-id"]` — ใช้ **role จริง** ไม่ใช่ preview override)
- `lib/api.ts`: `setAdminSchoolScope` + interceptor ใน `postgresApi` — แนบ `school_id` ให้ทุก request ที่ยังไม่ได้ระบุเอง (จุดเดียวครอบทุกโมดูล; cache key มี params อยู่แล้วจึงไม่ชน)
- `components/admin/AdminSchoolSelector.tsx` (+ `AdminSchoolGate`) — SearchableSelect จาก `/admin/schools`; admin ยังไม่เลือก → เห็นการ์ด prompt แทน error
- ใส่ใน: StaffDirectoryContainer, timetable page, TimetableWorkspace, govdoc, mission-control, calendar-focus-view; Sidebar แสดงชื่อโรงเรียนที่กำลังจัดการ
- ทุก load effect มี `adminSchoolId` เป็น dep + guard `needsSchoolSelection` → เปลี่ยนโรงเรียน = reload ทั้งหน้า

## ผลที่ตามมา

- ดี: super admin จัดการ N โรงเรียนจากบัญชีเดียว ไม่ต้องมี Teacher profile; resolver รวมศูนย์ — ทุกโมดูลพฤติกรรมเหมือนกัน
- ต้องจำ: `?school_id=` มีผล **เฉพาะ role=admin ที่ backend** — ส่งมาโดย non-admin จะถูกเมินเงียบๆ (tests ครอบไว้); PDPA/school isolation ไม่เปลี่ยน — admin เลือกดูทีละโรงเรียนเท่านั้น ไม่มี cross-school read
- เสี่ยง: endpoint ใหม่ที่ลืมผ่าน shared resolver จะกลับไปพฤติกรรมเดิม — กติกา: school-bound endpoint ต้องใช้ `require_school_scope`/`resolve_school_scope` เท่านั้น

## ทางเลือกที่ปฏิเสธ

- **บังคับ admin สร้าง Teacher profile แล้วสลับโปรไฟล์** → ขัด intent ผู้ใช้ (admin ไม่ใช่ครู) และเปลี่ยนโรงเรียนไม่ได้
- **เพิ่ม `school_id` param ใน signature ทุก endpoint** → แกะหลายสิบจุด; contextvar ให้ผลเดียวกันโดย endpoint body ไม่เปลี่ยน
- **ส่ง school_id ใน header/body** → query param ตรงกับแนวทางเดิมของ permissions matrix และง่ายต่อการทดสอบ

## ไฟล์หลัก

- `backend/app/services/school_context.py`, `backend/app/api/dependencies/rbac.py`, `backend/app/api/deps.py`
- `backend/app/api/v1/kru/{staff_assignments,timetable,timetable_schedules,timetable_variants,govdoc,calendar}.py`
- `frontend/lib/context/admin-school-context.tsx`, `frontend/lib/api.ts`, `frontend/components/admin/AdminSchoolSelector.tsx`, `frontend/components/layout/Sidebar.tsx`
- `backend/tests/kru/unit/test_school_context.py`, `backend/tests/kru/integration/test_admin_school_scope.py`
