# Feature: UX/UI v2 — Page Architecture & Flow Spec + Board (Kanban)

> แผนย่อยของ [PLAN.md](../PLAN.md) · **UX Master Spec** — ครอบ v2.0 MVP (Page Architecture + Flow) + v3.0 (Board — Phase G) · ต้นแบบ Board: `frontend-mockup/board_v2.html` (sidebar context + canvas + AI debate cards)
> หลักการ: **"หน้าแยกตามโดเมน แต่ข้อมูลเดียว (shared DB)"** — ทุกหน้าเป็นมุมมองของตารางชุดเดียวกัน ผูกด้วย `academic_context_id` — แก้ที่เดียว เห็นทุกหน้า

---

## 1. วัตถุประสงค์

กำหนด UX/UI ทั้งระบบเป็นแผนพัฒนาจริง: หลักการออกแบบ, หน้าแรกตาม role, รายการหน้าทั้งหมด, ขั้นตอนการใช้งานแต่ละหน้า, การแยกหน้าโดเมน (แผน/ข้อสอบ/ผลสอบ/ผลการเรียนรู้) ที่เชื่อมระดับ DB — รวมถึง Board (Kanban) จาก board_v2.html สำหรับ v3.0

---

## 2. หลักการ UX/UI (6 ข้อ)

| # | หลักการ | รายละเอียด |
|---|---|---|
| 1 | **Role-based** | หน้าแรก + เมนูกรองตาม role (teacher/academic_head/school_admin/director/admin) — มี pattern อยู่แล้วใน `sidebar.tsx` |
| 2 | **Thai-first** | ภาษาไทยหลัก (Prompt/Sarabun) + TH/EN toggle |
| 3 | **Board/Kanban** | ทิศทางจาก board_v2.html — sidebar (context) + canvas การ์ด + drag-drop (Phase G) |
| 4 | **Dual-mode** | Desktop = Full Workspace · Mobile (PWA) = Daily Companion (ตารางวันนี้/แจ้งเตือน/เช็คงาน) — sro 2.01 มิติ 3 |
| 5 | **Preview-ก่อนยืนยัน** | ทุก flow ที่มีผล (คะแนน/เงื่อนไขตาราง/เอกสาร/แม่แบบ) = แสดงการ์ด preview → ตรวจ → ยืนยัน (กันผิด) |
| 6 | **HITL ทุกจุด AI** | AI แค่เสนอ (สกัด/ถอดความ/แนะนำ) — ครู/ฝ่ายวิชาการยืนยันเสมอ (deterministic-first ADR-0002) |

---

## 3. หน้าแรกตาม role (Landing)

```
เข้าสู่ระบบ → ตรวจ role → redirect
  ├─ teacher        → "ภาพรวมวันนี้" (Personal Portal / Teacher Cockpit)
  ├─ academic_head  → "Mission Control วิชาการ" (pacing + ตารางทั้งโรงเรียน)
  ├─ school_admin   → Mission Control วิชาการ + ปุ่มจัดการ
  ├─ director       → "Executive Dashboard" (KPI อ่านอย่างเดียว + อนุมัติ)
  └─ admin          → ภาพรวมระบบ (admin dashboard เดิม)
```

**Wireframe หน้าแรกครู (ภาพรวมวันนี้):**
```
┌──────────────────────────────────────────────────────────┐
│ [ภาพรวมวันนี้]  จันทร์ 13 ต.ค. 2569 · เทอม 1 · ม.2/1 วิทย์ │
│ ┌──────────────┬──────────────┬──────────────┐           │
│ │ 📅 ตารางวันนี้ │ ⚡ งานด่วน     │ 🔁 สอนแทนสะสม  │           │
│ │ ค1 08.30 2/1 │ ส่ง blueprint │ 12 คาบ (ยุติธรรม)│          │
│ │ วิทย์ 09.20..│ ข้อสอบ (18 ต.ค)│ + ภาระเวร 2 ราย │           │
│ └──────────────┴──────────────┴──────────────┘           │
│ [ปฏิทินรายสัปดาห์]  (เหตุการณ์ทับ: กีฬาสี พฤหัส ค1-4 = ยก)  │
└──────────────────────────────────────────────────────────┘
```

---

