# app/admin — Admin UI

## วัตถุประสงค์
หน้าสำหรับ admin ระบบและ school_admin: **ภาพรวมระบบ (Overview)**, users, RBAC management, usage (LLM/ไฟล์/audit + กราฟ), health (sparkline + queue donut), key-management (encryption keys), curriculum-import

## ทำไมมีโมดูลนี้
งาน admin แยกจากหน้าครู/ผู้ใช้ทั่วไป — RBAC ฝั่ง backend บังคับ endpoint เหล่านี้ (ADR-0009)

## โครงสร้าง Navigation (ปรับใหม่ — แยกตามบทบาท + จัดกลุ่มตามฟังก์ชัน)
Sidebar (`components/layout/sidebar.tsx`) ใช้ `ADMIN_NAV_GROUPS` — 4 กลุ่ม พร้อม role gating ราย item:
- **ภาพรวม / Overview**: ภาพรวมระบบ (System Overview) — `[admin, school_admin]`
- **ผู้ใช้และสิทธิ์ / Users & Access**: จัดการผู้ใช้ (User Management) `[admin]` · โครงสร้างและสิทธิ์ (Structure & Access) `[admin, school_admin]`
- **การใช้งานและความปลอดภัย / Usage & Security**: การใช้งานและ Log (Usage & Audit) `[admin, school_admin]` · จัดการกุญแจ (Key Management) `[admin, school_admin]`
- **ระบบ / System**: สุขภาพระบบ (System Health) `[admin, school_admin]` · นำเข้าหลักสูตร (Curriculum Import) `[admin]`

### Role matrix
| หน้า | admin | school_admin | หมายเหตุ |
|---|---|---|---|
| `/admin` (Overview) | ✅ ทั้งระบบ | ✅ เฉพาะโรงเรียน | scope badge แสดงใน header |
| `/admin/users` | ✅ | ❌ (ซ่อน — backend admin-only) | |
| `/admin/rbac-management` | ✅ | ✅ (scope โรงเรียนตัวเอง) | เดิม "จัดการสิทธิ์ (RBAC Management)" → rename เป็น "โครงสร้างและสิทธิ์ (Structure & Access)" |
| `/admin/usage` | ✅ | ✅ (scope โรงเรียนตัวเอง) | |
| `/admin/key-management` | ✅ | ✅ (เฉพาะ key โรงเรียนตัวเอง) | |
| `/admin/health` | ✅ เห็นครบ | ✅ เห็นแค่ Status Banner + Pipeline Queues | ซ่อน Services/CPU/RAM/Disk |
| `/admin/curriculum-import` | ✅ | ❌ (ซ่อน — backend admin-only) | |

### Scope badge บน /admin
- `school_admin`: `👁️ มุมมอง: เฉพาะโรงเรียนของคุณ` + ข้อความย่อย "ตัวเลขนี้เป็นข้อมูลเฉพาะโรงเรียนของคุณเท่านั้น"
- `admin`: `🌐 มุมมอง: ทั้งระบบ`

### Health scoping (B4)
- school_admin (ผอ./รอง ผอ./หัวหน้าฝ่ายวิชาการ) เห็นเฉพาะ **Status Banner รวม** + **Pipeline Queues** (คิวตรวจข้อสอบ/ประมวลผลเอกสาร)
- Services (DB/Storage/AI) + System Resources (CPU/RAM/Disk + Sparkline) ซ่อนจาก school_admin — ข้อมูลระบบไม่เกี่ยวกับงานโรงเรียนและสร้างความกังวลโดยไม่จำเป็น
- เงื่อนไขเป็น UI-only (`userRole === "admin"`) — backend ยังอนุญาต school_admin ต่อ `/admin/health`; การปิดที่ backend ต้องเปลี่ยน RBAC (นอกขอบเขตรอบนี้)

## เป็นเจ้าของอะไร
- `page.tsx` — **หน้า Overview** (/admin) — scope badge + KPI 8 ใบ + กราฟ 2×2 (Area/Donut/Bar) + Attention list + Quick links (role-filtered) ไป 6 หน้าย่อย
- `usage/page.tsx` — รวม 10 ส่วนข้อมูล (7 เดิม + 3 ใหม่: time-series, file-activity-summary, auth-audit-summary) — มี auto-retry บางส่วน + กราฟในทุก tab (Area/Donut/Bar+drill-down+FilterChip/Line)
- `users/page.tsx` — CRUD + stat chips + Export CSV + **คอลัมน์โรงเรียน + filter ตามโรงเรียน** (RBAC redesign — แสดง user↔school relationship ผ่าน Teacher join)
- `health/page.tsx` — service cards + ResourceSparkline (localStorage sampling) + QueueDonut (school_admin เห็นเฉพาะ banner + queues)
- `rbac-management/page.tsx` — **3 tabs** (โครงสร้างโรงเรียน landing → โหมดโรงเรียน → สิทธิ์ฟีเจอร์) + scope badge + deep-link ทะเบียนบุคลากร; เพิ่มโรงเรียน/จัดการ admin เป็น popup ในแท็บโครงสร้าง (แท็บ Onboarding ถูกลบ — รวมเข้าหน้าเดียว)
- `key-management/page.tsx`, `curriculum-import/page.tsx`

