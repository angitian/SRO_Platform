# Feature: ตารางสอน (Timetable) — Port จาก POC เข้าแพลตฟอร์ม

> แผนย่อยของ [PLAN.md](../PLAN.md) Phase B · ต้นแบบ: repo `angitian/SRO_Timetable` (solver OR-Tools CP-SAT, POC ผ่านทดสอบ: OPTIMAL <0.7s, 0 violation, 120 blocks/25 ครู/12 ห้อง)

## 1. วัตถุประสงค์
นำเครื่องมือสร้างตารางสอนอัตโนมัติ (deterministic solver — ไม่ใช่ LLM) เข้าสู่แพลตฟอร์ม + **auto-assign ครู→ห้องใน school mode** (ประจำชั้น/ประจำวิชา) ใช้ได้ทั้งโหมดพ่วง (platform) และ standalone (suite)

## 2. Data Model (ใหม่ใน `plugins/kru/models.py`)

| ตาราง | คอลัมน์หลัก | FK |
|---|---|---|
| `timetable_lesson_blocks` | teacher_id, **secondary_teacher_id** (co-teaching — ครูคู่ MEP/EP), classroom_id, subject_area, periods_per_week, is_double_period, fixed_day, fixed_period, is_homeroom, **grade_group** (ป.ต้น/ป.ปลาย/ม.ต้น/ม.ปลาย — constraint masking), is_active | → teachers, classrooms |
| `timetable_entries` | school_id, academic_year, semester, day_of_week(1–5), period_number(1–8), lesson_block_id | → school, lesson_blocks |
| `timetable_publish_logs` | school_id, published_by, entries_count, created_at | → school, users (audit) |
| `substitute_logs` (**ใหม่ — v2.0 MVP**) | school_id, original_teacher_id, substitute_teacher_id, timetable_entry_id, date, period, reason, status (`pending`/`approved`/`rejected`), approved_by | → schools, teachers, timetable_entries, users |

UniqueConstraint: `(classroom_id, day_of_week, period_number, year, semester)` + `(teacher_id, day_of_week, period_number, year, semester)` — กันซ้ำจาก solver/import
> `substitute_logs` = **Substitute Workload Ledger** (sro 2.01 มิติ 2) — บันทึกชั่วโมงสอนแทนสะสมรายคนทั้งเทอม ใช้เป็นหลักฐานความยุติธรรม (ดู §3 ledger API + [sro-v2-gap-analysis.md](sro-v2-gap-analysis.md))

## 3. งาน Backend

- **Port solver:** `solver.py`, `preflight.py`, `excel_parser.py` จาก POC → `backend/plugins/kru/timetable/` (ปรับ input ให้อ่านจาก DB ไม่ใช่ JSON fixture)
- **Dependency ใหม่:** `ortools>=9.11` (เพิ่มใน `requirements.txt` — deterministic optimization, เข้าข่าย ADR-0002)
- **API** (ทั้งหมดต้อง RBAC dep):
  - `POST /kru/timetable/blocks` — CRUD lesson blocks (school_admin)
  - `POST /kru/timetable/generate` — เรียก solver (school_admin) → คืน status OPTIMAL/FEASIBLE/INFEASIBLE + conflicts
  - `POST /kru/timetable/validate-move` — candidate highlighting + conflict explanation (teacher) — port จาก POC
  - `POST /kru/timetable/publish` — บันทึก entries + **trigger auto-assign** (school_admin เท่านั้น)
  - `GET /kru/timetable` — ดูตาราง (filter year/semester/classroom/teacher)
  - `GET /kru/timetable/substitutes?date&period&subject` — หาครูแทน (กำหนดเอง deterministic → LLM แนะนำเพิ่มผ่าน `services/llm/`)
  - `GET /kru/timetable/substitutes/ledger?teacher_id&year&semester` — **Ledger** สะสมชั่วโมงสอนแทนรายคน (จาก `substitute_logs` status=approved — v2.0 MVP)
  - `POST /kru/timetable/substitutes/{id}/approve` / `/reject` — school_admin อนุมัติ → นับเข้าระบบ ledger
- **Solver constraints (v2.0 MVP เพิ่ม):** `secondary_teacher_id` (co-teaching — ครู 2 คนต้องว่างพร้อมกัน) + `grade_group` (ล็อกคาบกิจกรรม ลูกเสือ/ชุมนุม/โฮมรูม ให้ทั้งช่วงชั้นว่างพร้อมกัน)
- **Auto-assign (หัวใจ):** หลัง publish → upsert `TeacherClassroomAssignment`:
  - ครูประจำชั้น = block ที่ `is_homeroom=True` หรือคาบมากสุดในห้อง → `is_primary=True`
  - ครูประจำวิชา = ทุก teacher_id + secondary_teacher_id ที่มี block ในห้อง → `is_primary=False`
  - **union กับ assignment เดิมที่ admin ตั้งเอง** (ไม่ replace — กันครูคู่/ครูพ่วง)
