---
agent: devin-local
session: nutritious-saguaro
created: 2026-10-20T19:00:04Z
---
# Reverse-Engineer: หน้า ทะเบียนบุคลากร & บทบาท (Staff Directory)

สรุปโครงสร้างหน้า ทะเบียนบุคลากร & บทบาท ทั้ง Screen States / Actions / Data Fields / ASCII Layout เพื่อใช้ออกแบบ UX-UI flow งานบุคลากร + วิชาเรียน

## 0. ภาพรวมสถาปัตยกรรม

**Route**: `/plugins/kru/staff` → `StaffDirectoryContainer` (tab controller 3 tabs)
**Scope**: `(school_id via AdminSchoolSelector, academic_year, term)` — ทุก query ยิงใหม่เมื่อเปลี่ยน
**RBAC**: feature key `staff-directory` — school_admin / academic_head / admin
**Two-tier**: `TeacherProfileModal` (master profile + ห้องประจำชั้น) → `TeacherAssignmentDrawer` (ภาระงานสอนรายเทอม)
**Files**: `StaffDirectoryContainer.tsx`, `StaffGridPasteView.tsx`, `TeacherProfileModal.tsx`, `TeacherAssignmentDrawer.tsx`, `PastePreviewModal.tsx`, `TermCloneModal.tsx`, `TeacherMergeModal.tsx` (+ `lib/staff-tsv.ts`, `lib/staff-assignments.ts`, `types/staff-assignment.ts`, `kru-api.ts`)

```
Header: [ชื่อหน้า + subtitle]  [AdminSchoolSelector] [ปี select] [เทอม select] [จัดการวิชาเรียน] [โคลนเทอม] [เพิ่มครู]
error banner (ถ้ามี) ────────────
[AdminSchoolGate — super admin ยังไม่เลือกโรงเรียน → ปิด content]
Tabs:  [ทะเบียนครู] [ตารางภาระงาน] [ประวัติเทอม]
```

---

## 1. Screen States (ทุกสถานะที่มีตอนนี้)

### 1.1 Global (ทุก tab)
| State | UI |
|---|---|
| ไม่ได้เลือกโรงเรียน (super admin) | `AdminSchoolGate` กัน content ทั้งหมด |
| Error จาก API | แถบแดง top + ปุ่ม "ลองใหม่" (reset error + refresh ทั้ง 3 query) |
| เปลี่ยน ปี/เทอม | reset `revision` → กลับดูเวอร์ชันล่าสุด |

### 1.2 Tab ทะเบียนครู (roster)
| State | UI |
|---|---|
| Loading | 1 แถวเต็มคอลัมน์ "กำลังโหลด..." (spinner) |
| Empty | "ยังไม่มีครูในทะเบียน — ไปที่ [ตารางภาระงาน] เพื่อวางข้อมูล หรือกด [เพิ่มครู]" |
| มีข้อมูล | table 10 คอลัมน์; badge `{n} คน` ข้าง search |
| Search | debounce 300ms → reload roster (q) |

### 1.3 Tab ตารางภาระงาน (grid) — มี state เยอะสุด
| State | UI |
|---|---|
| Loading | spinner "กำลังโหลดภาระงาน..." |
| Empty | "ยังไม่มีภาระงานสำหรับเทอมนี้ — วางข้อมูลจาก Excel หรือกด [เพิ่มแถว]" |
| Filter แล้วไม่เจอ | "ไม่มีแถวตรงกับตัวกรอง — ล้างตัวกรองเพื่อดูทั้งหมด" |
| notice (ok/err) | แถบเขียว/แดง post-save/load |
| **identifier conflicts (pre-save)** | แถบอำพัน "พบตัวระบุซ้ำกับคนละชื่อ" + รายการ ≤8 จุด |
| **server warnings (post-save)** | แถบอำพัน "{n} คำเตือนจากการบันทึก" + รายการ `แถว N: msg` ≤8 |
| **ดูเวอร์ชันเก่า** (revision) | แถบอำพัน "กำลังดูเวอร์ชัน: {label} — แก้แล้วกดบันทึกจะสร้างเวอร์ชันใหม่" |
| ภาระรวมรายครู | badges `ชื่อ: total/max คาบ` + "⚠ เกิน" + badge นับคนเกิน |
| แถว error (client/server) | bg แดง + ช่องที่ผิด border แดง |