### RBAC Management — โครงสร้าง 3 Tabs (flow ปรับใหม่)
หน้า `/admin/rbac-management` ("โครงสร้างและสิทธิ์ / Structure & Access") — flow: **landing = ภาพรวมโรงเรียน (N)** → โหมดโรงเรียน → สิทธิ์ฟีเจอร์; **เพิ่มโรงเรียน + จัดการ admin โรงเรียนเป็น popup ในหน้าเดียวกัน** (super admin only)

1. **โครงสร้างโรงเรียน (School Hierarchy)** — `components/admin/rbac/SchoolHierarchyPanel.tsx` (default landing)
   - ภาพรวม: title "ภาพรวมโรงเรียน (N)" + ปุ่ม **"+ เพิ่มโรงเรียน"** (super admin) + search "ค้นหาโรงเรียน..." อยู่บรรทัดเดียวกัน + ตารางทุกโรงเรียน (ชื่อ, รหัส, โหมด pill, จำนวนครู, ผูก user, **admin**, actions) — sortable
   - **"+ เพิ่มโรงเรียน"** → `SchoolFormModal` (popup): ชื่อ*, รหัสโรงเรียน (เลข 10 หลักจากเว็บกระทรวง หรือเว้น = auto `STU####`), สังกัด/ประเภท, จังหวัด, อำเภอ/เขต, ที่อยู่, ติดต่อ (อีเมล/โทร/เว็บ), เปิดโหมดทันที → `POST /admin/schools` → สร้างเสร็จเปิด modal admin ต่อได้เลย
   - **ค้นหาจากข้อมูลกระทรวง (MinistryDirectoryPanel — create mode เท่านั้น):** panel เหนือฟอร์ม ค้น 58k โรงเรียนทั่วประเทศ — input รหัส/ชื่อ + filter จังหวัด→อำเภอ (dependent)+สังกัด → `GET /admin/school-directory/search`; คลิกแถว → autofill ชื่อ/รหัส/จังหวัด/อำเภอ/สังกัด (แก้ต่อได้); ไม่มี `master_edu.db` (503) → panel ซ่อน ใช้กรอกมือเดิม
   - ต่อแถว (super admin): **แก้ไข** (SchoolFormModal — `GET /admin/schools/{id}` prefill + `PUT /admin/schools/{id}`) · **จัดการ admin** (`SchoolAdminsModal`: list admin โรงเรียน → `GET /admin/schools/{id}/admins`; เพิ่ม → `POST /admin/school-admins`; รีเซ็ตรหัส → `POST /admin/school-admins/{id}/reset-password`; ลบ → `DELETE /admin/school-admins/{id}` = ลดบทบาทเป็น viewer — temp password แสดงครั้งเดียวเท่านั้น)
   - **UNASSIGNED school** = แถวพิเศษ + Warning Badge สีส้ม/เหลือง (เตือนให้จัดสังกัดครู) — ไม่มีปุ่มจัดการ
   - school_admin: เห็นแค่โรงเรียนตัวเอง + notice banner "เฉพาะโรงเรียนของคุณ" — ไม่เห็นปุ่มเพิ่ม/จัดการ admin
   - คลิกโรงเรียน (หรือ Enter/Space — keyboard-navigable) → drill-down (breadcrumb + FilterChip) → ตารางครูในโรงเรียน
   - ตารางครู: ชื่อ, อีเมล, ชื่อผู้ใช้ (หรือ pill "ยังไม่ผูก"), สถานะ pill, ปุ่ม ผูก/เลิกผูก/ย้าย — sortable + ลิงก์ "ภาระงาน (ทะเบียนบุคลากร)" → `/plugins/kru/staff`
   - Modals: `LinkUserModal`, `MoveSchoolModal`, `SchoolFormModal`, `SchoolAdminsModal` (ใน `RbacModals.tsx` — ใช้ `AccessibleModal` สำหรับ focus trap/ESC/aria-modal); `ConfirmDialog.tsx` สำหรับยืนยันเลิกผูก/ลบ admin/รีเซ็ตรหัส
