# Feature: Academic Mission Control — Rolling Horizon Calendar & Curriculum Pacing Engine

> แผนย่อยของ [PLAN.md](../PLAN.md) **v2.0 MVP (รอบ 2)** · ผูกกับ [timetable.md](timetable.md) (Phase B — Layer 1 master) + [govdoc-engine.md](govdoc-engine.md) (SmartDoc = GovDoc extraction — Layer 3 input) + [teacher-reports.md](teacher-reports.md) (ปพ.5/GradeMapper — pacing verification) · Dual-mode ตาม [suite-dual-mode.md](suite-dual-mode.md)
> หลักการ: **"3 ชั้น non-destructive"** — ปฏิทินกิจกรรม/ส่งงานครอบทับตารางสอน (Master baseline ไม่ถูกแก้) · ตารางปรับรายวันตามกิจกรรมโดย**คาบไม่เปลี่ยนมาก** (rolling horizon 7–14 วัน) · ข้อมูลกิจกรรม/เส้นตายมาจาก **GovDoc extraction** (SmartDoc)

---

## 1. วัตถุประสงค์

ตารางสอนแบบ static ที่จัดตอนต้นเทอม **เสื่อมสภาพเร็ว** จากเหตุการณ์จริง (วันหยุดราชการ, ลากิจ, กีฬาสี, ไหว้ครู, ภารกิจราชการ) — ฟีเจอร์นี้เป็น **Dynamic Line Dispatcher & Pacing Telemetry**:

1. **แยก Baseline ออกจากรายวัน:** เก็บ master solver blueprint ไว้ไม่แตะ + สร้าง `daily_schedule_instances` (YYYY-MM-DD) แบบ Rolling Horizon 7–14 วัน
2. **Multi-Layer Event Overlay:** รับกิจกรรม/หนังสือเวียนจาก **GovDoc (SmartDoc)** → suppress คาบที่ถูกครอบทับ → เข้า Deficit Ledger — **ไม่ต้อง re-solve ทั้งโรงเรียน**
3. **Predictive Pacing & 80% Compliance Telemetry:** ติดตามความก้าวหน้าหลักสูตรเทียบตัวชี้วัด (KPA/Bloom milestone) + พยากรณ์ชั่วโมงสอนรวม — **เตือนก่อนตก มส (เข้าไม่ถึง 80%)** ก่อนสอบปลายภาค

---

## 2. สถานะจริง (ตรวจสอบโค้ด 2026-10-13) — อ่านก่อน

| ของเดิม | สถานะ | ใช้ทำอะไร |
|---|---|---|
| APScheduler (`backend/app/scheduler.py` — cron curriculum sync) | ✅ มี | **รากของ Rolling Horizon Generator** (nightly 02:00) — ไม่ต้องเพิ่ม worker infra |
| `celery==5.6.3` | 🟡 ใน requirements แต่ **ไม่ถูก import ที่ไหน** (dormant) | ทางเลือก worker — ❓ ตัดสินใจร่วมกับ Celery decision เดิม (gap-analysis §10) |
| Timetable solver POC (OR-Tools) | 🟡 POC ผ่าน (repo นอก) — **ยังไม่ port เข้า backend** | Layer 1 master ต้องมี Phase B ก่อน |
| GovDoc extraction (canonical JSON — header/schedule_activities/deadlines) | 🟡 ออกแบบแล้ว (govdoc-engine.md) | **= "SmartDoc" ใน spec** — transformer ต้องแมปจาก `extracted_data` |
| ปพ.5/GradeMapper + score DB | 🟡 ออกแบบแล้ว (teacher-reports.md) | ใช้ยืนยัน milestone จริง (actual_verified_milestone) |
| `substitute_logs` (v2.0 MVP) | 🔴 แผน (timetable.md §2) | resolve ครูแทนใน rolling horizon |
| Calendar/event code | 🔴 ไม่มีเลย | สร้างใหม่ทั้งหมด |
| `backend/workers/` | 🔴 ไม่มี | สร้างใหม่ (spec ระบุ) |

---

## 3. สถาปัตยกรรม (3-Layer Stack — non-destructive)

