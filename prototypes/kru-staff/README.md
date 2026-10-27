# Kru Studio Prototype — ฐานข้อมูลโรงเรียน & จัดสรรบุคลากร

Prototype แบบ standalone สำหรับทดสอบและปรับ flow UX/UI ก่อนนำกลับไปแก้ระบบหลัก
(Next.js/React + Tailwind) โดย**ไม่ต้องแมปชื่อ field/table ใหม่** — field, API
signature, label และ class คง compatibility กับระบบจริง + contract v2 (ทะเบียนห้อง +
กิจกรรมพิเศษ + คอลัมน์ห้องปฏิบัติการ)

```
kru-staff/
├── index.html      shell — Studio Workspace: top bar + sidebar 2 กลุ่ม + 8 panes
├── styles.css      คลาสเสริมที่แมปกับ components/ui (btn-*, badge-*, notice-*,
│                   overlay-*, nav-item, lens-card, tag-input, grade-chip)
├── mock-data.js    constants + helpers (คัดลอก 1:1 + ใหม่) + seed DB
│                   (rooms 29 / activities 6 / teachers 8 / subjects 8 / terms 8 / duties 6)
├── mock-api.js     window.KruApi — 30 methods (14 เดิม + rooms 5 + activities 4
│                   + subjects bulk 1 + snapshot 1 + createTerm 1 + duties 4)
├── app.js          UI ทั้งหมด — 8 sections + 11 overlays + 4 lens modes
└── README.md       (ไฟล์นี้)
```

## วิธีรัน