## 4. Page Inventory (~18 หน้า — v2.0 MVP)

### กลุ่มครู (8 หน้า)

| # | หน้า | Route | สถานะ | ข้อมูลจาก |
|---|---|---|---|---|
| 1 | **ภาพรวมวันนี้ (Personal Portal)** | `/plugins/kru/mission-control` | 🔴 ใหม่ | timetable + substitute_logs + tasks + projects |
| 2 | **Workspace วิชา** (แผน/นักเรียน — แยกโดเมนออกแล้ว) | `/plugins/kru/workspace` | ✅ มี (ลดบทบาท) | academic_contexts, lesson_plans |
| 3 | **ข้อสอบ (Smart Exam)** — สกัด/OCR/tag | `/plugins/kru/exam-analyzer` | ✅ มี (ขยาย OCR) | assessment_items, exam_batches |
| 4 | **คะแนน/เกรด (Gradebook + ปพ.5)** | `/plugins/kru/gradebook` | ✅ มี (เพิ่ม BYOT) | student_performances, score_analysis_reports |
| 5 | **ตารางสอนฉัน** (ดู/ขอสอนแทน) | `/plugins/kru/timetable` | 🔴 ใหม่ | timetable_entries, substitute_logs |
| 6 | **ปฏิทินกิจกรรม/งาน (Mission Control)** | `/plugins/kru/mission-control/calendar` | 🔴 ใหม่ | academic_calendar_events, teacher_action_tasks |
| 7 | **โครงการ/งบ** | `/plugins/kru/projects` | 🔴 ใหม่ | teacher_projects, project_expenses |
| 8 | **เอกสาร GovDoc** (แม่แบบ/ออกเอกสาร) | `/plugins/kru/govdoc` | 🔴 ใหม่ | document_templates, school_documents |

### กลุ่มหัวหน้าวิชาการ/ผู้บริหาร (5 หน้า)

| # | หน้า | Route | สถานะ | ข้อมูลจาก |
|---|---|---|---|---|
| 9 | **Mission Control วิชาการ** (pacing + 80% + make-up) | `/academic/pacing-telemetry` | 🔴 ใหม่ | course_pacing_trackers, lost_teaching_periods |
| 10 | **จัดตารางสอน** (NL เงื่อนไข → การ์ด → รัน → publish) | `/plugins/kru/timetable/admin` | 🔴 ใหม่ | timetable_constraints, draft_runs |
| 11 | **อนุมัติรวม (Pending Approvals Hub)** | `/academic/approvals` | 🔴 ใหม่ | projects, school_documents, reports |
| 12 | **แม่แบบเอกสาร (BYOT lifecycle)** | `/plugins/kru/govdoc/templates` | 🔴 ใหม่ | document_templates |
| 13 | **Executive Dashboard** (ผอ. read-only + KPI) | `/executive` | 🟡 มีบางส่วน | analytics + projects |

### กลุ่มระบบ/ทั่วไป (5 หน้า)

| # | หน้า | สถานะ |
|---|---|---|
| 14 | Login / Register / Onboarding | ✅ มี |
| 15 | Admin (ผู้ใช้/สิทธิ์/Log/กุญแจ/สุขภาพ) | ✅ มี |
| 16 | Analytics / รายงาน (เดิม) | ✅ มี |
| 17 | Documents / Upload (เดิม) | ✅ มี |
| 18 | Settings / Profile | ✅ มี |

---

## 5. Workflows หลัก (ขั้นตอนการใช้งาน)

### A. ออกเอกสาร ปพ.5 / รายงานผู้ปกครอง (BYOT) — หน้า 4
```
1. เลือกประเภทเอกสาร (ปพ.5 / ปพ.6 / รายงานผู้ปกครอง / CAR)
2. เลือก scope: วิชา → ห้อง → เทอม (หรือรายนักเรียน)
3. ระบบสร้าง Report JSON + Preview (ดูตัวเลข/การ์ดก่อน)
4. เลือกแม่แบบ (ระบบ default หรือของโรงเรียน — BYOT)
5. [ดาวน์โหลด .docx] → เปิดตรวจ layout → แก้แม่แบบถ้าจำเป็น
```

