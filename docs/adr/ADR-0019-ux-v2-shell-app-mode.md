# ADR-0019: App Mode (SCHOOL/STANDALONE) frontend-only + 4-group navigation

- สถานะ: Accepted
- วันที่: 2026-10-14
- เกี่ยวข้อง: docs/v2/features/ux-ui-v2.md §7, frontend/components/layout/nav-model.ts

## บริบท (Context)

- ต้องการ sidebar ตาม workflow ครูจริง 4 กลุ่ม + หน้าแรก "ภาพรวมวันนี้" (Today Cockpit)
  + คลังแอป `/apps` — แต่ backend มีแค่ 7 roles (`admin, school_admin, teacher, viewer,
  mep_head, academic_head, director`) — **ไม่มี role `standalone_user`**
- การตัดสินใจ: โหมด `SCHOOL | STANDALONE` เป็น concept ฝั่ง frontend เท่านั้น —
  ครูที่ยังไม่มีสังกัดโรงเรียน (ไม่มี `school_id` ใน teacher profile) ควรเห็น UI
  ที่เหมาะกับครูอิสระ (ซ่อนงานบริหารโรงเรียน)

## การตัดสินใจ (Decision)

1. **App Mode = frontend-only model** (`frontend/lib/context/app-mode-context.tsx`):
   - ค่าเริ่มต้น: `kru_teacher_profile.school_id` (localStorage) มีค่า → `SCHOOL`,
     ไม่มี → `STANDALONE`
   - ผู้ใช้สลับเองได้ที่ header (ModeSwitcher) — persist `localStorage["sro-app-mode"]`
   - **ไม่แตะ backend / DB / RBAC** — backend ยังบังคับสิทธิ์ของตัวเอง (เช่น
     `/kru/calendar/pacing` ยัง 403 สำหรับ teacher) — โหมดเป็นเพียงตัวกรอง UI
2. **Sidebar 4 กลุ่ม** (`components/layout/nav-model.ts` + `Sidebar.tsx`):
   - ① 📌 ประจำวัน · ② 📚 จัดการเรียนรู้ · ③ 🏛️ งานบริหาร & วิชาการ (โหมด SCHOOL เท่านั้น)
   · ④ 🗂️ เครื่องมือทั้งหมด (รวม admin/system role-gated)
   - กลุ่ม/รายการกรองด้วย `modes` + `roles` — กลุ่ม ③ หายอัตโนมัติใน STANDALONE
3. **Routes ตาม spec ที่ยังไม่มี**: สร้าง wrapper/page ใหม่ — `/academic/pacing-telemetry`,
   `/plugins/kru/mission-control/calendar`, `/plugins/kru/timetable/admin`
   - ข้อยกเว้น: `/plugins/kru/workspace/lesson-plans` **ไม่สร้าง** — workspace เป็น
     tab-based (`?tab=`) และ `/workspace/*` โดน dynamic route `[classroom_token]` —
     ลิงก์ "แผนการสอน" ไป `/plugins/kru/workspace` (จุดเลือกวิชา) แทน
4. **Backend enrichment**: `GET /kru/calendar/daily` คืน `classroom_name`,
   `assigned_teacher_name`, `actual_teacher_name`, `room_id` เพิ่ม (backward-compatible)
   — ให้ cockpit render ชื่อวิชา/ห้อง/ครูได้โดยไม่ต้อง join ฝั่ง client

## ผลที่ตามมา (Consequences)

- ดี: mode ไม่ต้อง migration DB; sidebar เข้าใจง่ายตามงานจริง; cockpit ใช้ข้อมูล
  จริงจาก mission control เดิม (no data copy — AGENTS 13)
- เสี่ยง: ครูใน STANDALONE เห็นเมนูน้อยลง — มี ModeSwitcher ให้กลับมา SCHOOL ได้เสมอ
- ต้องจำ: `types/app-context.ts` ใช้ 7 roles จริงจาก backend — **ห้ามเพิ่ม role
  ที่ backend ไม่มี**; การ์ดแอปใน `/apps` ใช้ `resolveAppAccess` (UI gate) —
  backend RBAC ยังเป็นตัวบังคับจริง
- หมายเหตุ: ระบบยังไม่มี period time config (เวลาคาบ 08.30 ฯลฯ) — cockpit แสดง
  "คาบ N" เท่านั้น; ถ้าต้องการเวลา ต้องเพิ่มตาราง config (งานนอกขอบเขต)