2. **ตั้งค่าโหมดโรงเรียน (School Mode)** — `components/SchoolModeSettings.tsx`
   - search ค้นหาโรงเรียน + grid 2 คอลัมน์บน desktop (`grid-cols-1 lg:grid-cols-2`)
   - pill badge (emerald "School Mode เปิด" / slate "Default Mode") + toggle switch
3. **สิทธิ์ฟีเจอร์รายระดับ (Feature Permissions)** — `components/admin/rbac/FeaturePermissionPanel.tsx`

> **ข้อมูลกระทรวง = reference DB แยก (แบบ OBEC):** `powerbi/master_edu.db` (58,223 รร. — ศูนย์ ICT สป.ศธ., snapshot รายปี) bind-mount `:ro` เข้า backend (docker-compose.yml, เหมือน `obec_curriculum.db`) → `plugins/kru/school_directory.py` + `GET /admin/school-directory/*` (admin only) → `MinistryDirectoryPanel` autofill ฟอร์มเพิ่มโรงเรียน; Postgres `schools` ยังเป็น source of truth ของ operation — ไม่ import catalog เข้า main DB; refresh รายปี = swap ไฟล์ + restart (pipeline ใน `powerbi/README.md` / `sro_powerbi_kit`)

**Deep-link ทะเบียนบุคลากร:** header มีปุ่ม "ทะเบียนบุคลากร & ภาระงาน" → `/plugins/kru/staff` (ทั้ง admin + school_admin) — การกำหนดห้องประจำชั้น/ภาระงานสอนจัดการที่ทะเบียนบุคลากรเป็นแหล่งเดียว (ADR-0020: `teacher_homeroom_assignments` + `teacher_subject_assignments` + `term_snapshots` มีประวัติรายเทอม + audit)

**ตาราง `teacher_classroom_assignments` เป็นกลไกภายในเท่านั้น:** solver ตารางสอน (`auto_assign.py`) เขียน output + RBAC classroom scope (`app/api/dependencies/rbac.py` `classroom_checker`) — **ไม่มี UI จัดการโดยตรงแล้ว** (ลบแท็บ Assignments + `AssignmentListPanel.tsx` + `TeacherClassroomAssignmentForm.tsx` ออก — ไม่มีประวัติ โดน solver เขียนทับ ซ้ำกับทะเบียนบุคลากร); endpoints `GET/POST/DELETE /admin/teacher-classroom-assignments` ยังอยู่เพื่อ compat + tests

### Layout polish (RBAC UI)
- Page container: `w-full px-6 py-6 space-y-4` — เต็มความกว้างเท่า `/admin/users` (ไม่มี breadcrumb/description ซ้ำในหน้า — top nav มีอยู่แล้ว)
- Header compact: icon tile + h1 "โครงสร้างและสิทธิ์ (Structure & Access)" (ซ้าย) · stat chips slate/amber (โรงเรียน/ครูทั้งหมด/ยังไม่ผูก user — admin; sky chip "เฉพาะโรงเรียนของคุณ" — school_admin) (ขวา)
- Page เป็นเจ้าของ `schools` state (`GET /admin/schools`) และส่ง props `schools`/`schoolsLoading`/`refreshSchools` ลง `SchoolHierarchyPanel` (single fetch, sync หลังย้ายครู)
- Tab 1: title "ภาพรวมโรงเรียน (N)" + search "ค้นหาโรงเรียน..." (w-72) อยู่บรรทัดเดียวกัน (`justify-between`); `SchoolOverviewTable` เป็น table card ล้วน (ไม่มี header card ซ้อน)
- KPI cards (`SchoolKpiCards.tsx`) ลบแล้ว — header chips แทน; UNASSIGNED drill-down ยังใช้ได้ผ่านแถวตาราง (amber row, clickable)
- แถว overview: `hover:bg-slate-50/80 dark:hover:bg-slate-800/50 cursor-pointer transition-colors` — คลิกทั้งแถว drill-down ได้
- ปุ่ม action ตารางครู: 1 บรรทัด compact (`gap-1.5`, `px-2.5 py-1`) ไม่ wrap