### B. นำเข้าข้อสอบ (Smart Exam) — หน้า 3
```
1. เลือกแหล่ง: .docx/.pdf / ถ่ายรูป (OCR) / วางข้อความ / Excel
2. ระบบสกัด + AI Tag (Bloom/ความยาก/สพฐ./เฉลย) → รายการข้อ
3. ตรวจ/แก้ (ข้อที่ AI ไม่ชัวร์ = flag HITL)
4. [บันทึกลงคลังข้อสอบ] หรือ [Bookmarklet ยิงระบบภายนอก]
```

### C. จัดตารางสอน + เงื่อนไขภาษาคน — หน้า 10
```
1. วางข้อความเงื่อนไข (จากไลน์) ลงกล่อง / เลือกการ์ดที่มีอยู่ (toggle)
2. ระบบแปลง → แสดงการ์ดกฎ (เปิด/ปิด/แก้) + validation 3 ชั้น
3. [จัดตาราง ▶] → OPTIMAL / INFEASIBLE (+ Explainer ถ้าตัน)
4. เปรียบเทียบรอบ A/B → [Publish] → auto-assign ครู→ห้อง
```

### D. ปฏิทินกิจกรรม + ปรับตารางรายวัน (Mission Control) — หน้า 6/9
```
1. กิจกรรมเข้ามา (GovDoc/SmartDoc อัตโนมัติ หรือฝ่ายวิชาการลงเอง)
2. ปฏิทิน overlay: คาบที่ถูกยก = สีเทา + badge (กีฬาสี)
3. ระบบสร้างตารางรายวัน (rolling 7–14 วัน) — ครูเห็นล่วงหน้า
4. คาบที่หาย → ledger → [หาเวลาชดเชย 1 คลิก] → ยืนยัน
5. pacing <82% → แจ้งเตือนฝ่ายวิชาการ/โฮมรูมอัตโนมัติ
```

### E. คะแนน → เกรด → รายงาน (Gradebook) — หน้า 4
```
1. อัปโหลดคะแนน (Excel/วาง) → Preview ตาราง → ยืนยัน
2. ตั้งเกณฑ์เกรด (หรือเกณฑ์โรงเรียน) → ตัดเกรดอัตโนมัติ
3. ดู report card (สถิติ/วิเคราะห์ข้อ/AI diagnostic)
4. [ออก ปพ.5] → ผ่าน flow A (BYOT)
```

### F. โครงการ/งบ — หน้า 7
```
1. ครูเสนอโครงการ (ชื่อ/งบ/ระยะเวลา)
2. ส่งอนุมัติ → school_admin เห็นใน Pending Approvals
3. อนุมัติแล้ว → บันทึกค่าใช้จ่าย (ใบเสร็จ) → ดูงบคงเหลือ
```

---

## 6. Domain-Page Separation — "หน้าแยก แต่ DB เดียว"

**หลักการ:** ระบบเดิมอัดทุกโดเมนในหน้า Workspace เดียว (`workspace/page.tsx` — **2,679 บรรทัด**) → **แยกเป็นหน้าตามโดเมน** แต่ข้อมูลยังอยู่ตารางชุดเดียวกัน (single source of truth) — ไม่มี table copy ต่อหน้า

### 6.1 สายสัมพันธ์ DB (ตรวจจาก `plugins/kru/models.py`)
```
AcademicContext (วิชา/ชั้น/ปี/เทอม) ── แกนร่วมของทุกโดเมน
        │
        ├──► LessonPlan ──► LearningObjective (ผลการเรียนรู้/ตัวชี้วัด)
        │                        │ lesson_plan_id (FK)
        │                        ▼
        │                 AssessmentItem (ข้อสอบ) ← document_id / ExamBatch
        │                        │ assessment_item_id (FK)
        │                        ▼
        └──► StudentPerformance (ผลการสอบรายคน) ──► ScoreAnalysisReport
                     │ learning_objective_id / lesson_plan_id (FK)
                     ▼
              Analytics 5 ระดับ + AI diagnostic + ปพ.5 (อ่านตารางเดียวกัน)
```

### 6.2 แผนที่ โดเมน → หน้า → ตาราง