```
┌────────────────────────────────────────────────────────────────────────────┐
│  LAYER 3: GovDoc Tasks & Deadlines (Checklist Layer) — จาก SmartDoc         │
│  • คำสั่งโรงเรียน/บันทึกข้อความ → teacher_action_tasks (ปพ.5 submission,     │
│    syllabus submission, budget liquidation) + ปฏิทินแสดงเส้นตาย              │
├────────────────────────────────────────────────────────────────────────────┤
│  LAYER 2: Academic Calendar & Event Overlay (Exception Layer)               │
│  • ไหว้ครู/กีฬาสี/ทัศนศึกษา/สอบกลาง-ปลายภาค → academic_calendar_events       │
│  • Suppress คาบ → lost_teaching_periods (Deficit Ledger)                   │
├────────────────────────────────────────────────────────────────────────────┤
│  LAYER 1: Master Timetable Baseline (Frozen Anchor) — timetable_entries     │
│  • Golden template จาก OR-Tools CP-SAT (0 collision: ครู/ห้อง/นักเรียน)      │
│  • ห้ามแก้ — rolling horizon แค่ "materialize" รายวัน                       │
└────────────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
        daily_schedule_instances (7–14 วัน)
        ├─ operational_status: SCHEDULED / SUPPRESSED_BY_EVENT / SUBSTITUTED / COMPLETED / CANCELLED
        ├─ actual_teacher_id (substitute resolved)
        └─ → course_pacing_trackers (lost/taught/made-up + pacing status)
```

**Mapping กับ dual-mode:** standalone (suite) ใช้ SQLite + ปฏิทิน/กิจกรรมที่ครูกรอกเอง · platform ใช้ PG + SmartDoc/GovDoc + RBAC · **Student data:** standalone ห้าม (ตาม suite rule)

---

## 4. Rolling Horizon Generator (7–14 วัน)

- **Trigger:** APScheduler nightly 02:00 UTC+7 (pattern `scheduler.py`) — หรือ weekly (เลือก: รันทุกคืน ปลอดภัยสุด)
- **ขอบเขต:** materialize `T₀ → T₀₊₁₄` (ชดเชยช่วงสุดสัปดาห์/หยุด)
- **Logic:**
  1. อ่าน Layer 1 `timetable_entries` (publish แล้ว) → สร้าง recurrence เป็นวันที่จริง
  2. ทับ Layer 2 events (approved leave/วันหยุด/กิจกรรม) → suppress คาบ → ledger
  3. Pre-allocate ครูแทนจาก `substitute_logs`/substitute matching (ไม่ re-solve)
  4. คงความเสถียร: ครู/นักเรียนเห็นตารางล่วงหน้า 7–14 วัน ไม่สับสนรายวัน

---

## 5. Event Override & Deficit Ledger (Lost Period Accounting)

- ลงทะเบียน/สกัดกิจกรรม ("ไหว้ครู คาบ 1–4 พฤหัส") → คาบที่โดน = `SUPPRESSED_BY_EVENT` → `lost_teaching_periods` ผูก tracker รายวิชา
- **Auto-Recovery Matching:** scan **Common Free Windows** (ครู + กลุ่มห้องว่างตรงกัน — deterministic เช่นเดียวกับ substitute matching) → เสนอ make-up 1 คลิก
- **Make-up ยืนยันแล้ว:** status → `made_up=True` + เข้า `made_up_periods_count`

---

## 6. Curriculum Pacing & 80% Minimum Hours Burn-Down

- **กฎหมาย:** นักเรียนต้องเข้าเรียน ≥ 80% ของชั่วโมงรวม → มีสิทธิ์สอบ (กัน มส)
- **สูตรพยากรณ์:**
  ```
  Projected Effective Hours = Actual Taught + Remaining Scheduled − Suppressed By Events + Make-up Hours
  ```
- **Early Warning Telemetry:**
  - **Pacing Lag:** คะแนนจริงใน ปพ.5 ล้าหลัง milestone ตามปฏิทิน > 1.5 สัปดาห์ → flag `BEHIND`
  - **Andon Hours Alert:** projected < 82% ก่อนกลางภาค → แจ้ง **ฝ่ายวิชาการ + ครูโฮมรูม** ให้จัดคาบชดเชย
- ⚠️ **pacing = telemetry ไม่ใช่ enforcement** — ระบบเตือน/แนะนำ ฝ่ายวิชาการตัดสินใจ (deterministic-first ADR-0002)

---

## 7. Data Model (ใหม่ใน `plugins/kru/models.py` — Alembic เท่านั้น, ADR-0005)