เปิด `index.html` ในเบราว์เซอร์ตรง ๆ (double-click / file://) — ใช้ `<script>`
ธรรมดาไม่ใช่ ES modules จึงไม่ต้องมี dev server

- **ต้องมีอินเทอร์เน็ตตอนเปิด** — Tailwind และ SheetJS โหลดจาก CDN (offline จะเห็น
  layout ดิบ และอัปโหลด .xlsx ไม่ได้ แต่ paste TSV/CSV ได้เสมอ)
- คัดลอกทั้งโฟลเดอร์ไปเครื่องอื่นได้เลย — path ทั้งหมดเป็น relative
- ข้อมูลอยู่ใน memory — refresh = กลับสู่ seed (จงใจ: ทดสอบ flow ซ้ำได้ทันที)

Routes: `#/` (home) · `#/rooms` · `#/subjects` · `#/activities` · `#/roster` · `#/grid` · `#/duty` · `#/history`

## Studio Workspace (IA)

- **Top bar**: `[☰]` `[← กลับหน้าหลัก]` + scope `[🏫 โรงเรียน] [ปี▾] [เทอม▾] [＋ เพิ่มเทอม]` + action หลักตาม section
- ปี/เทอม dropdowns สร้างจาก **terms registry** (`DB().terms`) — เพิ่มเทอมใหม่แล้ว dropdown ทุกจุดอัปเดต
- **Sidebar 2 กลุ่ม** (พับเก็บได้):
  - 📂 **ฐานข้อมูลโรงเรียน** (school-wide — ไม่เปลี่ยนตามเทอม): ทะเบียนห้อง · คลังวิชา · กิจกรรมพิเศษ
  - 👥 **จัดสรรบุคลากร & ภาระงาน** (term-scoped): ทะเบียนครู · ตารางภาระงาน · ตารางครูเวร · ประวัติเวอร์ชัน
- ปี/เทอม reload เฉพาะกลุ่ม term-scoped (hint แสดงใน top bar)

## Seed ที่ใช้ทดสอบ

| สถานการณ์ | ข้อมูล seed |
|---|---|
| โรงเรียนมีข้อมูล | `sch-1` — ครู 8 คน, ห้อง 29 ห้อง, วิชา 8 rows, กิจกรรม 6 รายการ |
| โรงเรียนว่าง | `sch-2` — ทุก section = empty state |
| เทอมมีข้อมูล | 2569/1 (6 ครู, K001 สมชาย, OVERLOAD 1 คน) + 2568/1 |
| เทอมว่าง | 2569/2, 2570 |
| Revision | 2569/1 มี rev 1 (2 ครู) + rev 2 (ล่าสุด 6 ครู) |
| ห้อง (rooms) | 29 ห้อง — homeroom ป.1-6, ม.1-3 + lab (คอม/วิทย์/เคมี) + special (ดนตรี/ศิลปะ/โถง) · มี room_code/อาคาร/ชั้น ทุกห้อง + ป.4/2 มี previous_names (demo 🕒) · ม.1/1 tags `[MEP, สองภาษา]` · ม.4/1 tags `[Gifted, วิทย์-คณิต]` |
| เทอม (terms) | 8 records — 2567/1,2 · 2568/1,2 · 2569/1,2 · 2570/1,2 — registry หลักของ dropdown ปี/เทอม (v2.8) |
| กิจกรรม (activities) | 6 รายการ — ลูกเสือ/ชุมนุม/โฮมรูม/บูรณาการ/ศักยภาพ/อาชีพ ตาม `ตัวอย่างคาบพิเศษ.xlsx` |
| เวรครู (duties) | 6 เวร — 2569/1 เท่านั้น: ประตูหน้าโรงเรียน จุด 1/2 · โรงอาหาร · สนามเด็กเล่น · โถงอเนกประสงค์ (เช้า/กลางวัน/เย็น · จันทร์–พฤหัสบดี) |
| จุดเวร (duty_locations) | 4 จุด master (LOC-01..04): ประตูหน้า (จุด 1) เช้า · โรงอาหาร กลางวัน · สนามเด็กเล่น เย็น · โถงอเนกประสงค์ เช้า — ingestion auto-create เมื่อพบชื่อใหม่ |
| วิชา | 8 rows — `คณิตศาสตร์` 3 ชั้น, `SUBJ-001` auto, `สุขศึกษา` ไม่มีรหัส |
| lab ในภาระงาน | วิทยาศาสตร์คาบคู่ → ห้องปฏิบัติการเคมี (ตาม `ตัวอย่างข้อมูลการเรียน.xlsx`) |

## Contract mapping (ไม่ต้องแมปใหม่ตอนนำกลับ)

### mock-api.js ↔ lib/kru-api.ts (เดิม 14 + contract v2 +7)

| Mock method | Request | Response |
|---|---|---|
| `getStaffTeachers({q})` | — | `{ items: TeacherRosterItem[], total }` |
| `getStaffAssignments({academic_year, term, revision_no})` | — | `{ items: TermAssignment[] }` |
| `getStaffTerms()` | — | `{ items: TermSnapshot[] }` |
| `saveStaffBatch(payload)` | `{ academic_year, term, rows: StaffGridRow[] }` | `BatchSaveResponse` |
| `cloneStaffTerm(payload)` | `{ source_year, source_term, target_year, target_term }` | `{ cloned_teachers, cloned_assignments, ... }` |
| **`createTerm(payload)`** *(v2.8 — backend ต้อง implement)* | `{ academic_year, term, strategy, source_year?, source_term?, clone_options? }` | `{ term, created_assignments, cloned_teachers, cloned_activities }` |
| `saveStaffProfile(payload)` | `{ academic_year, term, teacher: {...}, homeroom_classrooms[] }` | `{ teacher_id, term_assignment_id, homeroom_saved }` |
| `saveTeacherAssignments(id, payload)` | `{ academic_year, term, subjects: SubjectAssignmentIn[] }` | `{ saved_subjects, total_periods }` |
| `mergeStaffTeachers(payload)` | `{ target_teacher_id, source_teacher_ids[] }` | `{ merged_children, deleted_sources, ... }` |
| `deactivateStaffTeacher(id)` / `deleteStaffTeacher(id)` | — | `{ teacher_id, is_active }` / `{ ok }` |
| `getSubjects({include_inactive})` | — | `{ subjects: SchoolSubject[] }` |
| `createSubject(payload)` / `updateSubject(id, payload)` / `deleteSubject(id)` | `SubjectFormValues` | `{ subject }` / `{ ok }` |
| **`getRooms({q, room_type, include_inactive})`** *(v2)* | — | `{ items: SchoolRoom[], total }` |
| **`createRoom(payload)`** *(v2)* | `{name, room_code?, room_type?, band?, grade_level?, building?, floor?}` | `{ room }` (ชื่อซ้ำ → reject) |
| **`updateRoom(id, payload)`** *(v2)* | partial + `is_active?` + `academic_year?/term?` | `{ room }` (เปลี่ยนชื่อ → push ชื่อเก่าเข้า `previous_names`) |
| **`deleteRoom(id)`** *(v2)* | — | `{ ok, used_count }` (soft-delete) |
| **`bulkCreateRooms(payload)`** *(v2.5 — backend ต้อง implement)* | `{items: RoomFormValues[]}` | `{ created[], skipped[], errors[] }` |
| **`getSpecialActivities({academic_year, term, q, include_inactive})`** *(v2)* | — | `{ items: SpecialActivity[] }` |
| **`saveSpecialActivity(payload)`** *(v2)* | `{id?, name, band?, day, periods[], teacher_ids[], fixed_periods, ...}` | `{ activity }` |
| **`deleteSpecialActivity(id)`** *(v2)* | — | `{ ok }` |
| **`getDuties({academic_year, term, q?})`** *(v6)* | — | `{ items: TeacherDuty[], total }` |
| **`saveDuty(payload)`** *(v6 — backend ต้อง implement)* | `{id?, teacher_code, teacher_name, location, time_slot, duty_date, day?, notes}` | `{ duty }` |
| **`bulkCreateDuties(payload)`** *(v6 — backend ต้อง implement)* | `{academic_year, term, items[]}` | `{ created[], skipped[], errors[], warnings[] }` — สถานที่ใหม่ auto-create เข้า `duty_locations` |
| **`deleteDuty(id)`** *(v6)* | — | `{ ok }` (soft-delete) |

Error format เหมือน axios: `throw { response: { data: { detail: "..." } } }`

### Room resolution (contract v2 — server behavior ที่ mock จำลอง)

ทุก save path แปลง **ชื่อห้อง → `room_id`** ผ่าน `resolveRoomOrCreate(name)`:
- เจอในทะเบียน → ใช้ `room_id` เดิม · ไม่เจอ → auto-create (`auto_created: true`) + `warnings[{row, message}]`
- `lab_classroom_name` → auto-create เป็น `room_type: lab`
- ใช้ใน `saveStaffBatch` (homeroom/classroom/lab), `saveStaffProfile` (homeroom), `saveTeacherAssignments` (classrooms/lab)

### mock-data.js ↔ types/helpers จริง

| mock-data.js export | ที่มาจริง | หมายเหตุ |
|---|---|---|
| `STAFF_GRID_HEADERS` (**12 cols**) | `types/staff-assignment.ts` + contract v2 | เพิ่ม `ห้องปฏิบัติการ` ท้าย |
| `STAFF_GRID_HEADERS_COMPACT` (**7 cols**) | v5 SaaS grid — **UI-only** | หัวตาราง edit ใหม่ (ครู/วิชา/ห้อง/แผน/คาบ/ครูร่วม/จัดการ) — export ยัง 12 cols |
| `ROOM_TYPES`, `ROOM_TYPE_LABELS`, `DAY_LABELS`, `DAY_OPTIONS`, `BAND_ORDER` | contract v2 (ใหม่) | homeroom/lab/special · day 1-7 · BAND_ORDER มี `early_childhood` หน้าสุด |
| `GRADE_BAND_LABELS` (+`early_childhood`), `GRADE_BAND_FULL_LABELS` | v2.5 | ชื่อย่อ/ชื่อเต็มช่วงชั้น (หัวข้อ section หน้าห้อง) |
| `buildRoomFromName`, `roomByName`, `roomTypeFromName`, `bandOfRoom`, `roomSuggestions(type)`, `gradeLevelFromRoomName`, `activityLabel`, `dayLabel` | contract v2 helpers | ใช้ร่วมทุกจุดที่แปลงชื่อห้อง |
| `roomTypeFromLabel`, `roomFromRow`, `parseRoomCsv`, `parseRoomAoa`, `roomTemplateAoa` | v2.5 (planned lib/rooms-import.ts) | bulk import ห้อง — header-aware + positional |
| `PROGRAM_TYPES`, `WORKLOAD_LABELS`, `DEFAULT_MAX_WEEKLY_PERIODS=20` | `types/staff-assignment.ts`, `lib/staff-assignments.ts` | — |
| `STATUS_OPTIONS`, `TEACHER_STATUS_LABELS`, `TITLE_OPTIONS`, `ROLE_SUGGESTIONS`, `RANK_SUGGESTIONS` | `TeacherProfileModal.tsx` | — |
| `SUBJECT_AREAS_TH`, `GRADE_LEVEL_OPTIONS`, `gradeLevelLabel` | `types/subject.ts` | อ.1-3 = 13-15 |
| `splitThaiFullName`, `isHeaderRow`, `mapHeaderIndexes`, `rowsFromMappedCells`, `parseStaffTsv`, `parseSheetAoa`, `mapSubjectToDepartment`, `validateStaffRow`, `computeWorkloadTotals`, `staffTemplateAoa` | `lib/staff-tsv.ts` | parser รองรับ 12-13 cols (คาบคู่ positional) + `secondary_teacher_codes[]` |
| `enrichRowsFromMaster`, `splitCodeList` | v5 SaaS grid (ใหม่) | ingest-time normalization: map paste rows → roster teacher / subject catalog / co-teacher list |
| `gradeBandFromClassroom`, `GRADE_BAND_LABELS` | `lib/staff-tsv.ts` | — |
| `workloadStatusFor`, `teacherGroupKey`, `groupRowsByTeacher`, `computeDraftTotal`, `draftRowIsComplete`, `draftRowIsEmpty` | `lib/staff-assignments.ts` | — |
| `namesAgree`, `stripNameTitle` | `backend/plugins/kru/teacher_codes.py` | Thai-title-aware guard |
| `DUTY_GRID_HEADERS` (5 cols), `DUTY_HEADER_ALIASES`, `parseDutyCsv`, `parseDutyAoa`, `dutyTemplateAoa`, `enrichDutyRowsFromMaster`, `dutyDayFromText` | v6 duty roster (ใหม่ — planned lib/duty-tsv.ts) | รหัสครู/ชื่อครู · สถานที่ · ช่วงเวลา · วัน/วันที่ · หมายเหตุ — แมปครูเข้าทะเบียน ตรวจก่อน save |

### StaffGridRow fields (grid 12 cols + flag)
`teacher_code, first_name, last_name, department, program_type,
homeroom_classroom, subject_code, subject_name, classroom_name,
periods_per_week, is_double_period, secondary_teacher_code, email,
lab_classroom_name` ← v2
**+ `secondary_teacher_codes: string[]` ← v5 (contract change — backend ต้อง
implement; `secondary_teacher_code` เดิม = element แรกเสมอ)**

### SchoolRoom fields (contract v2.5 + v2.8 tags)
`id, name, room_code, room_type (homeroom|lab|special), band (early_childhood|
primary_low|primary_high|lower_secondary|upper_secondary), grade_level,
building, floor, previous_names[{name, changed_at, academic_year, term}],
auto_created, is_active, tags[string] (v2.8 — โครงการพิเศษ เช่น MEP/EP/Gifted), extra{}`

### SpecialActivity fields (contract v2)
`id, name, band, day (1-7), periods[], periods_count, teacher_ids[],
fixed_periods, academic_year, term, is_active`

### TeacherDuty fields (contract v6 — ตารางครูเวร)
`id (DUTY-###), term_id ("ปี/เทอม"), teacher_code, teacher_name, location,
time_slot, duty_date (raw text — ชื่อวันหรือ YYYY-MM-DD), day (1-7 derived),
notes, is_active`

### TermAssignment fields (nested — เพิ่ม lab)
`..., subject_assignments[{..., classroom_id, classroom_name,
lab_classroom_id, lab_classroom_name, periods_per_week, ...}], ...`
**+ `subject_assignments[].secondary_teacher_names: string[]` ← v5 (contract
change — ครูร่วมสอนหลายคน; `secondary_teacher_name` เดิม = คนแรกเสมอ)**

## สิ่งที่ mock จำลองครบ/ไม่ครบ

**ครบ (1:1 + v2 + v2.5)** — loading/empty/error/filtered-empty ทุกจุด; banner stack
(notice → pre-save conflicts → pre-save unknown-rooms → post-save warnings →
revision); workload badges + filter band จาก room registry; 2-step inline
confirm (ครู + ห้อง); merge; clone; paste preview (แสดง lab); **4 view modes
(table/teacher/department/band lens)**; drawer rows + lab field + room chips
กรองตามชั้นวิชา; **chained "บันทึก & จัดภาระงานสอนต่อ ➔"** → auto-open drawer;
rooms CRUD + auto-create ✨ + **term-scoped usage** + **compact rows +
filter pills** + **bulk import (Excel/paste + preview)** +
**rename tracking (`previous_names`)** + **delete guard ตามเทอม**;
activities CRUD + multi-teacher + fixed_periods + band grouping;
duty roster: Excel/TSV import 5 cols + teacher-matching preview + weekly board + per-teacher widget;
T###/SUBJ-###/r-###/sp-# generation; snapshot revision ใหม่ทุก save;
header-aware parse 12 cols; catalog autofill เฉพาะ match เดียว

**ไม่ครบ (จงใจ)** — auth/RBAC; pagination; `revision_no` ใน save response;
`card_count` seed; room `extra{}` ยังไม่มี UI (schema พร้อม);
กิจกรรมยังไม่ visual เป็นตารางคาบ (เป็น list); Drawer ยังใช้ datalist + ครูร่วมคนเดียว
(grid ใช้ combobox + multi แล้ว — Drawer เป็น advanced path รอ align)

## นโยบายจัดการปัญหาที่พบระหว่างทดสอบ (triage)

| ประเภทปัญหา | ที่แก้ | ตัวอย่าง |
|---|---|---|
| **UI/UX ล้วน** | **แก้ใน mock ทันที** | ปุ่ม save อยู่ห่างมือ → ย้าย sticky ล่าง |
| **แตะ API contract / backend** | **ห้ามเปลี่ยน mock ให้หลุด contract** — จด backlog แล้วแก้ทั้ง 2 ฝั่งตอน integrate | field ใหม่ใน `BatchSaveResponse` |
| **Product/policy** | **ค้างใน backlog** | "เทอมปิดแล้วห้ามแก้ไขหรือไม่" |

> กฎเหล็ก: ถ้าปัญหาเกิดจาก **shape ของข้อมูล** → ห้ามแก้ฝั่งเดียว
> เพราะทำให้ mock กลายเป็นระบบอื่น และ re-integration จะพังทันที

## Issues backlog (บันทึกที่นี่ — ต้องไม่สูญหาย)

- [ ] **วิชาเรียน/Studio ยังไม่มี entry ในคลังแอปพลิเคชัน + sidebar ของจริง** — เพิ่ม `APP_CATALOG` + `nav-model.ts` ตอน integrate
- [x] ~~**ครูร่วมสอนใน grid** แสดงรหัสไม่ใช่ชื่อ~~ — v5: multi-select chips แสดงชื่อ (`secondary_teacher_codes[]` + `secondary_teacher_names[]` — **contract change ที่ backend ต้อง implement ตอน integrate**)
- [ ] **`card_count` ไม่ clickable** — subjects ไม่มี breadcrumb กลับคอร์ส
- [ ] **room `extra{}`** — schema พร้อมแต่ยังไม่มี UI สำหรับสิ่งอำนวยการ (projector/แอร์/ความจุ)
- [ ] **`bulkCreateRooms` + rename payload (`academic_year`/`term`)** — contract v2.5 additions; backend ต้อง implement ตอน integrate
- [ ] **room usage popover** — prototype-level (absolute div); ของจริงควรใช้ Popover component + focus trap/ARIA
- [ ] **activities ยังไม่ visual เป็นตารางคาบ** — ตอนนี้ list; timetable จะใช้ `day × periods` ล็อก
- [ ] **grid default viewMode = "teacher"** (ซ่อนตารางที่แก้ไขได้) — v4 review เสนอให้ default "table" เมื่อมี rows; รอ product sign-off
- [ ] **subjects/activities ยังใช้ native `confirm()`/`alert()`** ตอนลบ — ควรเปลี่ยนเป็น 2-step inline confirm (pattern เดียวกับ roster/rooms/grid) เพื่อ consistency
- [ ] **pasteClipboard fallback ใช้ `prompt()`** — ควรเป็น modal ในแอป (textarea + live preview) แทน
- [x] ~~**grid 13 คอลัมน์ min-width 1380px**~~ — v5: compact 7 คอลัมน์ (`STAFF_GRID_HEADERS_COMPACT`) + combobox pickers; export ยัง 12 cols
- [ ] **combobox component (v5)** — vanilla searchable select ใน grid (teacher/subject/room/co-teacher) — integrate ควรใช้ Combobox component ของระบบจริง (shadcn/Radix) พร้อม focus trap/ARIA แทน implementation นี้
- [ ] **🕒/✨/error-per-row อยู่ใน `title` tooltip เท่านั้น** — ต้องมี `aria-describedby` หรือข้อความที่มองเห็นได้
- [ ] **(v4 a11y) popover ทั้ง 3 จุด** (room usage / workload / tag dd) ยังเป็น absolute div — integrate ใช้ Popover component + focus trap/ARIA
- [ ] **(v4 a11y) หมายเหตุ**: aria/label/focus trap/contrast ที่แก้ใน mock แล้ว ต้อง carry ไป components จริงตอน integrate (ดู comment `v4 a11y` ใน app.js/styles.css)
- [ ] (เพิ่มที่นี่เมื่อพบ)

## การนำกลับไประบบหลัก (3 เฟส)

**Phase 1 — copy โครง (เชิงกล):**
- HTML blocks → JSX (`key` + `onclick`→`onClick`) — โครง DOM เดียวกัน
- คลาส Tailwind + `btn-*`/`badge-*`/`notice-*`/`overlay-*`/`lens-*`/`nav-*` แมปกับ `components/ui` variants
- `window.KruApi` → `kruApi` — signature ตรงกันทุกตัว (รวม v2 methods ที่ backend ต้อง implement)

**Phase 2 — แยก component ตามของจริง:**
- `renderRoster`/`renderGrid`/`renderHistory` → `StaffDirectoryContainer` tabs (grid มี lens modes เพิ่ม)
- `renderProfileModal`/`renderDrawer` → `TeacherProfileModal`/`TeacherAssignmentDrawer` (+ chained action)
- `renderRooms`/`renderRoomModal` → หน้าทะเบียนห้องใหม่
- `renderActivities`/`renderActivityModal` → หน้ากิจกรรมพิเศษใหม่
- `renderSubjects`/`renderSubjectModal` → `subjects/page.tsx` + `SubjectModal`
- Studio shell → layout เดียวกับหน้าจัดตารางสอน (top bar + local nav)

**Phase 3 — เปลี่ยนเฉพาะที่ตกลงว่า redesign:**
- state ใน mock = plain object; ของจริง = useState/useReducer — แมป 1:1

## Checklist ทดสอบแบบ manual (ครบทุก state/action)

### Shell / navigation
- [ ] sidebar 7 items active ตาม route · พับ/ขยายด้วย ☰ · home cards นำทาง
- [ ] เปลี่ยน ปี/เทอม → reload เฉพาะ roster/grid/history/activities (rooms/subjects คงเดิม)
- [ ] เปลี่ยน school → ข้อมูลเปลี่ยนทุก section · sch-2 = empty ทุกจุด
- [ ] reload เก็บ hash เดิม
- [ ] home มี **การ์ด "สร้างภาคเรียนใหม่ / โคลนเทอมเดิม"** เหนือ panel นำเข้า — badge เทอมปัจจุบัน + badge-amber "ยังไม่มีข้อมูลในเทอมนี้" + CTA ม่วงใหญ่ → เปิด wizard เดียวกับ ＋ เพิ่มเทอม
- [ ] **＋ เพิ่มเทอม** (top bar / การ์ด home): modal "สร้างภาคเรียนใหม่ / โคลนเทอมเดิม" เลือก ปี+ภาคเรียน (1/2/ฤดูร้อน) + กลยุทธ์ — clone (default): เลือกต้นทาง + checkbox 4 ตัว (ครูและบทบาท · ห้องเรียนและครูประจำชั้น · โครงสร้างภาระงานสอน · กิจกรรมพิเศษ) → `[⧉ ยืนยันและโคลนข้อมูลเข้าเทอมใหม่]` · เทอมเปล่า → `[＋ สร้างเทอมเปล่าและไปที่การนำเข้าไฟล์]` · สร้างแล้ว scope สลับไปเทอมใหม่ทันที + dropdown ทุกจุดอัปเดต · **เทอมเปล่า → auto-scroll + flash ที่ panel นำเข้าไฟล์** · ซ้ำ reject · ปีผิดรูป reject

### ทะเบียนห้อง (`#/rooms`) — v2.6 compact rows + filter pills
- [ ] loading → filter pills (ทั้งหมด/ปฐมวัย/ประถมต้น/ประถมปลาย/มัธยมต้น/มัธยมปลาย/ห้องแล็บ&พิเศษ + counts) + พับ/กางทั้งหมด → 2 sections: 🏫 homeroom จัดกลุ่มตามช่วงชั้น + 🧪 lab(น้ำเงิน)/special(เทาอ่อน) — accordion พับ/กางได้ `(n ห้อง)`
- [ ] compact row (~40px, 7 cols): รหัส (code chip) · ชื่อ + 🕒(previous_names) + ✨(auto_created) · badge ประเภท · `ป.1 (ป.ต้น)` · 🏢 อาคาร·ชั้น (หรือ `-`) · 🔗 usage chip · ✎/🗑
- [ ] 🔗 "n รายการ" chip (เฉพาะเทอมปัจจุบัน) → popover รายวิชา/ครูประจำชั้น · 0 → "ยังไม่มีการใช้งาน" · เปลี่ยนเทอมแล้วตัวเลขเปลี่ยน
- [ ] 🗑 delete guard: มีภาระงานเทอมนี้ → disabled + tooltip "ไม่สามารถลบได้…" · 0 รายการ → 2-step → soft-delete (opacity-60)
- [ ] ＋ เพิ่มห้อง ▾ (title row, 6-item menu): ＋ เพิ่มห้องใหม่ · 📋 วางข้อมูลจาก Clipboard (live parse `ป.1/1, อาคาร 1, ชั้น 1`) · 📤 อัปโหลดไฟล์ Excel (เทมเพลต 5 cols + preview) ─ 📥 ดาวน์โหลดเทมเพลต · 💾 ส่งออก Excel ▸ (ทั้งหมด / เฉพาะที่แสดง)
- [ ] แก้ไขชื่อ → `previous_names` เก็บชื่อเดิม + ปี/เทอม + 🕒 โผล่บน row · ชื่อซ้ำ reject · pills/search/type-filter ใช้ร่วมกันได้
- [ ] **tags (v2.8)**: ม.1/1 โชว์ `🏷️ MEP` `🏷️ สองภาษา` · ม.4/1 โชว์ `🏷️ Gifted` `🏷️ วิทย์-คณิต` · pill row `🏷️ โครงการ:` กรองตาม tag ได้ · RoomModal TagInput (Enter เพิ่ม/× ลบ/suggestions จาก tags เดิม) · ค้นหา "MEP" ใน search box ก็เจอ

### กิจกรรมพิเศษ (`#/activities`) — v2.6 dual-ingestion
- [ ] loading → compact table กลุ่มตามช่วงชั้น (พับ/กางได้ + พับทั้งหมด) · cols: ชื่อ+✨(auto_created)+📌 ตรึงคาบ | `พุธ คาบ 6` | จำนวนคาบ | ครู chips | ✎�
- [ ] **dual-ingestion dropdown** `＋ เพิ่มกิจกรรมพิเศษ ▾` (title row): ＋ เพิ่มกิจกรรมใหม่ (คาบเริ่ม/สิ้น clamp + teacher TagInput หลายคน) · 📋 วางจาก Clipboard (live parse) · 📤 อัปโหลด Excel (7 col `ชื่อกิจกรรม|ช่วงชั้น|วัน|คาบ|จำนวนคาบ|ครู|ตรึงคาบ` → `bulkCreateActivities` auto_created ✨) ─ 📥 เทมเพลต · 💾 ส่งออก Excel ▸ (ทั้งหมด / เฉพาะที่แสดง)
- [ ] ✎ prefill · 🗑 confirm → soft-delete · เปลี่ยนเทอม → list เปลี่ยน (term-scoped)
- [ ] sch-2 = empty state + CTA

### คลังวิชา (`#/subjects`) — v2.7 pills + accordion + compact rows + add-menu
- [ ] dropdown `＋ เพิ่มวิชา ▾` (title row): ＋ เพิ่มวิชาใหม่ · 📋 วางจาก Clipboard · 📤 อัปโหลด Excel (5 col `ชื่อวิชา|รหัสวิชา|กลุ่มสาระ|ระดับชั้น|ครูผู้สอน` → `bulkCreateSubjects` auto_created ✨) ─ 📥 เทมเพลต · 💾 ส่งออก Excel ▸ (ทั้งหมด / เฉพาะที่แสดง)
- [ ] loading → filter pills (ทั้งหมด + 8 สาระ สพฐ. + กิจกรรมพัฒนาผู้เรียน + counts) → accordion ตาม subject_area (พับ/กางได้ + พับทั้งหมด)
- [ ] compact row: รหัสวิชา (code chip) | ชื่อ+✨นำเข้า+หลายชั้น | `ป.1, ป.2 (ป.ต้น)` | ครู chips | `ใช้ใน n การ์ด` | ✎🗑
- [ ] ✎ modal prefill · 🗑 soft-delete · เพิ่มวิชา grade chips + teacher TagInput

### ตารางครูเวร (`#/duty`) — v6 Excel/TSV ingestion + v6.1 matrix/teacher-lens
- [ ] **3 view modes** (default = matrix): `[🗓️ เมทริกซ์สัปดาห์ | 👤 สรุปรายครู | ▦ รายการทั้งหมด]`
- [ ] **🗓️ เมทริกซ์สัปดาห์**: แถว = จันทร์–ศุกร์ (+อื่นๆ), คอลัมน์ = `duty_locations` (order + sub-header default_time_slot; เวรที่สถานที่ไม่อยู่ master โผล่เป็นคอลัมน์ต่อท้าย) · cell = ชิปครูหลายคน (`✕` ปลดเวร 2-step) + `＋` เพิ่มครูต่อช่อง (picker ไม่รวมครูที่มีเวรแล้ว · slot จาก default_time_slot)
- [ ] **� สรุปรายครู**: ครูทั้งโรงเรียน × รหัสครู | ชื่อครู | กลุ่มสาระ | เวรที่ได้รับมอบหมาย | จำนวนครั้ง/สัปดาห์ — exception pills `[ทั้งหมด] [⚠️ ยังไม่มีเวร (N)] [มีเวร > 1 วัน (N)]` · คลิกแถวดูรายละเอียด + ✎/🗑
- [ ] **▦ รายการทั้งหมด**: compact table 6 คอลัมน์เดิม (✎ modal · 🗑 2-step) + filters วัน/สถานที่/search — badge `แสดง n/m`
- [ ] `[📋 วางข้อมูล TSV / นำเข้า Excel ▾]`: paste live-parse · อัปโหลด .xlsx/.csv (5 col `รหัสครู/ชื่อครู|สถานที่|ช่วงเวลา|วัน/วันที่|หมายเหตุ`) → `enrichDutyRowsFromMaster` แมปครูเข้าทะเบียน → preview `นำเข้าได้ n · ซ้ำ · ผิดพลาด` (ครูไม่พบในระบบ = แถวแดง) → `bulkCreateDuties` (สถานที่ใหม่ auto-create เข้า `duty_locations`) · `[📥 เทมเพลต]` ดาวน์โหลด xlsx/tsv · **นำเข้าแล้วสลับเมทริกซ์อัตโนมัติ**
- [ ] **widget สะท้อนที่ครู**: roster row (📌 เวร: …) + drawer (card เวรของคุณสัปดาห์นี้) — เทอมปัจจุบันเท่านั้น
- [ ] 2569/2, 2570 = empty state · sch-2 = empty

### ทะเบียนครู (`#/roster`)
- [ ] ทุกอย่างเดิม — search/select/merge/2-step/status badges
- [ ] ภาระงาน → Drawer · ✎ → ProfileModal
- [ ] **เพิ่มครู → ปุ่ม 2 แบบ**: "บันทึกข้อมูล" ปิดเฉย · **"บันทึก & จัดภาระงานสอนต่อ ➔" เปิด drawer ครูใหม่ทันที** ← chained

### ตารางภาระงาน (`#/grid`) — v5 compact grid (7 cols + smart pickers)
- [ ] 2569/1 แถวเต็ม · 2569/2 empty · **default view = 👤 รายครู**
- [ ] **ตาราง compact 7 คอลัมน์** (`STAFF_GRID_HEADERS_COMPACT`): ครูผู้สอน · วิชาที่สอน · ห้องเรียน/สถานที่ · แผนการเรียน · คาบ/สัปดาห์ · ครูร่วมสอน · จัดการ — **ไม่มี min-w-[1380px]** แล้ว (จบในจอปกติ)
- [ ] **ครูผู้สอน combobox**: พิมพ์รหัส/ชื่อ → auto-fill กลุ่มสาระ · ห้องประจำชั้น · อีเมล (แสดงเป็น meta text ใต้ input) · free-text = ครูใหม่ (save auto-create)
- [ ] **วิชาที่สอน combobox**: ช่องเดียวค้นทั้งรหัส (`ค11101`) และชื่อ (`คณิตศาสตร์`) → ผูก code+name พร้อมกัน
- [ ] **ห้อง picker**: combobox เดียว grouped `[ห้องเรียนทั่วไป] / [ห้องปฏิบัติการ/แล็บ] / [ห้องพิเศษ]` + sub รหัสห้อง·อาคาร·ชั้น · ห้องไม่มีในทะเบียน → amber + banner "จะสร้างอัตโนมัติ" · แถวที่มี lab โชว์ meta "แล็บ: X" (แก้ lab ได้ใน Drawer)
- [ ] **ครูร่วมสอน multi-select chips** (`secondary_teacher_codes[]` — contract v5) → save ได้หลายคน → `secondary_teacher_names[]` ใน assignment
- [ ] **workload chips exception-first**: `ภาระรวมรายครู:` + `[⚠️ เกินภาระ N คน▾]` / `[ℹ️ คาบยังไม่ครบ N คน▾]` (popover รายชื่อ → คลิกชื่อ **ข้ามไปแก้ไข** = filter + scroll ไปแถวครูนั้น) + `[✓ ปกติ N คน]`
- [ ] **view mode 4 ปุ่ม**: ตาราง / รายครู (accordion+homeroom+ภาระ · sub-table ห้อง+แล็บรวม · ครูร่วมแสดงชื่อ) / กลุ่มสาระ / ช่วงชั้น (lens เดิม)
- [ ] บันทึก → warnings แจ้ง "สร้างห้อง X อัตโนมัติ" + "สร้างวิชา X อัตโนมัติ" (คลังวิชา ✨) + ห้องโผล่ใน #/rooms
- [ ] **error banner**: `ข้ามไปยังแถวที่มีข้อผิดพลาด (k/N)` — scroll+focus วงกลม · แถว error เก็บไว้แก้ต่อ
- [ ] **revision view = read-only**: combobox/input/select disabled ทั้งหมด · แถบส้มชี้ไป [เพิ่ม/ลดครู]
- [ ] **action dropdown มาตรฐาน (v2.9)**: `＋ จัดการภาระงาน ▾` ใน title row — เพิ่มแถว/วาง Clipboard/อัปโหลด/เทมเพลต/ส่งออก ▸ (ทั้งหมด/เฉพาะที่แสดง) · เทอมว่าง → CTA กลางการ์ด · `⧉ โคลนเทอม` อยู่หน้า ประวัติเวอร์ชัน
- [ ] paste/upload **12-13 cols เดิม** → `enrichRowsFromMaster` map เข้า master data → preview → เพิ่มแถว (export/เทมเพลตคง 12 cols)
- [ ] เดิมครบ: conflicts/warnings/filter/partial-save

### ประวัติ (`#/history`) + Overlays
- [ ] เดิมครบ — accordion/snapshot/open revision (read-only)/edit/clone/merge
- [ ] **＋ สร้าง Snapshot ใหม่**: modal ปี/เทอม + label + note → `createSnapshot` (append-only rev ใหม่ของตารางปัจจุบัน)
- [ ] import เริ่มต้น (home panel 2 ไฟล์) → snapshot label "เทอม X-1 (เริ่มต้น)" + note
- [ ] Drawer: room chips แคบตามชั้นวิชา · lab field · badge ภาระสด

### หน้าแรก (`#/`) — v2.7 bootstrap
- [ ] panel "🚀 นำเข้าข้อมูลเริ่มต้น (จาก 2 ไฟล์)": เลือกไฟล์ภาระงาน + ไฟล์คาบพิเศษ → `✓ N แถว` → นำเข้าทั้งสองไฟล์ → สรุปผล + ลิงก์ไปทะเบียน

## ไฟล์ระบบจริงที่เกี่ยวข้อง (อ้างอิงตอน integrate)

- `frontend/app/plugins/kru/staff/page.tsx` (shell — เปลี่ยนเป็น Studio layout)
- `frontend/components/staff/StaffGridPasteView.tsx` (grid + lens modes)
- `frontend/components/staff/TeacherProfileModal.tsx` (+ chained action)
- `frontend/components/staff/TeacherAssignmentDrawer.tsx` (+ lab field + room picker)
- `frontend/app/plugins/kru/subjects/page.tsx` + `components/subjects/SubjectModal.tsx`
- ใหม่: `frontend/app/plugins/kru/rooms/page.tsx`, `.../activities/page.tsx` (ต้องสร้าง)
- `frontend/lib/kru-api.ts` (signatures + v2 methods) · `frontend/types/staff-assignment.ts`,
  `frontend/types/subject.ts` (+ `school-room.ts`, `special-activity.ts` ใหม่)
- `frontend/lib/staff-tsv.ts`, `frontend/lib/staff-assignments.ts`
- `backend/plugins/kru/staff/*` + `subjects/*` + `rooms/*` + `activities/*` (ใหม่ — room registry + resolution)