| โดเมน | หน้าแยก | ตารางหลัก | เชื่อมกับ (FK) |
|---|---|---|---|
| **แผน** | หน้าแผน | `lesson_plans` + `learning_objectives` | ข้อสอบ, คะแนน (lesson_plan_id) |
| **ข้อสอบ** | `exam-analyzer` + คลังข้อสอบ | `assessment_items` + `exam_batches` | แผน, ผลการเรียนรู้, คะแนน (assessment_item_id) |
| **ผลการสอบ** | `gradebook` | `student_performances` + `score_analysis_reports` | ข้อสอบ, แผน, นักเรียน (exam_batch_id) |
| **ผลการเรียนรู้** | `analytics` + `classroom-report` + `curriculum-auditor` | analytics_engine + score DB | learning_objective_id ในข้อสอบ+คะแนน |
| **ภาพรวม** | **Board** (การ์ดทุกโดเมน) | ทุกตาราง | — |

### 6.3 หลัก 3 ข้อ (บังคับ)

1. **Context ร่วม:** เลือกปี/เทอม/วิชา/ห้องครั้งเดียว (sidebar/context store) → เปลี่ยนหน้าไม่ต้องเลือกใหม่ — **ไม่ใช่ URL param ล้วน** (กันหลง context)
2. **Data เดียว:** หน้า = มุมมองของ DB เดียวกัน — **ห้ามสร้างตาราง/state copy ต่อหน้า** (เช่น "ข้อสอบของหน้าแผน" แยกจาก "ข้อสอบระบบ")
3. **แก้ที่เดียว เห็นทุกหน้า:** อัปเดตผ่าน service layer (`app/services/`) — ทุกหน้า/ทุกฟีเจอร์ (GovDoc/ตารางสอน/ปพ.5/วPA) อ่านชุดข้อมูลเดียวกัน

⚠️ **กติกา:** อย่าไปต่อยอด `workspace/page.tsx` (2,679 บรรทัด) — แยกหน้าตามโดเมน; workspace เหลือเป็น "จุดเข้า + นักเรียน" เท่านั้น

---

## 7. กลยุทธ์การเปลี่ยนผ่านระบบเดิม → v2.0 (Migration Path)

> **หน้าแรกหลัง login ต้องเปลี่ยน + ระบบเดิม "demote" (ลดบทบาท) ไม่ลบทิ้ง** — ผู้ใช้เก่ายังเข้าของเก่าได้ระหว่างเปลี่ยน (dual-path)

### 7.1 หน้าแรกหลัง login (role-based landing)

```
ปัจจุบัน: ทุก role → หน้าแรกเดียวกัน (dashboard/workspace)
เปลี่ยนเป็น (v2.0 MVP):
  ├─ teacher        → "ภาพรวมวันนี้" (ตารางวันนี้ + งานด่วน + สอนแทนสะสม + ปฏิทินสัปดาห์)
  ├─ academic_head  → Mission Control วิชาการ (pacing + ตารางทั้งโรงเรียน)
  ├─ school_admin   → Mission Control วิชาการ + ปุ่มจัดการ
  ├─ director       → Executive Dashboard (KPI อ่านอย่างเดียว + อนุมัติ)
  └─ admin          → ภาพรวมระบบ (เดิม — คงไว้)
```
**เงื่อนไขหน้าแรกครู:** ต้องเป็น "Daily Companion" — ข้อมูลวันนี้/งานด่วน (query เฉพาะวันนี้ เร็ว) **ไม่ใช่** load ทั้ง workspace

### 7.2 ระบบเดิม = demote ไม่ลบ (แมปฟังก์ชันเดิม → ใหม่)

| ฟังก์ชันเดิม (Workspace tab) | ไปอยู่ที่ใหม่ | สถานะ |
|---|---|---|
| lesson-plans (แผน) | แยกเป็น **หน้าแผน** (Domain Separation §6) | 🔴 ใหม่ |
| assessment-items (ข้อสอบ) | `exam-analyzer` + **คลังข้อสอบ** | ✅ มี → ขยาย |
| report-cards (รายงาน) | `gradebook` + **ปพ.5/BYOT** | ✅ มี → ขยาย |
| analytics (วิเคราะห์) | `analytics` + `mission-control` (pacing) | ✅ มี → ขยาย |
| classrooms / students (ห้อง/นักเรียน) | **เหลือใน Workspace** (จุดเข้า + นักเรียน) | ✅ คงไว้ |