### Backend endpoints ใหม่ (RBAC Redesign)
- `GET /admin/schools` — เพิ่ม `teacher_count`, `linked_user_count`, `admin_count` (ใน `hierarchy.py`)
- `POST /admin/schools` — รับ field ครบ: name/code/address/district/province/school_type(สังกัด)/contact_*/website/mode
- `GET /admin/schools/{id}` — full detail สำหรับ prefill ฟอร์มแก้ไข · `PUT /admin/schools/{id}` — แก้ไขรายละเอียดโรงเรียน (admin only)
- `GET /admin/schools/{id}/admins` — list school_admin ของโรงเรียน (admin only)
- `DELETE /admin/school-admins/{user_id}` — **ลบ admin = ลดบทบาทเป็น viewer** (ไม่ลบ user, Teacher binding คงอยู่ — กัน own-role และ super-admin)
- `POST /admin/school-admins/{user_id}/reset-password` — temp password ใหม่ แสดงครั้งเดียว
- `GET /admin/teachers?school_id=X` — เพิ่ม filter + scope school_admin
- `GET/POST/DELETE /admin/teacher-classroom-assignments` — internal-only แล้ว (UI ถูกลบ — solver + RBAC scope ใช้; compat + tests)
- `GET /admin/school-directory/search` — ค้น directory กระทรวง (q=รหัส prefix/ชื่อ contains + filter จังหวัด/อำเภอ/สังกัด, limit ≤100) — admin only; `GET /admin/school-directory/filters?province=` — options จังหวัด 77/สังกัด/อำเภอ; `GET /admin/school-directory/schools/{code}` — exact 10 หลัก; 503 เมื่อ `master_edu.db` ไม่ถูก mount
- `POST /admin/teachers` — ผูก user↔ครู (create or relocate)
- `PUT /admin/teachers/{id}` — เลิกผูก (`user_id: null`) / ย้ายโรงเรียน (`school_id`)
- `GET /admin/users` — เพิ่ม `school_id`, `school_name` (join Teacher→School); **school_admin** เห็นเฉพาะ user ในโรงเรียนตัวเอง (scoped via `_resolve_school_filter`; scope None → คืน `[]` กัน leak); mutations (create/edit/delete/role) ยัง admin-only
- ทุก endpoint ใช้ `_uuid_key()` normalization + `_resolve_school_filter` scope

## กราฟและ Empty State
- ทุก reusable chart (`components/charts/{bar,line,area,pie}-chart.tsx`) มี guard `data.length === 0` → render `EmptyChartPlaceholder` ความสูงคงเดิม (กัน layout shift)
- อย่าส่ง `[]` โดยตรงเข้า Recharts — ใช้ reusable components ที่หุ้ม guard ไว้แล้ว
- `FilterChip` แสดง active drill-down filter เหนือตาราง กด ✕ เพื่อปลด

## Timezone (สำคัญ)
- Backend time-series grouping ใช้ `_local_date_expr(column, db)` ใน `control.py`
  - PostgreSQL: `func.date(func.timezone("Asia/Bangkok", column))`
  - SQLite: `func.date(func.datetime(column, "+7 hours"))`
- ถ้าเพิ่ม endpoint ใหม่ที่ group-by date — ต้องใช้ helper นี้ ห้าม `func.date(column)` ตรงๆ

## Health Sparkline (ข้อจำกัด)
- CPU/RAM/Disk sparkline ใช้ client-side sampling (localStorage ring buffer 60 ตัวอย่าง)
- ไม่ persist ข้ามเครื่อง/ข้าม session — acceptable tradeoff สำหรับ MVP (ไม่เพิ่มตาราง DB)
- ถ้าต้องการ durable history ต้องเพิ่ม backend metrics table ในเวอร์ชันถัดไป
- sparkline แสดงเฉพาะ admin (ซ่อนจาก school_admin ตาม B4)

