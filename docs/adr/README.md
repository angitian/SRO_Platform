# Architecture Decision Records (ADR) — SRO App V2

> บันทึกการตัดสินใจทางสถาปัตยกรรม/การออกแบบ **พร้อมเหตุผล** — เพื่อไม่ให้ลืมว่าทำไมโค้ดถึงเป็นแบบนี้
> อ่านก่อน: อยากรู้ว่าทำไมระบบ X ถึงออกแบบแบบนี้ → เปิด ADR ที่เกี่ยวข้อง → แล้วค่อยอ่านโค้ด

## วิธีใช้งาน

- **ค้นหา:** `ADR-0001` ถึง `ADR-0010` เรียงตามเวลา สรุปล่าสุดอยู่ท้ายตาราง
- **เขียน ADR ใหม่:** เมื่อตัดสินใจเรื่องที่กระทบโครงสร้าง/สัญญา/ข้อมูล (เช่น เปลี่ยน schema, เพิ่ม provider, เปลี่ยน flow) — คัดลอก template ด้านล่าง เขียนใน PR/commit เดียวกับโค้ด
- **หลักการ:** สั้น (≤60 บรรทัด), อิงโค้ดจริง (มี path), เขียน "ทำไม" ไม่ใช่แค่ "ทำอะไร"

## สารบัญ ADR

| # | เรื่อง | สถานะ | วันที่ |
|---|---|---|---|
| [ADR-0001](ADR-0001-plugin-architecture.md) | สถาปัตยกรรม Plugin (base framework + kru domain) | Accepted | 2026-09-02 |
| [ADR-0002](ADR-0002-deterministic-first-extraction.md) | Extraction แบบ Deterministic-first (LLM เป็นตัวสำรอง) | Accepted | 2026-09-02 |
| [ADR-0003](ADR-0003-zero-knowledge-student-data.md) | Zero-knowledge ข้อมูลนักเรียน (PDPA) | Accepted | 2026-09-02 |
| [ADR-0004](ADR-0004-uuid-both-format.md) | Query UUID แบบ both-format (SQLite 32 vs PG 36 chars) | Accepted | 2026-09-02 |
| [ADR-0005](ADR-0005-alembic-only-migrations.md) | Alembic เป็นทางเดียวสำหรับ schema change | Accepted | 2026-09-02 |
| [ADR-0006](ADR-0006-test-through-proxy.md) | ทดสอบ API ผ่าน proxy :3000 ไม่ใช่ :8000 | Accepted | 2026-09-02 |
| [ADR-0007](ADR-0007-docx-parser-mammoth.md) | DOCX parser = Mammoth + BeautifulSoup | Accepted | 2026-09-02 |
| [ADR-0008](ADR-0008-llm-multi-provider.md) | LLM แบบ multi-provider ผ่าน factory ชั้นเดียว | Accepted | 2026-09-02 |
| [ADR-0009](ADR-0009-rbac-rls-school-mode.md) | RBAC + RLS แบบ school-mode | Accepted | 2026-09-02 |
| [ADR-0010](ADR-0010-soft-delete-scope-isolation.md) | Soft-delete ต้องมี scope isolation (document_id เสมอ) | Accepted | 2026-09-02 |
| [ADR-0011](ADR-0011-timetable-auto-assign.md) | Timetable auto-assign (union กับ manual) + N-ครู activity blocks (class_teachers) | Accepted | 2026-10-13 |
| [ADR-0017](ADR-0017-academic-mission-control.md) | Mission Control: 3 ชั้น non-destructive + rolling horizon idempotent + pacing = telemetry | Accepted | 2026-10-13 |
| [ADR-0018](ADR-0018-govdoc-placement.md) | GovDoc placement `plugins/govdoc/` + SmartDoc connector dedupe (smartdoc_id) | Accepted | 2026-10-13 |
| [ADR-0019](ADR-0019-ux-v2-shell-app-mode.md) | UX/UI v2 shell: App Mode (SCHOOL/STANDALONE) frontend-only + sidebar 4 กลุ่ม + enrichment daily endpoint | Accepted | 2026-10-14 |
| [ADR-0020](ADR-0020-staff-assignments.md) | Staff Directory & Term Assignments: dual-layer (roster + term snapshot) 3 ตารางใหม่ + clone-term + deterministic matching | Accepted | 2026-10-14 |
| [ADR-0022](ADR-0022-timetable-studio.md) | Timetable Studio: full-screen workspace + variant days (master-safe) + solver constraints จาก SRO_Timetable/logic.md (rooms/PE แดด/กระจายวิชา/cognitive load) | Accepted | 2026-10-15 |
| [ADR-0021](ADR-0021-feature-permission-registry.md) | Feature Permission Registry: global + per-school override, require_feature dependency, FE gate data-driven (tab 4 rbac-management) | Accepted | 2026-10-14 |
| [ADR-0023](ADR-0023-timetable-public-share.md) | Timetable public share links: no-login viewer `/s/{token}` + QR/PDF, token สุ่ม, ไม่เปิดชื่อนักเรียน (PDPA) | Accepted | 2026-10-16 |
| [ADR-0025](ADR-0025-admin-school-switcher.md) | Admin school switcher `?school_id=`: super admin จัดการหลายโรงเรียนโดยไม่ผูก Teacher profile (non-admin ignore เสมอ) | Accepted | 2026-10-20 |

> หมายเหตุ: ADR-0001–0010 เป็นการ **backfill** จากหลักฐานที่มีอยู่ (git log, docs/FINAL_REPORT.md, .agents/AGENTS.md, โค้ด) — วันที่ในตารางคือวันที่บันทึก ไม่ใช่วันที่ตัดสินใจจริง (ส่วนใหญ่เกิดขึ้นระหว่าง พ.ค.–ส.ค. 2026)

---

## Template สำหรับ ADR ใหม่

```markdown
# ADR-00XX: <ชื่อเรื่องสั้น>

- สถานะ: Proposed | Accepted | Superseded by ADR-00XX
- วันที่: YYYY-MM-DD

## บริบท (Context)
ทำไมต้องตัดสินใจนี้ — ปัญหาที่เจอจริง, ข้อจำกัด, เหตุการณ์ที่นำไปสู่

## การตัดสินใจ (Decision)
เลือกอะไร, รูปแบบ/ไฟล์ที่เกี่ยวข้อง (path จริง)

## ผลที่ตามมา (Consequences)
- ดี: ...
- เสี่ยง/ข้อเสีย: ...
- ต้องจำ: ... (ใส่กติกาลง AGENTS.md ด้วยถ้าเป็นกฎ)

## ทางเลือกที่ปฏิเสธ (Alternatives)
- ทางเลือก A: ทำไมไม่เลือก
- ทางเลือก B: ทำไมไม่เลือก
```