### 7.3 3 เฟส Migration Path

```
เฟส 1 (v2.0 MVP รอบ 1):  เพิ่ม role landing + หน้าใหม่ → ระบบเก่ายังเข้าได้
                          (เมนู "Workspace เดิม" — dual-path ชั่วคราว)
เฟส 2 (v2.0 MVP รอบ 2):  ย้ายฟังก์ชันทีละโดเมน → workspace ค่อยๆ เหลือนักเรียน/จุดเข้า
เฟส 3 (v3.0):            workspace ยุบรวมเป็น Board หรือเหลือเฉพาะนักเรียน
                          → ลบโค้ด tab ที่ย้ายแล้ว (หลังผู้ใช้ใหม่ครบ)
```
**ทำไมไม่ลบทิ้งทีเดียว:** ครูที่คุ้นเคยของเก่าต้องมีทางเปลี่ยนผ่าน — หน้าใหม่ = default, หน้าเก่า = backup — ปิดทีหลังเมื่อ adoption ครบ

### 7.4 Sidebar ใหม่ (4 กลุ่ม — implement แล้ว 2026-10-14, ดู ADR-0019)

| กลุ่ม | รายการ | route | role / โหมด |
|---|---|---|---|
| ① 📌 ประจำวัน | ภาพรวมวันนี้ (Today Cockpit) · ตารางสอนและสอนแทน · กิจกรรมและแจ้งเตือน | `/` · `/plugins/kru/timetable` · `/plugins/kru/mission-control/calendar` | ทุก role / teacher+ |
| ② 📚 จัดการเรียนรู้ | แผนการสอน & ตัวชี้วัด · สแกนตรวจข้อสอบ · คะแนนสด & ปพ.5 · วิเคราะห์ผล · คลังวิชาเรียน · ห้องเรียน | `/plugins/kru/workspace` · `/plugins/kru/exam-analyzer` · `/plugins/kru/gradebook` · `/plugins/kru/analytics` | teacher+ |
| ③ 🏛️ งานบริหาร & วิชาการ | Pacing Telemetry · จัดตารางสอนกลาง · เอกสาร & คำสั่งราชการ | `/academic/pacing-telemetry` · `/plugins/kru/timetable/admin` · `/plugins/kru/govdoc` | **SCHOOL เท่านั้น** — academic_head/school_admin · school_admin · teacher+ |
| ④ 🗂️ เครื่องมือทั้งหมด | คลังแอปพลิเคชัน · ตั้งค่าบัญชี · Workspace เดิม (dual-path) · ระบบ (admin role-gated) | `/apps` · `/settings` · `/legacy` · `/admin/*` | ทุก role / admin |

> หมายเหตุ implement จริง: `/plugins/kru/workspace/lesson-plans` (ตาม spec เดิม) ไม่ได้สร้าง —
> workspace เป็น tab-based และ `/workspace/*` โดน dynamic route `[classroom_token]` —
> "แผนการสอน" ลิงก์ไป `/plugins/kru/workspace` (จุดเลือกวิชา) แทน

### 7.5 งานต้องทำควบคู่

- **Redirect ตาม role หลัง login** (ใช้ RBAC dep ที่มี)
- **Context ร่วมข้ามหน้า** (§6.3) — เลือกวิชา/ห้องครั้งเดียว เห็นทุกหน้า
- **หน้าแรกครูเร็ว** — query เฉพาะวันนี้ (timetable + tasks) ไม่ load ทั้ง workspace
- **เมนูกรอง role** (RBAC v2 — roles ใหม่)

---

## 8. Board (Kanban) — Phase G (v3.0) จาก board_v2.html

### 7.1 สิ่งที่อยู่ใน mockup
- **Top menu 4 รายการ:** เปิดวิชาเรียน / จัดการและสกัด / วิเคราะห์ไขว้ระบบ + AI / ตั้งค่าระบบ
- **Main layout:** Sidebar (context: ปี/เทอม/ชั้น/วิชา) + Board canvas (หลายคอลัมน์)
- **Card interactions:** drag + hover elevation + batch-select
- **`.ai-debate-card`:** การ์ด gradient ม่วงสำหรับงาน AI debate