- วิชา/ห้องที่ไม่มีในระบบ → upsert `Classroom` + map subject_area ↔ `CurriculumStandard` (รหัส สพฐ. เช่น ค15101)

## 4. Frontend

- หน้าใหม่ `frontend/app/plugins/kru/timetable/` (grid 5×8 + drag-drop + highlight + tooltip conflict) — port จาก POC React → Next.js
- `lib/kru-api.ts` เพิ่มฟังก์ชัน timetable; types ใน `frontend/types/` (ตรง schema — AGENTS ข้อ 5)
- หน้าสรุป "ห้อง/ครูที่ auto-assign" (หลัง publish) — school_admin เห็น diff ก่อนยืนยัน

## 5. จุดเชื่อมกับระบบเดิม
- `TeacherClassroomAssignment` (มีอยู่) ← ปลายทาง auto-assign
- `Classroom`/`ClassroomSubject` (มีอยู่) ← upsert/อ้างอิง
- `services/llm/` ← แนะนำครูแทน (เท่านั้น)
- `Student` (เข้ารหัส) ← ครูที่ได้ assignment จะเห็นนักเรียนห้องนั้นอัตโนมัติ (school mode)

## 6. Acceptance Criteria
- [ ] Solver รันจากข้อมูล DB จริง ผ่าน preflight feasibility — INFEASIBLE คืนรายการ conflict ที่อ่านรู้เรื่อง
- [ ] Publish → `TeacherClassroomAssignment` ถูกสร้าง (ประจำชั้น/ประจำวิชา) + regression test ครูเห็นนักเรียนห้องนั้น
- [ ] UUID both-format ทุก query (ADR-0004) + filter `academic_year`/`semester`/`is_active`
- [ ] ทดสอบผ่าน proxy :3000 (AGENTS ข้อ 8)
- [ ] หน้า grid drag-drop + validate-move ทำงาน (E2E อย่างน้อย 1 flow)

## 7. ประมาณการ
Port solver/excel + models + API + auto-assign: ~3–4 wk · Frontend grid: ~2–3 wk (คนเดียว + AI)

## 8. ADR ที่ต้องเขียน
`ADR-0011-timetable-auto-assign.md` — แหล่งความจริงของ assignment ใน school mode, นโยบาย union กับ manual, สิทธิ์ publish เฉพาะ school_admin

---

## 9. ต่อยอด (ระยะ 2): AI NL-to-Constraint Engine (เปลี่ยนภาษาคนเป็นกฎจัดตาราง)

> ⚠️ **เพิ่มจาก blueprint 2026-10-02** — วางทับ Timetable (Phase B) · หลักการ: **AI = ตัวถอดความ (Semantic Parser) เท่านั้น, OR-Tools CP-SAT = ผู้คำนวณ 100%** — ตรง deterministic-first (ADR-0002) · ครอบ 2.0 MVP + 3.0

### 9.1 ภาพรวม Flow
```
ข้อความภาษาคน (Line/เสียง: "ครูสมชายติดเวรการเงินจันทร์เช้า")
   → AI Semantic Extraction (LLM + Strict Schema + Entity Resolution → Canonical ID)
   → Constraint JSON Payload {rules: [{type, target_id, day, periods, priority}]}
   → HITL Review (การ์ดเงื่อนไข — หัวหน้าวิชาการตรวจ/ลบ/แก้)
   → OR-Tools CP-SAT (map rule → Boolean/Integer สมการ) → ตารางไม่ชน ไม่หลอน
   → ถ้า INFEASIBLE → AI Infeasibility Explainer (MUS + แปลงเป็นไทย + เสนอทางออก)
```

### 9.2 Constraint Taxonomy (6–8 ประเภท)

