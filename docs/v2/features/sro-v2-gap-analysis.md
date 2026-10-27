# Gap Analysis: v2.0 MVP (Close Beta) — จากความต้องการเบื้องต้น

> ⚠️ **DRAFT — ความต้องการเบื้องต้น** (จาก `sro 2.01.txt`) · **จะมีรอบ 2 เพิ่ม** หลังคุยรายละเอียดงานจริงกับโรงเรียน · สถานะ: ✅ มีแล้ว / 🟡 มีแผนเดิม / 🔴 ต้องเพิ่มใหม่ / ❓ ยังไม่สรุป (รอรอบ 2)
> **หมายเหตุชื่อเวอร์ชัน:** "2.01" = **v2.0 MVP (Close Beta)** — รุ่นแรกที่ออกก่อนทุกเวอร์ชัน ใช้งานจริงอย่างเร่งด่วน; แผน [PLAN.md](../PLAN.md) (v3.0 School Suite) = รุ่นถัดไปต่อยอด
> **หลักการวางตำแหน่งโค้ด (สอดคล้อง 2.0/3.0 — ตรวจโค้ดจริง 2026-10-02):** shared logic → `app/services/` · cross-cutting data → `app/models/` · โดเมน → `plugins/kru/` (+ `plugins/govdoc/` ใหม่) · HTTP → `app/api/v1/*`

---

## 1. สถานะจริงของโครงสร้าง (ตรวจโค้ด 2026-10-02 — refactor แล้ว)

| เรื่อง | สถานะ |
|---|---|
| Plugin framework | `plugins/base` ถูกลบ · `kru_plugin.py` → **`app/services/plugins/`** |
| Analytics | `analytics_engine.py`/`performance_tracker.py`/`report_generator.py` ถูกลบ/รวมเข้า **`app/services/`** (`score_analytics.py`, `score_extractor.py`, `ai_diagnostic.py`, `term_summary.py`) |
| Parsing | **`exam_parser_core.py`** ใหม่ (deterministic core — parsing Phase 3) + `docx_payload.py` (mammoth) |
| Branch | `mvp-beta-1.3-backup` (HEAD `a6fb23c`) |
| ⚠️ Docs ล้าสมัย | `plugins/kru/README.md` ยังอ้าง `kru_plugin.py`/`analytics_engine`/`report_generator` (ถูกลบแล้ว) — ต้องแก้ (งานรอบนี้) |

---

## 2. มิติ 1 — Smart Exam Studio & ระบบสกัดข้อสอบอัจฉริยะ

| Requirement (sro 2.01) | สถานะ | ต้องทำเพิ่ม / ตำแหน่ง |
|---|---|---|
| นำเข้า `.docx` | ✅ มี (mammoth + docx_payload) | — |
| นำเข้า `.pdf` | 🟡 มีบางส่วน (`scan-metadata` รองรับ .pdf + spatial graph) | ปรับให้ครบ flow (plugins/kru) |
| นำเข้ารูปถ่าย/OCR | 🔴 **placeholder เท่านั้น** (`document_processor.py:504-508`) | ทำ OCR จริง (Tesseract/cloud) — plugins/kru/document_processor.py |
| นำเข้า Excel/CSV (ข้อสอบ) | 🔴 ไม่มี (มีแค่คะแนน Excel) | endpoint ใหม่ — plugins/kru |
| Raw Text Paste | 🔴 ไม่มี | endpoint ใหม่รับ raw text — plugins/kru |
| Auto Bloom's Taxonomy | 🟡 มี (LLM + TaxonomyCache + HITL) | ครบพอ — อาจเพิ่มที่ ingestion |
| ระดับความยากอัตโนมัติ | 🔴 ไม่มี (มีแค่ p/r จาก Score DB) | difficulty classifier (ง่าย/ปานกลาง/ยาก) — plugins/kru |
| จับคู่ตัวชี้วัด สพฐ. | 🟡 มี (obec_indicator_code + CurriculumStandard) | — |
| Domain Skills (Vocabulary/Grammar/Reading) | 🔴 ไม่มี | เพิ่ม skill tag — plugins/kru |
| Auto Answer Key | 🟡 มีบางส่วน (LLM extract `correct_answer` + HITL flag) | เพิ่ม deterministic detect (ตัวหนา/ขีดเส้นใต้/ตารางเฉลย) |
| **Bookmarklet ยิงระบบภายนอก** | 🔴 ไม่มีเลย | ใหม่ทั้งหมด (JS bookmarklet/userscript + export payload) — frontend + API |