### 7.2 งาน Frontend (port)
| จาก mockup | ไปที่ |
|---|---|
| Board layout (sidebar + columns + cards) | `frontend/components/kru/board/` — `Board.tsx`, `BoardColumn.tsx`, `BoardCard.tsx`, `BoardSidebar.tsx` |
| Drag & drop + batch select | `components/kru/board/use-board-dnd.ts` |
| AI debate card | `components/kru/board/AiDebateCard.tsx` — ต่อ `/api/v1/debate/*` |
| หน้าใหม่ | `app/plugins/kru/board/` (หรือโหมดสลับภายใน workspace — ตัดสินใจกับ UX) |

---

## 9. งาน Frontend / กติกา

- Components แยกตามบทบาท (`components/kru/`, `components/academic/`, `components/executive/`)
- **ไฟล์ใหม่ ≤600 บรรทัด** (AGENTS 13) — ห้ามต่อยอดไฟล์ยักษ์
- **Accessibility:** focus trap, keyboard nav สำหรับ drag-drop, screen-reader label (มี `components/accessibility/` ให้ใช้)
- **PWA shell (v2.0 MVP):** Service Worker + manifest — Daily Companion มือถือ
- ทุก endpoint ทดสอบผ่าน proxy :3000 (AGENTS 8)
- types ตรง Pydantic (AGENTS 5)

---

## 10. Acceptance Criteria

- [ ] Role landing ถูก (5 role → หน้าแรกต่างกัน) + เมนูกรองตามสิทธิ์
- [ ] หน้าแยกโดเมน: เปิด context ร่วมต่อเนื่องข้ามหน้า (เลือกวิชาที่หน้าแผน → หน้าข้อสอบเห็นวิชาเดิม)
- [ ] Workflows A–F ครบ (ขั้นตอนตาม §5) — ทดสอบผ่าน proxy :3000
- [ ] ไม่มี data copy ต่อหน้า (audit: หน้าโดเมนอ่านตารางกลาง ไม่มี state ซ้ำ)
- [ ] **Migration Path:** role landing ทำงาน · dual-path ใช้งานได้ (หน้าเก่าเข้าได้ระหว่างเฟส 1–2) · หน้าแรกครู load เร็ว (query เฉพาะวันนี้)
- [ ] Board render ข้อมูลจริง + ลากการ์ดเปลี่ยนสถานะ + AI debate ทำงาน
- [ ] ผ่าน ux-review สกอร์ ≥7 (IA/workflow/accessibility/Thai-locale)

---

## 11. ประมาณการ

| งาน | ประมาณการ |
|---|---|
| Page Architecture + แยกหน้าโดเมน (ออกจาก workspace) | ~3–4 wk |
| Workflows + UX polish (landing/context store/PWA shell) | ~2 wk |
| **Migration Path (sidebar 4 กลุ่ม + role redirect + dual-path UI)** | **~1 wk** |
| Board (Phase G) | ~3 wk |
| **รวม** | **~9–10 wk** (คนเดียว + AI — ครอบ v2.0 MVP + v3.0 G) |

---

## 12. ADR / หมายเหตุ

- ไม่ต้อง ADR แยกถ้าไม่เปลี่ยนสถาปัตยกรรม (หน้าแยก = UI layer เท่านั้น — DB ไม่เปลี่ยน)
- **Cross-page context** เป็น state ร่วม (context store — pattern sidebar board_v2) — ระบุใน design หน้าทุกหน้า
- **Migration:** dual-path เป็นการชั่วคราว (เฟส 1–2) — workspace demote ไม่ลบทันที; ลบ tab เก่าเฉพาะหลัง adoption ครบ (เฟส 3)
- ต้องอัปเดต `docs/CODEBASE_MAP.md` §3–4 เมื่อแยกหน้า/ย้าย component
- หมายเหตุ: `KRU_FRONTEND_MOCKUP_ADAPTATION_PLAN.md` ครอบ mockup ชุดเก่า — board_v2 ต้องเขียนครอบใหม่ (เอกสารนี้)

---

*สร้าง: 2026-10-13 · อัปเดตจาก 2026-09-02 (Board) เป็น UX Master Spec · ผ่าน ux-review ก่อนเริ่ม implement*