| ตาราง | คอลัมน์หลัก | หมายเหตุ |
|---|---|---|
| `academic_calendar_events` | school_id, academic_year, term, title, event_type (`HOLIDAY`/`CEREMONY`/`EXAM_PERIOD`/`ACTIVITY`), start/end_date, start/end_period_num (NULL=ทั้งวัน), affects_teaching, affected_grade_levels (JSONB), metadata (JSONB — smartdoc_id) | Layer 2 |
| `daily_schedule_instances` | school_id, calendar_date, slot_index, class_id, subject_id, assigned_teacher_id, **actual_teacher_id** (substitute), room_id, operational_status (`SCHEDULED`/`SUPPRESSED_BY_EVENT`/`SUBSTITUTED`/`COMPLETED`/`CANCELLED`), event_disruption_id, attendance_checked | UNIQUE(date, slot, class) + indexes (date,class / date,teacher) |
| `course_pacing_trackers` | school_id, year, term, class_id, subject_id, mandated_total_periods, min_attendance_threshold_pct (80.00), total_scheduled/lost/actual_taught/made_up_periods, expected_curriculum_milestone, actual_verified_milestone, pacing_status (`ON_TRACK`/`BEHIND`/`AT_RISK_HOURS`) | UNIQUE(class, subject, year, term) |
| `lost_teaching_periods` | tracker_id (FK cascade), disrupted_date, slot_index, reason, event_id, is_made_up, make_up_date, make_up_slot_index | Deficit Ledger |
| `teacher_action_tasks` | school_id, teacher_id, title, task_category (`PP5_SUBMISSION`/`EXAM_PREP`/`PROJECT_REPORT`/`DUTY`), due_datetime, source_smartdoc_id, source_document_title, is_completed, completed_at, reminder_days_before | Layer 3 — จาก GovDoc |

> scope ทุก query: `school_id` + `is_active` (AGENTS 4) · UUID both-format (AGENTS 9) · soft-delete สำหรับ events/tasks

---

## 8. SmartDoc Pipeline Connector (GovDoc → ปฏิทิน/งาน)

- **Transformer ใหม่** (`plugins/kru/mission_control/smartdoc_connector.py`): อ่าน `school_documents.extracted_data` (GovDoc canonical JSON) → 2 ทาง:
  - กิจกรรม/วันปิด (schedule_activities, กำหนดการ) → upsert `academic_calendar_events` (metadata.smartdoc_id = document id — กันซ้ำ)
  - เส้นตาย/ภาระ (คำสั่ง/หนังสือเวียน: "ส่ง ปพ.5 ภายใน 18 ต.ค.") → `teacher_action_tasks` (due_datetime + reminder_days_before)
- **Manual fallback:** ฝ่ายวิชาการลงกิจกรรมเองได้ (event CRUD) — ไม่รอ SmartDoc

---

## 9. งาน Backend

| Endpoint | สิทธิ์ | หน้าที่ |
|---|---|---|
| `POST/GET /kru/calendar/events` | school_admin (POST) / teacher (GET) | CRUD กิจกรรม Layer 2 (+ รับจาก SmartDoc) |
| `GET /kru/calendar/daily?date&class_id` | teacher | ตารางรายวันที่ materialize แล้ว (พร้อม status overlay) |
| `GET /kru/calendar/tasks` | teacher (ตัวเอง) / school_admin (ทั้งโรงเรียน) | Checklist Layer 3 + ติ๊กเสร็จ |
| `GET /kru/calendar/pacing?year&term` | school_admin / academic_head (RBAC v2) | pacing matrix + 80% risk radar data |
| `POST /kru/calendar/makeup/suggest` | school_admin | หา Common Free Windows → แนะนำ make-up |
| `POST /kru/calendar/makeup/confirm` | school_admin | ยืนยัน make-up → update ledger + instances |

**Worker jobs** (`backend/workers/mission_control/` — ต่อ scheduler.py):
- `rolling_horizon_generator.py` — nightly 02:00 materialize T₀→T₁₄
- `pacing_telemetry_calculator.py` — เทียบ ปพ.5 entries กับ milestone dates
- `hours_burn_down_checker.py` — คำนวณ 80% projection + ส่ง notification (ฝ่ายวิชาการ/โฮมรูม)

---

## 10. งาน Frontend

| หน้า/Component | รายละเอียด |
|---|---|
| **Teacher Cockpit** (`/teacher/mission-control`) | Dual view: Weekly Timetable Grid (event tags/cancellation/substitute) + Monthly Operational Calendar (คาบ/เวร/เส้นตายจาก SmartDoc) + Side-rail Task Checklist + Period Card (syllabus indicator `ค 1.1 ป.2/1`, pacing target, quick attendance/grade) |
| **Academic Director Mission Control** (`/academic/pacing-telemetry`) | Pacing Variance Heatmap (แดง/เหลือง = ล้าหลัง ≥2 wk) + 80% Hours Risk Radar (filter <82%) + Make-up 1-click |
| Components | `RollingCalendarView` · `HoursBurnDownBadge` · `MakeUpClassModal` |
| Suite shell | `app/suite/mission-control/*` (standalone — ไม่มี SmartDoc/student data) |