### 1.4 Tab ประวัติเทอม (history)
| State | UI |
|---|---|
| Empty | "ยังไม่มี snapshot — บันทึกภาระงานเทอมแรกก่อน" |
| มีข้อมูล | กลุ่ม (ปี-เทอม) accordion ▼; badge `{n} เวอร์ชัน`; สมาชิก: badge `label (ล่าสุด)` / จำนวนครู / วันเวลา / "โดย {ชื่อ}" / note / ปุ่ม 2 ปุ่ม |

### 1.5 Modal/Drawer states
- **PastePreviewModal**: summary 4 ช่อง (จะเพิ่ม / ข้อมูลไม่ครบ / ซ้ำในตาราง / ตารางปัจจุบัน N แถว), รายการ invalid+dup ≤4, "ไม่มีแถวที่เพิ่มได้" (ถ้า accepted=0), accordion รายครู
- **TeacherProfileModal**: errors รายฟิลด์ (zod), error root แดง, success เขียว "บันทึกข้อมูลครูเรียบร้อย" (ปิดอัตโนมัติ 500ms)
- **TeacherAssignmentDrawer**: error แดง, done เขียว "บันทึก N รายการสอนเรียบร้อย" (ปิด 600ms); badge ภาระ `total/max`
- **TermCloneModal**: error / done เขียว "คัดลอกสำเร็จ…"; preview badge (แดงถ้า same target)
- **TeacherMergeModal**: error / result เขียว "รวมสำเร็จ: ย้าย snapshot N · รวมวิชา N…"

---

## 2. Actions & ปุ่มทั้งหมด

### 2.1 Header
| ปุ่ม | ไปทำอะไร |
|---|---|
| AdminSchoolSelector | เลือกโรงเรียน (super admin) |
| select ปี (2570/2569/2568/2567) | เปลี่ยน scope |
| select เทอม (1/2) | เปลี่ยน scope |
| **จัดการวิชาเรียน** | `Link → /plugins/kru/subjects` |
| **โคลนเทอม** | เปิด `TermCloneModal` |
| **เพิ่มครู** | เปิด `TeacherProfileModal` (mode create, reset ค่า) |

### 2.2 Tab ทะเบียนครู
| ปุ่ม | ไปทำอะไร |
|---|---|
| search box | debounce query `GET staff/teachers?q=` |
| checkbox select-all / per-row | เลือกหลายคน |
| **รวมครูที่ซ้ำ (N)** | เปิด `TeacherMergeModal` — แสดงเมื่อ selected ≥2 |
| **ล้างที่เลือก** | reset selection |
| **ภาระงาน** (per row) | เปิด `TeacherAssignmentDrawer` |
| **แก้ไข** (per row) | เปิด `TeacherProfileModal` (mode edit, prefill) |
| **ปิดใช้งาน** (per row, active เท่านั้น) | 2-step: กดครั้งแรกกลายเป็น "ยืนยันปิด?" (blur reset) → `POST deactivate` |
| **ลบถาวร** (per row) | 2-step: "ยืนยันลบถาวร?" → `DELETE` |

### 2.3 Tab ตารางภาระงาน (toolbar)
| ปุ่ม | ไปทำอะไร |
|---|---|
| **ดาวน์โหลดเทมเพลต Excel** | สร้าง `.xlsx` จาก `staffTemplateAoa()` (11 คอลัมน์) |
| **อัปโหลดไฟล์ Excel** | `.xlsx/.xls/.csv` → SheetJS → `parseSheetAoa` → preview |
| **วางข้อมูลจาก Clipboard** | focus hidden textarea; paste TSV → `parseStaffTsv` → preview |
| **บันทึกทั้งหมด** | validate client → `POST batch-save` (timeout 60s) → errors/warnings map กลับแถว |
| **รีเฟรชจากเซิร์ฟเวอร์** | reload assignments (ไม่ทับแถว error ที่ยังแก้) |
| **เพิ่มแถว** | append empty `StaffGridRow` |
| **แบบตาราง / จัดกลุ่มรายครู** | toggle flat table ↔ grouped accordion |
| per-row **ลบแถว** | remove จาก grid (ยังไม่ save) |
| **datalist ชื่อวิชา** | เลือกจาก catalog → auto-fill `subject_code` เฉพาะชื่อตรง 1 แถว |
| filter bar (5 selects + badge + ล้างตัวกรอง) | กรอง กลุ่มสาระ/ช่วงชั้น(grade band)/ห้อง/ครู/วิชา |