| ระดับ | ประเภท | ตัวอย่าง |
|---|---|---|
| **HARD** | `teacher_unavailable` | ครูติดเวร/นิเทศ/เรียนต่อ ห้ามลงคาบนั้น |
| **HARD** | `co_teaching_sync` | ครูคู่ EP/MEP ต้องลงพร้อมกัน (secondary_teacher_id) |
| **HARD** | `grade_group_block` | ลูกเสือ/ชุมนุม ทุกห้องใน ม.1 วันพุธ คาบ 7 พร้อมกัน (grade_group) |
| **SOFT** | `environmental_preference` | พละ/เกษตรเลี่ยงแดดบ่าย, วิชาทฤษฎีเลี่ยงคาบท้าย |
| **SOFT** | `teacher_fatigue_limit` | สอนติดกันไม่เกิน 3 คาบ / วันไม่เกิน 5 คาบ |
| **SOFT** | `compact_schedule` | ลดคาบฟันหลอ (ช่องว่างในวัน) |
| (+weight 0–100 สำหรับ SOFT) | | |

### 9.3 Input UX — Hybrid 2 โหมด + ข้อจำกัดที่แสดง (เพิ่ม 2026-10-02)

**หลักการ: "แปลงเป็นคำสั่ง" ไม่ใช่ "วางก้อนไลน์ตรงๆ"** — ผู้ใช้กรอก/วางสั้นๆ → ระบบแปลงเป็นการ์ด → ผู้ใช้ตรวจ/แก้ → ยืนยัน (pattern score upload preview ที่มีอยู่แล้ว)

```
[1. ป้อน]  โหมด A: กล่องวาง/พิมพ์คำสั่ง (1 บรรทัด = 1 คำสั่ง)  ·  โหมด B: ฟอร์มตามประเภท (คำสั่งซับซ้อน)
   ▼
[2. แปลง]  AI → การ์ดรายการทันที (resolve แล้ว): "ล็อกครูสมชาย(042) จันทร์ ค1-2 HARD"
   ▼
[3. ตรวจ]  ผู้ใช้แก้/ลบ/เปิดปิดการ์ด  ← ฝ่ายวิชาการตรวจสอบข้อมูลก่อนระดับหนึ่ง
   ▼
[4. ยืนยัน] → Validation 3 ชั้น → solver
```

**ข้อจำกัดที่ต้องแสดงในหน้า UI (บังคับ):**
- **ตัวอย่างที่รองรับ** 5–6 แบบ (`ครู[ชื่อ] [วัน] คาบ[X] [ติดภารกิจ/มีประชุม]` · `วิชา[ชื่อ] เลี่ยง[เช้า/บ่าย]` · `ทั้งหมวด[ชื่อ] [วัน] คาบ[X] มีประชุม` ...)
- **สิ่งที่ไม่รองรับ:** คำสั่งคลุมเครือ ("จัดให้ยุติธรรมๆ") · การสนทนายาว/หลายคน · "ยกเลิกคำสั่งก่อนหน้า" — ต้องแก้ที่การ์ดโดยตรง
- **ข้อมูลที่ต้องครบ:** ใคร/กลุ่ม? · วัน? · คาบ/ช่วง? · HARD/SOFT (ไม่ระบุ = SOFT default)
- ขีดจำกัด: ครั้งละ ≤ 20 คำสั่ง · ปุ่ม "ดูตัวอย่าง" · ตัวนับ

**Validation 3 ชั้น (กันตันตั้งแต่ต้น):**
1. **Syntax** — Pydantic schema ถูกต้อง
2. **Semantic** — resolve เจอจริง (วัน 1–5 / คาบ 1–8 / ครู-วิชา-หมวดมีใน DB); ไม่เจอ/ชื่อซ้ำ → **การ์ดแดงให้เลือก ไม่เดา**
3. **Conflict เบื้องต้น** — การ์ดใหม่ขัดการ์ดเดิม → เตือนทันที (ดู 9.4)

**Entity Resolution Strategy (เพิ่ม 2026-10-02):**
- **ไม่ใส่รายชื่อครูทั้งหมวดลง prompt** ให้ AI map — AI ส่ง `group_ref` ตามที่ผู้ใช้พูด ("หมวดวิทย์") → **backend resolve deterministic** (glossary → department → query DB หาสมาชิก) — source of truth = DB
- Prompt มีแค่ glossary ย่อ: ชื่อกลุ่ม (หมวด/ช่วงชั้น/วิชา) + ช่วงคาบ mapping (เช้า=1–2, บ่าย=5–8) — prompt เล็ก ถูก แม่น
- ชื่อครูตรงๆ ("ครูสมชาย") → backend ค้น exact → ซ้ำ = HITL เลือก; ชื่อเล่น → alias/fuzzy (pattern `identity_factory.py`) + HITL เมื่อไม่ชัวร์
- HITL การ์ดแสดง "จะล็อกใครบ้าง" (expand แล้ว) ก่อนรันเสมอ

### 9.4 Constraint Set Management — เพิ่มต่อ + Toggle + Conflict 3 ชั้น (เพิ่ม 2026-10-02)