## ทางเลือกที่ปฏิเสธ (Alternatives)

- เพิ่ม role `standalone_user` ใน backend: ต้อง migration + RBAC + schema —
  เกินขอบเขต UX refactor; โหมดหน้า UI ไม่กระทบ data layer
- sidebar 6 กลุ่มเดิม (ภาพรวม/งานวันนี้/จัดการเรียนรู้/วิชาการ/ระบบ/แพลตฟอร์ม):
  ซ้ำซ้อนกับคลังแอป และไม่ตรง mental model ครูจริง (UX review ≤7)

---

## อัปเดต 2026-10-14 (หลัง implement + ใช้จริง)

### 1. Fix: โหมดเริ่มต้นเป็น STANDALONE ผิดพลาดหลัง login ครั้งแรก
- สาเหตุ: `AppModeProvider` infer โหมดครั้งเดียวตอน mount — profile
  (`kru_teacher_profile`) ยังไม่ถูกเขียน (AppHeader fetch `/teacher-profile/me` แบบ async)
- แก้: เพิ่ม `refreshProfile()` ใน context — re-read localStorage + re-infer โหมด
  **เฉพาะเมื่อ user ยังไม่ได้เลือกเอง** (ไม่มี `sro-app-mode`); เรียกเมื่อ
  login/user เปลี่ยน + storage event + AppHeader เรียกหลังเขียน profile
- เพิ่ม: cockpit แสดง state "ยังไม่มีข้อมูลโรงเรียน" ถ้า calendar APIs 403
  (บัญชีไม่มี teacher profile/school) — แทน error list เดิม

### 2. Super admin full access (dev)
- `resolveAppAccess`: role `admin` → SCHOOL_LICENSE เข้าได้ทุกโหมด (ข้ามล็อก)
- Sidebar: role `admin` → ข้าม `modes` filter (กลุ่ม ③ โชว์แม้ STANDALONE)

### 3. Dev Role Preview (ทดสอบ UI หลายบทบาทโดยไม่ต้อง login/logout)
- `auth-store`: `roleOverride` + `setRoleOverride` + selector `selectEffectiveRole`
  = `roleOverride` ถ้า role จริง = admin (ไม่งั้น role จริง) — persist + เคลียร์ตอน logout
- v2 shell (sidebar/cockpit/pacing/apps/mode) อ่าน **effective role** ทั้งหมด
- `RoleSwitcher` (header, แสดงเฉพาะ admin): dropdown 7 บทบาท + chip "ทดสอบ: {role}" + reset
- **ข้อจำกัด:** UI preview เท่านั้น — backend ยังบังคับ RBAC ด้วย token จริง;
  หน้า admin เดิม (users/rbac/usage) ใช้ role จริงเสมอ

### 4. Mode switch ไม่ hard-block เมื่อยังไม่ผูกโรงเรียน (2026-10-14)
- สาเหตุ: `ModeSwitcher` เคย `disabled` ปุ่ม SCHOOL เมื่อ `!schoolId` ("ยังไม่ผูกโรงเรียน")
  → super admin ที่สลับบทบาท (RoleSwitcher) เป็น school_admin/academic_head เลือกโหมด
  โรงเรียนไม่ได้ → การ์ด School License (staff-directory ฯลฯ) ล็อกทุกบทบาท
- แก้: โหมดเลือกได้เสมอทั้งสองโหมด; กรณียังไม่ผูกโรงเรียน (ไม่มี profile หรืออยู่ใน
  UNASSIGNED school — เช็ค `school_name === "ยังไม่ระบุโรงเรียน"`) แสดง hint
  "(ยังไม่ผูกโรงเรียน — ระบบเลือกโรงเรียนอัตโนมัติ)" แทนการบล็อก
- เหตุผล: โหมดเป็น frontend-only concept อยู่แล้ว; การ scope โรงเรียนจริงถูกจัดการ
  ฝั่ง backend (`resolve_school_context` — ADR-0020 fallback: manager role ไม่มี
  Teacher ผูก → ใช้ school เดียวที่เปิด `school_mode_enabled`) — การบล็อกปุ่มฝั่ง
  UI จึงซ้ำซ้อนและปิดกั้น dev preview