---

## 11. จุดเชื่อมกับระบบเดิม

| ระบบ | ความสัมพันธ์ |
|---|---|
| [timetable.md](timetable.md) (Phase B) | Layer 1 master (`timetable_entries`) + `substitute_logs` (resolve ครูแทน) + grade_group/co-teaching |
| [govdoc-engine.md](govdoc-engine.md) (SmartDoc) | `school_documents.extracted_data` → events/tasks (connector §8) |
| [teacher-reports.md](teacher-reports.md) | ปพ.5 entries/GradeMapper → verify milestone จริง (pacing) |
| RBAC v2 (roles) | `academic_head`/`school_admin` ดู pacing; teacher เห็นของตัวเอง |
| notification infra (แผนเดิม) | Andon Hours Alert → ฝ่ายวิชาการ/โฮมรูม |

---

## 12. Tier & Entitlement (ต่อ suite-dual-mode §4)

| ความสามารถ | Free | Paid | Platform |
|---|---|---|---|
| ปฏิทินกิจกรรม + ปรับตารางรายวัน (rolling horizon) | ✅ (กรอกเอง) | ✅ | ✅ + จาก SmartDoc |
| Task checklist จากคำสั่ง (SmartDoc) | ❌ | ✅ | ✅ |
| Pacing/80% telemetry + make-up 1-click | ❌ | ✅ | ✅ |
| ฝ่ายวิชาการ/ผอ. dashboard + notification | ❌ | ❌ | ✅ |

---

## 13. Acceptance Criteria

- [ ] Rolling horizon materialize 14 วันถูก (ตรง recurrence + ทับ leave/event) — ครูเห็นตารางล่วงหน้า
- [ ] กิจกรรมลงทะเบียน/สกัดจาก GovDoc → คาบถูก suppress → `lost_teaching_periods` ถูกต้อง
- [ ] Make-up 1-click เสนอเฉพาะช่องว่างจริง (ครู + ห้องว่าง — deterministic) → ยืนยันแล้ว update ครบ
- [ ] Pacing: ปพ.5 entries ล้าหลัง >1.5 wk → flag `BEHIND`; projected <82% → alert ถึงฝ่ายวิชาการ/โฮมรูม
- [ ] Master baseline (`timetable_entries`) ไม่ถูกแก้โดย rolling horizon (ทดสอบ: re-generate ไม่เปลี่ยน baseline)
- [ ] RBAC: ครูเห็นเฉพาะตัวเอง/โรงเรียน (school mode); UUID both-format; ทดสอบผ่าน proxy :3000
- [ ] standalone ห้าม student data

---

## 14. ประมาณการ + ADR

| งาน | ประมาณการ |
|---|---|
| 5 ตาราง + migration | ~1 wk |
| Rolling horizon generator (worker) | ~1–2 wk |
| Event override + deficit ledger + make-up matching | ~1–2 wk |
| Pacing telemetry + 80% burn-down (worker + API + alert) | ~1–2 wk |
| SmartDoc connector (GovDoc → events/tasks) | ~1 wk |
| Frontend (Cockpit + Mission Control + 3 components) | ~2–3 wk |
| **รวม** | **~7–11 wk** (ต่อจาก Timetable Phase B + GovDoc extraction — ขึ้นกับรอบ 2 ยืนยัน) |

**`ADR-0017-academic-mission-control.md`** — ล็อก:
- **3 ชั้น non-destructive:** rolling horizon/materialize ห้ามแก้ master baseline; event ใช้ suppress + ledger (ไม่ re-solve)
- **Make-up matching deterministic** (Common Free Windows — ไม่ใช่ LLM เดา; LLM แค่แนะนำเพิ่มได้ผ่าน services/llm/)
- **Pacing/80% = telemetry ไม่ใช่ enforcement** — ระบบเตือน ฝ่ายวิชาการตัดสินใจ
- **"SmartDoc" = GovDoc extraction** — connector อ่าน `school_documents.extracted_data` (ไม่สร้าง pipeline สกัดซ้ำ)
- Worker ใช้ APScheduler (ต่อ scheduler.py) — celery ยัง ❓ (รวมกับ Celery decision เดิม)

---

*สร้าง: 2026-10-13 · อิง spec "Academic Mission Control" (2026-10-13) + โค้ดจริง (branch mvp-beta-1.3-backup) · ผ่าน architecture-review + pdpa-compliance ก่อนเริ่ม implement*
