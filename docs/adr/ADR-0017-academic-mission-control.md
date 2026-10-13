# ADR-0017: Academic Mission Control — 3-layer non-destructive + idempotent rolling horizon

- สถานะ: Accepted
- วันที่: 2026-10-13
- เกี่ยวข้อง: docs/v2/features/academic-mission-control.md, PLAN_V2_MVP_BUILD.md M10

## บริบท (Context)

ตารางสอน static เสื่อมสภาพเร็วจากเหตุการณ์จริง (วันหยุด/กีฬาสี/ไหว้ครู/ภารกิจราชการ)
— ต้องมีระบบปรับตารางรายวันโดย **ไม่แก้ master baseline** และไม่ re-solve ทั้งโรงเรียน
รวมถึงติดตามความก้าวหน้าหลักสูตร (80% hours compliance)

## การตัดสินใจ (Decision)

1. **3 ชั้น non-destructive:**
   - Layer 1 = `timetable_entries` (frozen master จาก CP-SAT) — **ห้าม rolling horizon แก้**
   - Layer 2 = `academic_calendar_events` → overlay → `daily_schedule_instances` + `lost_teaching_periods` (deficit ledger)
   - Layer 3 = `teacher_action_tasks` (จาก SmartDoc/GovDoc หรือ manual)
2. **Rolling horizon ต้อง IDEMPOTENT (engineering checkpoint #2):**
   - materialize แบบ missing-only (เฉพาะวันที่/คาบ/ห้องที่ยังไม่มี)
   - รันซ้ำ **ห้าม overwrite** เรคอร์ดที่สถานะ ≠ `SCHEDULED` (SUBSTITUTED/CANCELLED/COMPLETED)
     หรือ `attendance_checked=true` — อัปเดตทับได้เฉพาะ `SCHEDULED`
3. **Make-up matching = deterministic (Common Free Windows — ครู + ห้องว่างพร้อมกัน)**
   — LLM แค่แนะนำเพิ่มผ่าน `services/llm/` (ADR-0002)
4. **Pacing/80% = telemetry ไม่ใช่ enforcement** — ระบบ flag + แจ้งเตือน ฝ่ายวิชาการตัดสินใจ
5. **Worker ใช้ APScheduler (ต่อ `app/scheduler.py` — nightly 02:00)** — Celery ยัง ❓
6. **SmartDoc connector อ่าน `school_documents.extracted_data`** — ไม่สร้าง pipeline สกัดซ้ำ;
   dedupe ด้วย `event_metadata.smartdoc_id` + `source_smartdoc_id`

## เหตุผล (Why)

- Baseline ที่ไม่ถูกแตะ = ครู/นักเรียนเห็นตารางคงที่ ตรวจย้อนหลังได้ (audit)
- Idempotency กัน nightly job ทับการแก้ไขด้วยมือ (ลงคาบแทน/ยกเลิก/เช็คชื่อ) — bug class
  ที่พบบ่อยที่สุดในระบบแบบนี้
- Telemetry-first กันระบบ "บังคับ" ครูโดยไม่ตั้งใจ (ฝ่ายวิชาการต้องเป็นคนตัดสิน)

## ทางเลือกที่พิจารณา (Alternatives)

- Re-solve ทั้งโรงเรียนเมื่อมี event — แพง + ตารางเปลี่ยนทั้งโรงเรียน (ถูกปฏิเสธ)
- Replace instances ทุกคืนจาก master — ทำ manual override หาย (ถูกปฏิเสธ — checkpoint #2)
- Celery worker — ยังไม่จำเป็น (โหลดคืนเดียว 2 งาน) ไว้ตัดสินใจเมื่อมีงานหนักจริง

## ผลกระทบ (Consequences)

- `daily_schedule_instances` UNIQUE(date, slot, class) + `operational_status` เป็นกลไกกันชน
- Overlay ที่รันซ้ำไม่ double-count (dedupe ledger ต่อ slot)
- ไฟล์: `plugins/kru/mission_control/*`, `backend/workers/mission_control/workers.py`,
  `app/scheduler.py`, `app/api/v1/kru/calendar.py`