---

## 3. มิติ 2 — Timetable & Real-time Substitute Management

| Requirement | สถานะ | ต้องทำเพิ่ม / ตำแหน่ง |
|---|---|---|
| Solver ตารางสอน | 🟡 มีแผน (timetable.md Phase B — POC OR-Tools ผ่าน) | port เข้า plugins/kru/timetable/ |
| Co-teaching (ครูคู่ MEP/EP) | 🔴 ไม่มี (`secondary_teacher_id`) | เพิ่ม field + solver constraint — plugins/kru/models.py |
| ล็อกสิทธิ์ครูฝึกสอน | 🔴 ไม่มี | role/flag + constraint |
| Constraint Masking ตามช่วงชั้น | 🔴 ไม่มี (`grade_group`) | เพิ่ม field + solver constraint (ล็อก ลูกเสือ/ชุมนุม/โฮมรูม พร้อมกันตามช่วงชั้น) |
| Substitute Matching (deterministic) | 🟡 มีแผน (timetable.md `GET /substitutes`) | ตามแผน |
| **Substitute Workload Ledger** | 🔴 ไม่มี (`substitute_logs`) | ตารางใหม่ + ledger API (สะสมชั่วโมงรายคน) — plugins/kru |
| **AI NL-to-Constraint Engine** (เพิ่มจาก blueprint 2026-10-02 — ไม่ได้อยู่ใน sro 2.01) | 🔴 ไม่มี | AI ถอดความภาษาคน → Constraint JSON → HITL การ์ด → CP-SAT (100% deterministic) + Infeasibility Explainer · **Input UX 2 โหมด + validation 3 ชั้น + Entity Resolution (backend resolve)** · **Constraint Set (append/toggle/conflict 3 ชั้น/snapshot)** — ดู [timetable.md](timetable.md) §9 · ต่อจาก Timetable Phase B · ~9–15 wk |
| **Academic Mission Control (ปฏิทินกิจกรรม/ส่งงาน + Pacing)** (เพิ่มจาก spec 2026-10-13 — ไม่ได้อยู่ใน sro 2.01) | 🔴 ไม่มี | ปฏิทินกิจกรรม/งาน-เส้นตายจาก GovDoc (SmartDoc) ครอบทับตารางสอน (3 ชั้น non-destructive) + Rolling Horizon 7–14 วัน (ตารางปรับรายวัน คาบไม่เปลี่ยนมาก) + Deficit Ledger/make-up + Pacing/80% telemetry — ดู [academic-mission-control.md](academic-mission-control.md) · ต่อจาก Timetable + GovDoc extraction · ~7–11 wk |

---

## 4. มิติ 3 — PWA & Alert Notification Hub

| Requirement | สถานะ | ต้องทำเพิ่ม / ตำแหน่ง |
|---|---|---|
| Single URL + Adaptive Shell | 🟡 responsive มีบางส่วน | PWA shell + mobile layout — frontend |
| **PWA Web Push (VAPID/Service Worker)** | 🔴 ไม่มีเลย (ไม่มี manifest/serviceWorker) | ใหม่ทั้งหมด — frontend + notification service (`app/services/`) |
| Official Document Read Receipts | 🟡 มีแผน (official-documents/GovDoc distribution — read_receipts) | ตามแผน GovDoc |

---

## 5. มิติ 4 — Personal Duties & Teacher Projects Portal

| Requirement | สถานะ | ต้องทำเพิ่ม / ตำแหน่ง |
|---|---|---|
| **Personal Portal** (ตารางวันนี้/สอนแทน/เวร-กรรมการ) | 🔴 ไม่มีหน้า | หน้า + API รวมข้อมูล (timetable + substitute_logs + duties) — frontend + plugins/kru |
| Project & Budget Tracking | 🟡 มีแผน (teacher-projects.md Phase D — teacher_projects/project_expenses + summary) | ตามแผน |

---