**หลักการ: "ชุดเงื่อนไข (Constraint Set) ผูกกับตารางชุดนั้น (year/semester) — เพิ่มต่อ (append) ไม่ทับเก่า"**

- เงื่อนไข **recurring** (เวรการเงินทุกจันทร์/ประชุมหมวดทุกศุกร์) เก็บข้ามรอบ — แต่ละรอบจัดเริ่มจากชุดเดิม → ปรับ → รัน
- **ทุกการ์ดมี toggle เปิด/ปิด (active)** — ปิด ≠ ลบ (suspend ชั่วคราว); เปรียบเทียบรอบ A/B (ปิด 2 การ์ด → รัน → เทียบ → เลือก publish)
- **publish = snapshot** เงื่อนไขที่ active ลง `timetable_publish_logs` (audit — รู้ว่าตารางนี้จัดด้วยชุดไหน — กัน "แก้เงื่อนไขทีหลังมาเถียงว่าตารางผิด")

**Conflict 3 ชั้น:**
| ชั้น | เมื่อไหร่ | ทำงาน |
|---|---|---|
| 1. เตือนตอนเพิ่ม | กดเพิ่มการ์ด | ตรวจการ์ดใหม่ vs การ์ดเดิม → แดงทันที; ผู้ใช้เลือก: แก้ / ปิดการ์ดเดิม / ยืนยันทั้งคู่ |
| 2. ตันตอนรัน | HARD×HARD ขัด → INFEASIBLE | **Explainer (MUS)** ชี้ชุดที่ชน + แนะนำ (ปลดล็อก/ปิดการ์ด/หาครูสำรอง) — มนุษย์ตัดสินใจเสมอ |
| 3. SOFT แพ้ HARD | รันปกติ | SOFT ถูกละเว้นอัตโนมัติ (แสดงหมายเหตุ "การ์ด X ถูกข้ามเพราะขัด HARD") — ไม่ตัน |

**State Model (ตารางใหม่ใน plugins/kru/models.py):**
```
timetable_constraints   — id, school_id, year, semester, type, payload(JSONB),
                          priority(HARD/SOFT), weight, active(toggle),
                          source(manual|AI), created_by, is_active(soft-delete)
timetable_draft_runs    — id, school_id, year, semester, constraints_snapshot(JSONB,
                          ก๊อปตอนรัน), status(draft|solved|published), result, created_by
timetable_publish_logs  — (มีแล้วในแผน) + constraints_snapshot ตอน publish
```

### 9.5 งาน Backend/Frontend
- **ใหม่:** `constraint_schema.py` (Pydantic — rules/taxonomy) · `nl_constraint_parser.py` (prompt + entity resolution + validation ผ่าน `services/llm/` — pattern เดียวกับ exam extraction) · `constraint_mapper.py` (JSON → CP-SAT API) · `infeasibility_explainer.py` (MUS — ใช้ assumptions/iterative relaxation + LLM แปลงไทย)
- **HITL UI:** กล่องป้อน 2 โหมด (9.3) → การ์ดกฎ (ตรวจ/ลบ/แก้/**toggle**) → หน้าสรุปชุดเงื่อนไขก่อนรัน + เปรียบเทียบรอบ A/B → ยืนยัน — pattern preview/confirm เดิม
- **Benchmark gate:** ชุดประโยคจริงจาก Line 20–30 ตัวอย่าง — precision/recall ≥ เป้า ก่อนเปิด (เหมือน Phase F)

### 9.6 ประมาณการ (ต่อจาก Phase B — คนเดียว + AI)
Schema+Taxonomy ~1 wk · NL extraction+benchmark ~2–3 wk · Input UX/การ์ด/toggle ~1–2 wk · Constraint Set + conflict validation ~1–2 wk · Constraint→CP-SAT mapping ~2–3 wk · Infeasibility Explainer ~2–4 wk (ยากสุด — ต้อง POC ก่อน, ตั้งเป้า ~80–90% ของกรณี) · **รวม ~9–15 wk**

### 9.7 ADR เพิ่ม
`ADR-0011` ขยาย (หรือแยก `ADR-NL-constraint`) — AI แปลภาษาคนเป็นกฎเท่านั้น (ห้าม AI จัดตาราง/สร้างคาบ), entity resolution: AI ส่ง group_ref → backend resolve (ไม่ map ID เอง), HITL เมื่อ match ไม่ชัวร์, Constraint Set ผูก year/semester + snapshot ตอน publish, SOFT แพ้ HARD, MUS เป็น "ตัวช่วย" ไม่ใช่คำตอบสุดท้าย
