# แผนสร้าง v2.0 MVP (Build Plan) — เริ่มสร้างระบบ

> **เอกสารปฏิบัติการ (Actionable Build Plan)** — ใช้คู่กับ [SYSTEM_OVERVIEW_AND_ROADMAP.md](SYSTEM_OVERVIEW_AND_ROADMAP.md) (ภาพรวม) + [sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) (Gap) — แยกเป็น Milestone พร้อมลำดับ/ขึ้นต่อกัน/เกณฑ์ผ่าน
> สถานะโค้ดจริง (ตรวจ 2026-10-13): branch `mvp-beta-1.3-backup` · Alembic 47 migrations · tests/kru/{unit,integration} พร้อม

---

## สถานะการสร้าง (อัปเดต 2026-10-13 — รอบที่ผู้ใช้สั่ง: ตารางสอน → ปฏิทิน → แจ้งเตือน → SmartDoc)

| Milestone | สถานะ | สรุปที่ทำ |
|---|---|---|
| **M0** Setup & Foundation | ✅ เสร็จ | Schema audit (48 migrations ผ่าน PG15 + ไม่มี structural drift) · pytest baseline ผ่าน (211 unit + 78 integration) |
| **M1** RBAC v2 + Schema Fields | ✅ เสร็จ (ราก) | `ck_users_role` CHECK 7 roles (batch_alter_table) · `Teacher.program_type`/`department` · `require_mep_head_scope`/`require_director_readonly` · test 8 จุด |
| **M5** Timetable Phase B | ✅ เสร็จ | OR-Tools CP-SAT solver (hard: ห้อง/ครู/co-teaching/grade_group mask · soft: fatigue/compact) · preflight · excel_parser · auto-assign (union) · API 12 endpoints · grid 5×8 drag-drop · ADR-0011 |
| **M6** Timetable v2 | ✅ เสร็จ | `class_teachers` N-ครู (checkpoint #1) + `secondary_teacher_id` ใน solver · `substitute_logs` ledger + approve/reject + notification hook |
| **M10** Mission Control (core) | ✅ เสร็จ (core + pacing) | 5 ตาราง · rolling horizon idempotent (checkpoint #2) · event overlay → deficit ledger · make-up deterministic · pacing/80% telemetry · nightly worker (APScheduler) · API `/kru/calendar/*` · ADR-0017 |
| **M8-lite** Notifications (in-app) | ✅ เสร็จ (in-app hub) | `notifications` ตาราง + service + API · hooks (publish/substitute/event/task due) · กระดิ่ง UI (poll 30s) · **VAPID/push รอรอบถัดไป** |
| **M4** GovDoc พื้นฐาน | ✅ เสร็จ | `plugins/govdoc/` (thai_locale + anchors/regex extraction) · `school_documents` archive · connector → events/tasks (dedupe smartdoc_id) · API extract/confirm/sign · หน้า GovDoc · ADR-0018 |
| **M2/M3** BYOT + ปพ.5 | ⏳ รอ | ตามลำดับเดิมของแผน — ยังไม่เริ่ม |
| **M7/M8 เต็ม/M9** | ⏳ รอ | ตามรอบ 2 |

> **Migrations ทั้งหมด: 53 ชุด** (48 เดิม + `rbac_v2_roles_and_teacher_fields` · `timetable_tables` · `mission_control_tables` · `notifications_table` · `school_documents_table`) — ทดสอบผ่านทั้ง SQLite (batch mode) และ PG15 (`sro_app_v2_dev`)
> **Test ใหม่:** 47 จุด (RBAC v2 8 · solver 7 · timetable integration 2 · mission control 4 · notifications 3 · govdoc 21 · +thai locale) — เต็ม suite ผ่าน

---

## 1. ภาพรวม + ขอบเขต

```
v2.0 MVP = รอบ 1 (เร่งด่วน — เอกสารออกได้จริง) → รอบ 2 (เต็ม) → ระยะ 2 (ต่อยอด)
เกณฑ์ "เสร็จ": ใช้ในโรงเรียนจริงได้ — ครูออก ปพ.5/รายงานได้ · ตารางสอน+ภาระงานจัดการได้ · ใช้มือถือได้
```

| ช่วง | ขอบเขต | ระยะเวลา |
|---|---|---|
| **รอบ 1** | RBAC v2 + BYOT core + ปพ.5/รายงาน + GovDoc extraction พื้นฐาน | ~6–8 wk |
| **รอบ 2** | Timetable (v2 + ledger) + Smart Exam Multi-Format + PWA/Portal/Dashboards + (❓Attendance/SDQ/Celery) | ~8–12 wk |
| **ระยะ 2** | Academic Mission Control + AI NL-to-Constraint | ~16–26 wk |

---

## 2. จุดเริ่มต้น (Start Point — สถานะโค้ดจริง)

### ✅ มีพร้อมแล้ว (ไม่ต้องสร้าง)
- สกัดข้อสอบ .docx/.pdf + Bloom/OBEC tagging + correct_answer (LLM + HITL) — `plugins/kru/` + `services/llm/`
- คะแนน + report cards + analytics 5 ระดับ + AI diagnostic + สรุปเทอม — `services/score_analytics.py`, `term_summary.py`, `ai_diagnostic.py`
- APScheduler (`app/scheduler.py`) · RBAC v1 (admin/school_admin/teacher/viewer) · PDPA zero-knowledge · tests/kru
- Deployment: docker compose (PG15/Redis/nginx/backup) + VPS runbook

### 🔴 ต้องสร้างใหม่ (ตาราง/ไฟล์หลัก)
| ของใหม่ | ไฟล์ | ขึ้นกับ |
|---|---|---|
| `document_templates` (core) | `app/models/template.py` | M2 |
| `grade_mappings` + `report_documents` | `plugins/kru/models.py` | M3 |
| `substitute_logs` / `grade_group` / `secondary_teacher_id` | `plugins/kru/models.py` | M1/M6 |
| `timetable_*` (lesson_blocks/entries/publish_logs) | `plugins/kru/models.py` | M5 |
| Template Engine (BYOT) | `app/services/template_engine/` | M2 |
| Solver port (OR-Tools) | `plugins/kru/timetable/` | M5 |
| Mission Control 5 ตาราง | `plugins/kru/models.py` | M10 |

### 📦 Dependencies ต้องเพิ่ม
`docxtpl` (M2 — jinja2/python-docx มีแล้ว) · `ortools` (M5 — ยังไม่อยู่ใน requirements) · OCR lib (M7 — ตัดสินใจ Tesseract/cloud)

---

## 3. Prerequisites (ก่อนเริ่ม)

- [ ] `backend/venv` พร้อม + `pip install -r requirements.txt` (รัน pytest baseline ผ่าน)
- [ ] DB: dev ใช้ SQLite (default) หรือ PG ผ่าน `scripts/dev-db.ps1` — ตรวจ 47 migrations ตรง models (AGENTS 1 schema audit)
- [ ] ตั้ง `backend/.env` (LLM key — Gemini/OpenAI ผ่าน `services/llm/`)
- [ ] รู้จัก test pattern: `backend/tests/kru/` + ทดสอบผ่าน proxy :3000 (AGENTS 8)

---

## 4. Milestones รอบ 1 (~6–8 wk)

### M0 — Setup & Foundation (~0.5 wk)
- [ ] Schema audit: 47 migrations vs models (AGENTS 1) — แก้ drift ถ้ามี
- [ ] รัน pytest baseline + ผ่าน · ตรวจ `openapi.json` route ครบ
- **เกณฑ์ผ่าน:** pytest ผ่าน, ไม่มี schema drift

### M1 — RBAC v2 + Schema Fields (~1–2 wk)
- [ ] Migration: roles enum + `Teacher.program_type` (regular/mep/ep) + `substitute_logs` + `timetable_lesson_blocks.grade_group/secondary_teacher_id`
- [ ] `app/api/dependencies/rbac.py`: `require_role` รองรับ mep_head/academic_head/director + scope logic (MEP head จำกัด program_type)
- [ ] Regression test UUID both-format (AGENTS 9)
- **เกณฑ์ผ่าน:** login 5 role → สิทธิ์ถูก · test ผ่าน proxy
- **ไฟล์:** `plugins/kru/models.py`, `app/api/dependencies/rbac.py`, alembic migration, tests

### M2 — BYOT Layer 0 (Core Template Engine) (~2–3 wk)
- [ ] `app/models/template.py` — `document_templates` (schema_mapping = variable dictionary, status draft/approved, is_system_default, version)
- [ ] `app/services/template_engine/` — `hydrate.py` (docxtpl + Jinja2 sandbox) · `validate.py` (tag validation) · `mock_data.py` (dry-run) · `lifecycle.py`
- [ ] API: `POST .../templates` (upload) · `/{id}/validate` · `/{id}/dry-run` · `/{id}/approve` · `/{id}/render`
- [ ] Seed system defaults: ปพ.5 · แผน Active Learning · รายงานผู้ปกครอง · CAR ch4 (ไฟล์ .docx + variable dictionary)
- [ ] เพิ่ม `docxtpl` ใน requirements
- **เกณฑ์ผ่าน:** render คง layout 100% (diff โครงสร้าง .docx ก่อน-หลัง — ต่างแค่ค่าที่ฉีด) · validate จับแท็กผิด · dry-run ใช้ mock (PDPA)
- **ไฟล์:** ใหม่ทั้งหมดตามบน + tests/unit

### M3 — Teacher Reports Layer 1 (GradeMapper + ปพ.5) (~2–3 wk)
- [ ] `grade_mappings` + GradeMapper (deterministic cutoff — default สพฐ. + school override)
- [ ] Report Service: scope resolver → section builder (reuse score_analytics/term_summary) → **Report JSON = context_data** (BYOT)
- [ ] API `/kru/reports/*`: available · generate · download (docx/pdf/xlsx) · grade-mappings CRUD
- [ ] Render ปพ.5 · ปพ.6/รายงานผู้ปกครอง (AI diagnostic → ภาษาไทย) · CAR ch4 (สถิติอัตโนมัติ)
- **เกณฑ์ผ่าน:** ปพ.5 เกรดตรงเกณฑ์ · export ครบ format · ผ่าน proxy :3000
- **ไฟล์:** `plugins/kru/models.py` (+grade_mappings/report_documents), `app/services/reports/`, `app/api/v1/kru/reports.py`

### M4 — GovDoc Extraction พื้นฐาน (SmartDoc) (~1–2 wk)
- [ ] สกัดคำสั่ง/หนังสือเวียน: anchors ง่าย (ด้วย/ตามที่/จึงเรียนมา) + LLM strict JSON → `school_documents` (draft) + `teacher_action_tasks` (deadlines)
- [ ] Thai locale พื้นฐาน: พ.ศ.↔ค.ศ. parser (เดือนเต็ม/ย่อ)
- **เกณฑ์ผ่าน:** เอกสารจริง 3–5 ฉบับ → JSON ตรง ≥ เป้า · deadline → tasks
- **ไฟล์:** `plugins/govdoc/` (models + extraction) หรือ `plugins/kru/govdoc_extract/` (ตัดสินใจ placement ตาม ADR-0001/0015)

---

## 5. Milestones รอบ 2 (~8–12 wk)

### M5 — Timetable Phase B (~4–5 wk)
- [ ] เพิ่ม `ortools` · port solver/preflight/excel_parser (POC) → `plugins/kru/timetable/`
- [ ] Models: `timetable_lesson_blocks` / `timetable_entries` / `timetable_publish_logs` + UniqueConstraint
- [ ] API: blocks CRUD · generate · validate-move · publish (auto-assign ครู→ห้อง — union กับ manual)
- [ ] Frontend: grid 5×8 drag-drop + highlight + conflict tooltip
- **เกณฑ์ผ่าน:** solver OPTIMAL/FEASIBLE/INFEASIBLE จากข้อมูลจริง · publish → TeacherClassroomAssignment ถูก

### M6 — Timetable v2 (Co-teaching + Ledger) (~1–2 wk)
- [ ] ใช้ fields M1 (secondary_teacher_id/grade_group) ใน solver constraint (ครูคู่ + ล็อกช่วงชั้น)
- [ ] `substitute_logs` + Ledger API (สะสมชั่วโมงรายคน) + approve/reject flow
- **เกณฑ์ผ่าน:** co-teaching ไม่ชน · ledger ถูกต้อง

### M7 — Smart Exam Multi-Format (~3–4 wk)
- [ ] OCR รูปถ่าย (document_processor.py:504 placeholder → จริง) · นำเข้าข้อสอบ Excel/CSV + raw text paste
- [ ] Difficulty auto-tag (ง่าย/ปานกลาง/ยาก — deterministic/LLM hybrid) + domain skills (Vocabulary/Grammar/Reading)
- **เกณฑ์ผ่าน:** benchmark ชุดข้อสอบจริง — precision/recall ≥ เป้า

### M8 — PWA & Push + Portal + Dashboards (~3–4 wk)
- [ ] Service Worker + manifest + VAPID push (notification service) — sro 2.01 มิติ 3
- [ ] Personal Portal (หน้าแรกครู: ตารางวันนี้/งานด่วน/สอนแทนสะสม) — ux-ui-v2 §7
- [ ] Dashboards: MEP Head · Academic Head (pacing/heatmap) · Director (KPI read-only + Pending Approvals)
- **เกณฑ์ผ่าน:** push ถึงมือถือ · portal เร็ว · RBAC v2 กันข้าม role

### M9 — ❓ ตามรอบ 2 ยืนยัน (~3–5 wk เพิ่ม)
- [ ] Attendance / SDQ / คุณลักษณะ 8 ประการ (ถ้ายืนยัน) · Celery decision · Bookmarklet

---

## 6. ระยะ 2 (ต่อจากรอบ 2 — v2.0/v3.0)

### M10 — Academic Mission Control (~7–11 wk)
- [ ] 5 ตาราง (academic_calendar_events/daily_schedule_instances/course_pacing_trackers/lost_teaching_periods/teacher_action_tasks)
- [ ] Rolling Horizon worker (APScheduler nightly) + Event Overlay + Deficit Ledger + Make-up 1-click
- [ ] Pacing/80% telemetry + SmartDoc connector (จาก M4) + Cockpit/Mission Control UI
- ดู [academic-mission-control.md](features/academic-mission-control.md)

### M11 — AI NL-to-Constraint (~9–15 wk)
- [ ] Constraint Schema + NL extraction + HITL การ์ด + Constraint Set + Explainer (MUS)
- ดู [timetable.md](features/timetable.md) §9

---

## 7. แผนภาพขึ้นต่อกัน

```
รอบ 1:  M0 → M1 → M2 → M3  (เส้นหลัก — เอกสารออกได้หลัง M3)
              └──→ M4 (SmartDoc — ป้อน M10)
รอบ 2:  M5 → M6 ──→ M11 (NL-to-Constraint ต่อจาก M5/M6)
        M2/M3 ──→ M8 (Portal ใช้ BYOT/ปพ.5)
        M4 ──→ M10 (Mission Control ใช้ SmartDoc)
        M7 คู่ขนาน M5–M8 ได้ (ไม่พึ่งกัน)
ระยะ 2: M10, M11 (ต่อจากรอบ 2)
```

---

## 8. กติกา / Test Strategy (ทุก Milestone)

- ทดสอบผ่าน proxy :3000 (AGENTS 8) — pytest + frontend test + E2E (Playwright)
- UUID both-format ทุก query (AGENTS 9) + regression test
- RLS + scope `school_id` + soft-delete `is_active` (AGENTS 4/10)
- Schema เปลี่ยน → Alembic migration เท่านั้น (AGENTS 6) + อัปเดต DATABASE_SCHEMA.md
- ไฟล์ใหม่ ≤600 บรรทัด (AGENTS 13) — แยก sub-module ตั้งแต่แรก
- ทุก endpoint ใหม่มี RBAC dep + Pydantic schema ตรง frontend types (AGENTS 5)
- AI ฟีเจอร์: deterministic-first + HITL + benchmark gate (ชุดข้อมูลจริง) ก่อนเปิด

---

## 9. Risk & Gates

| ความเสี่ยง | เกต (Gate) |
|---|---|
| Requirement ยังไม่ final (sro 2.01 = DRAFT) | **รอบ 2 ต้องยืนยันเป็นชุดก่อน M9** — อย่าเริ่ม M9 ล่วงหน้า |
| BYOT layout เพี้ยน | M2 acceptance: diff โครงสร้าง .docx ก่อน-หลัง render |
| Identity ครู match ผิด (auto-assign) | preview+confirm ทุก auto-assign (PLAN.md risk 2) |
| OCR ต้นทุน/แม่นยำ | M7 benchmark ก่อนเปิด — ถ้าไม่ผ่าน เลื่อนไปรอบถัดไป |
| Celery vs APScheduler | ตัดสินใจก่อน M8 (ถ้าต้อง worker หนัก) |
| Solver port ใช้เวลานาน | M5 แยก POC gate — port ทีละส่วน (solver→parser→API) |

---

## 10. สรุป Timeline

| wk | Milestone | ใช้ได้จริงเมื่อ |
|---|---|---|
| 0–1 | M0 + M1 (RBAC v2) | สิทธิ์ 5 role |
| 1–4 | M2 (BYOT core) | แม่แบบ/validate/dry-run |
| 3–6 | M3 (ปพ.5/รายงาน) | ✅ **ครูออก ปพ.5/ผู้ปกครองได้** |
| 5–7 | M4 (GovDoc พื้นฐาน) | สกัดคำสั่ง → tasks |
| 7–12 | M5 + M6 (Timetable + ledger) | ✅ **ตารางสอน + ภาระงาน** |
| 9–13 | M7 (Smart Exam) | นำเข้าข้อสอบทุกรูปแบบ |
| 10–14 | M8 (PWA/Portal/Dashboards) | ✅ **ใช้มือถือได้** |
| 14+ | M9 (❓) / ระยะ 2 (M10/M11) | ตามรอบ 2 |

**เริ่มสร้าง:** M0 → M1 → M2 → M3 (เส้นหลักรอบ 1) — หลัง M3 เริ่มใช้งานจริงได้ก่อน แล้วค่อยเดินรอบ 2

---

*สร้าง: 2026-10-13 · อ้างอิงโค้ดจริง (branch mvp-beta-1.3-backup) + feature docs ทั้งหมด · ผ่าน architecture-review ก่อนแต่ละ Milestone ใหญ่ (M2/M5/M7/M10)*