## 6. มิติ 5 — GovDoc Engine & BYOT ⚠️ (ออกแบบเสร็จแล้ว — สรุปในเล่มเดียว)

> รายละเอียดเต็ม: [govdoc-engine.md](govdoc-engine.md) (§4.3 BYOT) · [teacher-reports.md](teacher-reports.md) (§5/§7) — งานออกแบบเสร็จ, เหลือ implement

**BYOT (Bring Your Own Template — ADR-0015) สรุป:**
- **Engine:** `docxtpl` (Jinja2 — `jinja2==3.1.6`+`python-docx==1.2.0` มีแล้ว, เพิ่มแค่ docxtpl <1MB) — คง layout ต้นฉบับ 100%, ไม่ทำ WYSIWYG จัดหน้าเว็บ
- **Lifecycle:** Word (จัดหน้า+แปะแท็ก `{{ }}`/`{% for %}`) → Upload + Tag Validation → Dry-Run (mock data, PDPA ปลอดภัย) → Approve & Publish
- **ตำแหน่ง:** `document_templates` → **core `app/models/`** (shared) · engine → **`app/services/template_engine/`** · endpoints → `plugins/govdoc/` + `app/api/v1/govdoc/` · security: Jinja2 sandbox
- **Thai Localization:** พ.ศ.↔ค.ศ. parser + "บาทถ้วน" — ยังไม่มี (plugins/govdoc/thai_locale.py)
- **Centralized Document Archive:** `school_documents` + status draft→signed→archived + signed PDF — ออกแบบแล้ว

---

## 7. มิติ 6 — Teacher Reports & Multi-Agent AI Teaching Assistant ⚠️ (ออกแบบเสร็จแล้ว)

> รายละเอียดเต็ม: [teacher-reports.md](teacher-reports.md) · [ai-teaching-assistant.md](ai-teaching-assistant.md)

| Requirement | สถานะ | หมายเหตุ |
|---|---|---|
| Grade Mapper & ปพ.5 อัตโนมัติ | 🟡 ออกแบบแล้ว (teacher-reports §4/§6 — grade_mappings + Layer 0→1→2) | ต้อง implement ตามลำดับ core ก่อน |
| AI Classroom Diagnostic (รายงานผู้ปกครอง) | 🟡 มีตัวเลขแล้ว (ai-diagnostic + term_summary) + ออกแบบ template | render ผ่าน BYOT |
| Multi-Agent Debate & Hand-off (สื่อ→โครงงาน→คศ.4) | 🟡 ออกแบบแล้ว (ai-teaching-assistant.md — agent_core ต้อง wiring ใหม่) | Phase F |
| CAR บทที่ 4 + วPA จาก Score DB | 🟡 ตัวเลขมี (score_analytics/hake-gain) + ออกแบบแล้ว | ไม่มี field กรอกเอง |

---

## 8. RBAC & Database Schema Enhancements (จาก sro 2.01 §1)

| Requirement | สถานะปัจจุบัน | ต้องทำเพิ่ม / ตำแหน่ง |
|---|---|---|
| `role` enum: teacher/mep_head/academic_head/school_admin/director | 🔴 มีแค่ admin/school_admin/teacher/viewer (`app/models/user.py:82`) | migration + `app/api/dependencies/rbac.py` + UI |
| `department` (กลุ่มสาระฯ) | 🟡 มีที่ `Teacher.department` (`plugins/kru/models.py:137`) | (users อาจเพิ่มได้) |
| `program_type` (regular/mep/ep) | 🔴 ไม่มี | เพิ่ม field + scope logic (หัวหน้า MEP จำกัดขอบเขต) |
| `timetable_lesson_blocks.secondary_teacher_id` | 🔴 ไม่มี | เพิ่ม (co-teaching) — plugins/kru |
| `timetable_lesson_blocks.grade_group` | 🔴 ไม่มี | เพิ่ม (ป.ต้น/ป.ปลาย/ม.ต้น/ม.ปลาย) |
| `substitute_logs` (id, school_id, original/substitute_teacher_id, timetable_entry_id, date, period, reason, status, approved_by) | 🔴 ไม่มี | ตารางใหม่ — plugins/kru |

---

## 9. Dashboards 4 ระดับ (จาก sro 2.01 §2)