### 2.4 Tab ประวัติเทอม
| ปุ่ม | ไปทำอะไร |
|---|---|
| รีเฟรช | reload terms |
| กลุ่ม accordion | expand/collapse กลุ่ม (ปี-เทอม) |
| **เปิดดูเวอร์ชันนี้** (per snapshot) | set year/term/revision → ไป tab grid (ดูเฉยๆ) |
| **เพิ่ม/ลดครู** (per snapshot) | set year/term, revision=null → ไป tab grid (แก้ → สร้างเวอร์ชันใหม่) |

### 2.5 ภายใน Modal/Drawer
- **ProfileModal**: ยกเลิก / บันทึก (ขั้นตอนที่ 1 เท่านั้น)
- **AssignmentDrawer**: ต่อแถว = [รหัสวิชา][ชื่อวิชา*][คาบ][คัดลอก][ลบ], TagInput ห้อง (หลายห้องได้), [รหัสครูร่วม] + [คาบคู่ checkbox], **เพิ่มวิชาที่สอน** (dashed), ยกเลิก / **บันทึกภาระงาน (N คาบ)**
- **PastePreviewModal**: ยกเลิก / **เพิ่ม N แถว** (disabled ถ้า accepted=0)
- **CloneModal**: select source, target ปี/เทอม, **ยืนยันการโคลน** (disabled ถ้า same target / ไม่มี source)
- **MergeModal**: เลือกเป้าหมาย (radio-list), **ยืนยันการรวม** (destructive, disabled หลังสำเร็จ)

---

## 3. Data Fields (รับ-ส่ง)

### 3.1 Grid row — 11 คอลัมน์ (`STAFF_GRID_HEADERS`)
```
รหัสครู | ชื่อ-นามสกุล | กลุ่มสาระ | แผนการเรียน | ห้องประจำชั้น | รหัสวิชา | ชื่อวิชา | ห้องที่สอน | คาบ/สัปดาห์ | ครูร่วมสอน | อีเมล
```
`StaffGridRow`: `teacher_code?, first_name, last_name, department?, program_type?, homeroom_classroom?, subject_code?, subject_name?, classroom_name?, periods_per_week, is_double_period?, secondary_teacher_code?, email?`

### 3.2 Batch save
- **Req**: `{academic_year, term, rows: StaffGridRow[]}`
- **Res**: `{saved_teachers, saved_assignments, errors:[{row(1-based), message}], warnings:[{row, message}]}`

### 3.3 Roster อ่าน (`TeacherRosterItem`)
`id, teacher_code?, employee_id?, title?, first_name, last_name, full_name, email?, department?, program_type?, academic_rank?, academic_roles[], status?, homeroom_classrooms[], is_active`

### 3.4 ภาระงานอ่าน (`TermAssignment`)
`id, teacher_id, teacher_code?, teacher_name, teacher_email?, department?, program_type?, max_weekly_periods, homeroom_assignments[{id, classroom_id, classroom_name?, is_primary}], subject_assignments[{id, subject_code, subject_name, classroom_id, classroom_name?, periods_per_week, is_double_period, secondary_teacher_id?, secondary_teacher_name?}], total_periods_assigned, workload_status`

### 3.5 Two-tier save
- **Profile**: `{academic_year, term, teacher: {teacher_code?, employee_id?, title?, first_name, last_name, email?, department?, program_type, academic_rank?, status, academic_roles[]}, homeroom_classrooms[]}` → res `{teacher_id, term_assignment_id?, homeroom_saved, revision_no?}`
- **Assignments**: `{academic_year, term, subjects: [{subject_code?, subject_name, classrooms[], periods_per_week, is_double_period?, secondary_teacher_code?}]}` → res `{teacher_id, term_assignment_id, saved_subjects, total_periods, revision_no?}`

### 3.6 Snapshot (`TermSnapshot`)
`academic_year, term, revision_no, label, teacher_count, created_at?, created_by_name?, note?` — กลุ่มด้วย `(year-term)`, เรียง revision desc