## สัญญากับโมดูลอื่น
- เรียก `app/api/v1/admin/control.py` + analytics endpoints
- key-management คู่กับ `app/api/v1/encryption/` (ห้ามแสดง key เปล่าใน UI — ดู ADR-0003)
- ทุกหน้า check role admin/school_admin (redirect ถ้าไม่มีสิทธิ์)
- sidebar render admin nav จาก `ADMIN_NAV_GROUPS` + `visibleAdminGroups(role)` **เฉพาะ home workspace** (`!activePlugin`); ภายใน plugin (KRU/PAPER) ไม่มี 4 กลุ่ม admin — มีแค่ปุ่มลัด "แผงควบคุมระบบ" (Shield icon + badge "Admin") ที่ bottom bar (กดแล้ว `setActivePlugin(null)` + ไป `/admin`)
- **Context-aware reorder**: เมื่ออยู่ใน `/admin/*` (`isInAdminSection = pathname.startsWith("/admin")`) admin 4 กลุ่มขึ้นบนสุดใต้ logo → divider → workspaces ด้านล่าง (header "ไปยังพื้นที่ทำงาน / Switch to Apps"); หน้า home (`/`) เรียงเดิม (Workspaces บน, Admin ล่าง) — กัน admin ต้อง scroll ผ่าน workspace links
- active highlight ใช้ `isNavItemActive(href, pathname)` — root `/admin` ใช้ exact match (`pathname === "/admin"`) เพื่อกันไฮไลต์ติดค้างเมื่ออยู่หน้าย่อย `/admin/users`
- **/admin/users layout + search**: full-width (`max-w-7xl`), 2 แถว: Row1 = title + `UserStatChips` inline + Export/เพิ่มผู้ใช้ (school_admin ซ่อนปุ่มเพิ่ม); Row2 = school filter dropdown (admin) / scoped school badge (school_admin) + debounced search (300ms, fields: full_name/username/email, AND กับ school filter); empty state "ไม่พบผู้ใช้งานที่ตรงกับเงื่อนไขการค้นหา" + ปุ่มล้าง; school_admin: role เป็น text (ไม่มี select), ซ่อน edit/delete, ไม่มีคอลัมน์ "การจัดการ"
- **/admin/users sortable + filterable headers**: คลิกหัวตารางเรียง asc/desc ได้ทุกคอลัมน์ (มีลูกศร ↑/↓ + `aria-sort`); หัวตารางมีแค่ label + sort indicator (ไม่มี dropdown ฝัง); ตัวกรองทั้งหมด (school/role/status + debounced search) อยู่รวมใน toolbar 1 แถวเหนือตาราง + ปุ่ม "ล้างตัวกรอง" เมื่อมี filter active; logic แยกเป็น pure functions ใน `lib/user-table-utils.ts` (`filterUsers` AND, `sortUsers` ใช้ `localeCompare("th")` สำหรับภาษาไทย, `toggleSort`); sort/filter ทำ client-side (ข้อมูลโหลดครบแล้ว — ถ้า user >1000 ควรย้าย server-side)
- **RBAC search (SchoolHierarchyPanel)**: ภาพรวม = search ชื่อ/รหัสโรงเรียน; drill-down = search full_name/username/email ของครู; ทั้งคู่ debounce 300ms + empty state + ปุ่มล้าง

## จุดที่เคยพัง (จำไว้)
- `usage/page.tsx` โหลด 10 ส่วนพร้อมกัน — ถ้าเพิ่ม section ต้องอัปเดต logic นับ rejected ด้วย (ตอนนี้ `results.length` แทนตัวเลขตายตัว)
- per-user usage เคยแสดง 0 เพราะ UUID format (ADR-0004) — ถ้าเห็นตัวเลข 0 ให้เช็ค normalize ก่อน
- timezone group-by: ถ้ากราฟแนวโน้มดูเหมือนข้อมูลปัดไปอีกวัน — เช็คว่าใช้ `_local_date_expr` ไม่ใช่ `func.date` ตรงๆ
- sidebar admin nav เคยเป็น flat 7 รายการ ไม่แยก role — school_admin คลิก users/curriculum-import แล้วเจอ 403; ตอนนี้ใช้ `ADMIN_NAV_GROUPS` + role filter แล้ว
- **UUID cross-dialect (RBAC redesign)**: endpoint ใหม่ใน `hierarchy.py` ทุกตัวใช้ `_uuid_key()` จาก `control.py` — SQLite เก็บ UUID แบบ 32 hex (ไม่มี hyphen) แต่ PostgreSQL เก็บ native UUID (มี hyphen); ถ้าเปรียบเทียบตรงๆ จะ match แค่ dialect เดียว
- **UNASSIGNED school**: KRU plugin auto-create Teacher ภายใต้ school "UNASSIGNED" สำหรับครูที่ยังไม่ระบุโรงเรียน — ต้องแสดงในภาพรวมโรงเรียนเป็นแถวพิเศษ + Warning Badge เพื่อให้ admin เห็นและจัดสังกัดได้
- **Pydantic null vs omitted**: `PUT /admin/teachers/{id}` ใช้ `body.model_fields_set` แยก "field ไม่ส่งมา" (ไม่เปลี่ยน) จาก "ส่ง null มา" (เลิกผูก) — ถ้าใช้ `is not None` อย่างเดียว JSON null จะถูกมองเป็น "ไม่เปลี่ยน" และ unlink จะไม่ทำงาน