| ระดับ | สถานะ | ต้องทำ |
|---|---|---|
| ครู (Teacher View) | 🟡 มี workspace บางส่วน | Personal Portal + PWA |
| หัวหน้าวิชาการ MEP | 🔴 ไม่มี | co-teaching ตรวจ, substitute MEP, skill ผลสัมฤทธิ์, งบ MEP |
| หัวหน้าวิชาการโรงเรียน | 🔴 ไม่มี | รัน solver/เผยแพร่, substitute heatmap, curriculum coverage, red-zone, อนุมัติรายงาน |
| ผู้อำนวยการ (Executive View) | 🔴 ไม่มี | read-only คะแนน, KPI บริหาร, เบิกจ่ายงบ, Pending Approvals Hub |

---

## 10. Infra & Execution Checklist (จาก sro 2.01 §4)

| ข้อ | สถานะ | หมายเหตุ |
|---|---|---|
| VPS 2vCPU/4GB + Docker Compose | ✅ มี compose ครบ (PG15/Redis/backend/frontend/nginx/backup) | ดู `docs/VPS_DEPLOY_RUNBOOK.md` + `docs/DEPLOY_DB_RUNBOOK.md` (ใน KRU_MVP_CLOSE_BETA) |
| PostgreSQL / Redis | ✅ มี | — |
| **Celery** | ❌ ใช้ **APScheduler** (`app/scheduler.py` — curriculum sync รายสัปดาห์) | ❓ **ตัดสินใจรอบ 2:** เพิ่ม Celery (worker + beat) หรือ APScheduler ต่อ (งาน async น้อย) |
| นำเข้าแม่แบบ .docx เดิม (BYOT tags) | 🔴 ยังไม่มี | งานแรกของ BYOT — เก็บเป็น system defaults |
| seed admin | ✅ มี (scripts/seed-admin.sh) | — |

---

## 11. สรุป + ลำดับแนะนำ

**🔴 ต้องทำเพิ่ม (ไม่มีเลย) — แยกตามความเร่งด่วน:**

| ลำดับ | งาน | ฟีเจอร์ที่เปิดใช้ได้ |
|---|---|---|
| 1 | **RBAC v2** (roles/department/program_type) + substitute_logs + grade_group + secondary_teacher_id (migration) | รากของทุก dashboard + MEP |
| 2 | **BYOT Layer 0 core** (document_templates + template_engine + lifecycle) | แม่แบบ/ปพ.5/เอกสารราชการ |
| 3 | **Teacher Reports Layer 1** (GradeMapper + render ปพ.5/ผู้ปกครอง/CAR) | ใช้งานจริงทันที (score DB พร้อม) |
| 4 | **Timetable Phase B** + co-teaching + substitute ledger | ตารางสอน + ภาระงาน |
| 5 | **Smart Exam Multi-Format** (OCR/Excel/paste + difficulty/domain skill) | ลดงานกรอกข้อสอบ |
| 6 | **PWA & Push** + Personal Portal | มือถือ + แจ้งเตือน |
| 7 | **Bookmarklet** (ยิงระบบเทศบาล) | ❓ รอรอบ 2 — ขึ้นกับโรงเรียนใช้จริงไหม |
| 8 | **Celery decision** | ❓ รอรอบ 2 |

**❓ รอรอบ 2 ยืนยัน (หลังคุยรายละเอียดจริง):** ขอบเขต OCR (Tesseract vs cloud), Bookmarklet จำเป็นไหม/ระบบเทศบาลไหน, Celery vs APScheduler, dashboards MEP/Head/Director ลำดับความสำคัญ, difficulty auto-tag เกณฑ์

**ความเสี่ยง:** requirement ยังไม่ final → กัน scope บานด้วยรอบ 2 (ยืนยันเป็นชุดก่อน implement); docs/v2 เดิม (v3.0) ยังเป็นแผนต่อยอด v2.1+ ไม่ทิ้ง

---

*สร้าง: 2026-10-02 · DRAFT — จาก sro 2.01.txt (ความต้องการเบื้องต้น) · อ้างอิงโค้ดจริง (branch mvp-beta-1.3-backup, HEAD a6fb23c) · รอรอบ 2 ยืนยัน requirement ก่อน implement*