### 3.7 Clone / Merge
- Clone req: `{source_year, source_term, target_year, target_term}` res: `{cloned_teachers, cloned_assignments, target_exists, skipped_inactive, skipped_teachers[]}`
- Merge req: `{target_teacher_id, source_teacher_ids[]}` res: `{moved_snapshots, merged_children, skipped_children, moved_classrooms, moved_user, deleted_sources}`

### 3.8 Subject catalog (`SchoolSubject` — ฝั่งวิชาเรียน)
`id, name, subject_code?, subject_area?, grade_levels[], auto_created, is_active, card_count, teachers[{id, teacher_code?, first_name, last_name?}]` — API: `GET/POST /kru/subjects`, `PATCH/DELETE /{id}`

---

## 4. ASCII Layout

### 4.1 Tab ทะเบียนครู
```
ทะเบียนบุคลากร & บทบาท ────────────────────────────────────────────────────
ข้อมูลครูทั้งโรงเรียน · ห้องประจำชั้น/รายวิชา · ประวัติภาระงานรายเทอม
[🏫 เลือกโรงเรียน] [ปี 2569 ▾] [เทอม 1 ▾] [📖 จัดการวิชาเรียน] [⧉ โคลนเทอม] [＋ เพิ่มครู]
┌──────────────────────────────────────────────────────────────────────────┐
│ [🔍 ค้นหา...____________] (N คน)          [⇄ รวมครูที่ซ้ำ (n)] [ล้างที่เลือก] │
├──────────────────────────────────────────────────────────────────────────┤
│ ☐ │ รหัสครู │ ชื่อ-นามสกุล │ กลุ่มสาระ │ ตำแหน่ง │ บทบาทพิเศษ │ ห้องประจำชั้น │ แผนการเรียน │ สถานะ │ จัดการ    │
│ ☑ │ K001    │ นายสมชาย ใจดี│ คณิตศาสตร์│ ครู คศ.1│ หัวหน้ากลุ่ม│ ป.4/1       │ regular    │ ปกติ   │[ภาระงาน][✎][ปิด][🗑]│
│    │        │ teacher@...  │           │         │             │             │            │        │            │
└──────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Tab ตารางภาระงาน (grid)
```
[⬇ เทมเพลต][⬆ อัปโหลด Excel][📋 วาง Clipboard][💾 บันทึกทั้งหมด][⟳ รีเฟรช][＋ เพิ่มแถว]     [▦ แบบตาราง|👥 จัดกลุ่ม]
[notice เขียว/แดง]
[⚠ พบตัวระบุซ้ำกับคนละชื่อ (N จุด) — amber pre-save]   ← identifierConflicts
[⚠ N คำเตือนจากการบันทึก — amber post-save]
[กำลังดูเวอร์ชัน: เทอม 1-2 — amber]                     ← revisionLabel
[ภาระรวมรายครู: สมชาย 15/22 · สมหญิง 24/22 ⚠ ...] [1 คนเกินภาระ]
[กรอง: กลุ่มสาระ▾ ช่วงชั้น▾ ห้อง/ชั้น▾ ครู▾ วิชา▾] [แสดง 3/5 แถว] [ล้างตัวกรอง]
┌──────────────────────────────────────────────────────────────────────────────┐
│ รหัสครู│ ชื่อ-นามสกุล│ กลุ่มสาระ│ แผนการเรียน│ ห้องประจำชั้น│ รหัสวิชา│ ชื่อวิชา▾│ ห้องที่สอน│ คาบ│ ครูร่วม│ อีเมล│   │
│ K001   │ สมชาย ใจดี  │ คณิตศาสตร์│ regular     │ ป.4/1       │ ค21101  │ คณิตศาสตร์│ ม.1/1    │ 3  │       │      │[ป.1][🗑]│
└──────────────────────────────────────────────────────────────────────────────┘
[PastePreviewModal เมื่อวาง/อัปโหลด: 4 summary cards + accordion รายครู → [เพิ่ม N แถว]]
```

### 4.3 Tab ประวัติเทอม
```
ทุกเวอร์ชันของแต่ละเทอม (การแก้ไขแต่ละครั้ง = เวอร์ชันใหม่) พร้อมวันที่และผู้แก้ไข     [⟳ รีเฟรช]
┌────────────────────────────────────────────────────────────────────┐
│ ▾ ปี 2569 · เทอม 1  (2 เวอร์ชัน)                                    │
│   [เทอม 1-2 (ล่าสุด)] 45 คน · 23 ต.ค. 2569 13:48 · โดย ผู้ดูแล   [เปิดดูเวอร์ชันนี้][เพิ่ม/ลดครู]│
│   [เทอม 1-1]         43 คน · 23 ต.ค. 2569 08:07 · โดย ระบบ (นำเข้าเดิม) [เปิดดูเวอร์ชันนี้][เพิ่ม/ลดครู]│
└────────────────────────────────────────────────────────────────────┘
```

### 4.4 TeacherProfileModal (Step 1 — master เท่านั้น)
```
┌ เพิ่มครู (เทอม 1/2569) ──────────────┐
│ ขั้นตอนที่ 1 — ข้อมูลพื้นฐานและห้องประจำชั้น │
│ [รหัสครู    ] [รหัสพนักงาน]           │
│ [คำนำหน้า▾ ] [ชื่อ-นามสกุล *]          │
│ [อีเมล_____________]                 │
│ [กลุ่มสาระ____] [แผนการเรียน regular▾] │
│ [ตำแหน่ง/วิทยฐานะ▾] [สถานะ ปกติ▾]      │
│ [บทบาทพิเศษ: TagInput ＋]             │
│ [ห้องประจำชั้น: TagInput ＋]           │
│ [ยกเลิก] [💾 บันทึก]                  │
└─────────────────────────────────────┘
```

### 4.5 TeacherAssignmentDrawer (Step 2 — ภาระงานรายครู)
```
┌──────────────────────────────────────────────┐
│ สมชาย ใจดี  [K001]      (slide-over ขวา)      │
│ คณิตศาสตร์ • เทอม 1/2569 • ประจำชั้น [ป.4/1]   │
│ [15/22 คาบ/สัปดาห์ — ปกติ]                    │
│ ┌ แถววิชา ──────────────────────────────────┐ │
│ │ [ค21101][คณิตศาสตร์*▾][3คาบ][⧉][🗑]       │ │
│ │ [ห้องเรียน: ป.4/1 ＋] (TagInput หลายห้อง)   │ │
│ │ [รหัสครูร่วม___] ครูผู้สอนร่วม ☐คาบคู่      │ │
│ └──────────────────────────────────────────┘ │
│ [＋ เพิ่มวิชาที่สอน]                            │
│ [ยกเลิก] [💾 บันทึกภาระงาน (15 คาบ)]          │
└──────────────────────────────────────────────┘
```

---

## 5. สังเกตสำหรับออกแบบ UX/UI (ช่องว่างที่เห็น)

1. **2-tier ยังไม่สมบูรณ์ใน flow**: ปุ่ม "เพิ่มครู" เปิดได้แค่ Profile (Step 1) — ต้องบันทึกแล้วค่อยเปิด Drawer (Step 2) ทีละคน; grid paste กับ drawer ไม่ share row-state
2. **วิชาเรียนเป็นหน้าแยก** ที่ยังไม่มี entry ในคลังแอปพลิเคชัน (`APP_CATALOG`) และ sidebar — เข้าผ่านปุ่ม header + URL ตรงเท่านั้น (pending: เพิ่ม APP_CATALOG entry)
3. **confirm แบบ 2-step inline** (ปิดใช้งาน/ลบถาวร) — ไม่มี modal ยืนยัน; การออกแบบใหม่ควรคงความเร็วแต่เพิ่ม safety สำหรับ destructive
4. **Revision awareness**: แก้เวอร์ชันเก่า = สร้างเวอร์ชันใหม่เสมอ (ADR-0020) — แถบ amber เตือนก่อน
5. **Datalist เป็น input เดียว** (เลือกวิชา → autofill code เฉพาะ match เดียว) — ยังไม่มี UI แสดง "ambiguous (หลายชั้น)" ให้เลือกเจาะจงใน grid; subjects page แยกแถวต่อชั้นแล้ว
6. **ไม่มี pagination** ทั้ง roster/grid/subjects — ข้อมูลเยอะจะหนัก (grid min-width 1250px, roster 1100px)
7. **grid save ไม่ reload ทับ** — แถว error ยังอยู่ให้แก้ต่อ; การออกแบบ flow ใหม่ต้องตัดสินใจ UX ของ partial-save นี้
8. **Workload feedback อยู่ 2 จุด** (badges บน grid + drawer badge) — โอกาสรวมเป็น 1 source of truth
