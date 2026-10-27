# v3.0 — School Suite: แผนแม่ (Master Plan)

> **โฟลเดอร์ `docs/v2/` = ศูนย์กลางแผนเวอร์ชันถัดไป** (ธีม: **v3.0 — School Suite**)
> เหตุผลแยกเวอร์ชันใหญ่: ฟีเจอร์ใหม่ (ตารางสอน/เอกสารคำสั่ง/โครงการ) จะแยกเป็น **KRU Suite** app อิสระ (free/paid) ที่อัปเกรดต่อระบบหลักได้ — เปลี่ยนโมเดลการใช้งานจาก "platform เดียว" เป็น "1 codebase, 2 modes"
> รายละเอียด: [README.md](README.md) (ดัชนี+สถานะ) · [CHECKLIST.md](CHECKLIST.md) (กลุ่ม 3 กติกา) · [features/](features/) (แผนฟีเจอร์ย่อย)
>
> ⚠️ **v2.0 MVP (Close Beta) — ทำก่อนแผนนี้:** จาก user requirements เบื้องต้น ([sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) — DRAFT มีรอบ 2 เพิ่มทีหลัง) — RBAC v2 (roles/program_type) + substitute_logs/grade_group/co-teaching + Smart Exam Multi-Format (OCR/Excel/paste) + PWA & Push + Personal Portal — **วางตำแหน่งโค้ดตามหลัก 3 ชั้น** (shared→`app/services/`, data→`app/models/`, โดเมน→`plugins/kru/`+`plugins/govdoc/`) ให้ v3.0 ต่อยอดได้ทันที · **เริ่มสร้าง: [PLAN_V2_MVP_BUILD.md](PLAN_V2_MVP_BUILD.md)** (Milestone M0–M11 + Timeline)

---

## 1. Baseline (สิ่งที่มีแล้ว ณ 2026-09)

| ส่วน | สถานะ |
|---|---|
| School mode + RBAC (roles, RLS, `TeacherClassroomAssignment`, `Classroom`) | ✅ implement แล้ว — `app/api/dependencies/rbac.py` |
| Plugin framework (ADR-0001) — `plugins/base` + `plugins/kru` | ✅ |
| ตาราง/โมเดล Kru: Teacher, Classroom, ClassroomSubject, Student (เข้ารหัส), ExamBatch, LLMUsageLog | ✅ |
| POC ตารางสอน (solver OR-Tools + excel parser + grid UI) — repo `angitian/SRO_Timetable` | ✅ POC ผ่านทดสอบ (OPTIMAL, <0.7s, 0 violation) — ยังไม่เชื่อมระบบหลัก |
| โค้ดรวม ~150K บรรทัด, 185 endpoints, 44 tables | ✅ |

---

## 2. กลุ่ม 1 — ของที่มีแล้วต่อยอด (Extend)

| ของเดิม (ไฟล์) | ต่อยอดเป็น |
|---|---|
| RBAC/school mode (`rbac.py`, `TeacherClassroomAssignment`, `Classroom`) | **Auto-assign ครู→ห้องจากตารางสอน** (ประจำชั้น `is_primary=True`, ประจำวิชา `is_primary=False`) |
| Plugin framework (ADR-0001) | รองรับ **suite dual-mode** (standalone/platform) |
| `DocumentAsset` + download endpoint (`_assessment_items.py:621` FileResponse + path guard) | ระบบ **เอกสารคำสั่ง** + download (เพิ่ม signed token) |
| LLM layer (`app/services/llm/`, ADR-0008) | **แนะนำครูแทน** (deterministic-first ตาม ADR-0002) |
| `frontend/lib/realtime/notification-system.ts` + `websocket.ts` | backend **notifications** (table + push) |
| `Classroom`/`Student` + `BulkStudentCreate` | ตารางสอนผูกห้อง → ครูเห็นนักเรียนอัตโนมัติใน school mode |
| POC solver/excel_parser/grid/validate-move | **port เข้า `plugins/kru/timetable/`** |
| `core_system/agent_core` + `/api/v1/debate/*` (multi-agent 7 บทบาท) | ⚠️ **ใช้ได้แค่โครงสร้าง (library)** — API/service เป็น stub, core ไม่เรียก LLM → **AI Teaching Assistant = สร้าง wiring ใหม่** (ดู features/ai-teaching-assistant.md §2) |
| i18n/a11y/admin pages/sidebar | **shell ของ standalone suite** |
| `frontend-mockup/board_v2.html` (Kanban board + AI debate cards) | **UX/UI v2** — Board layout (ดู features/ux-ui-v2.md) |

---

## 3. กลุ่ม 2 — ของที่ต้องสร้างใหม่ (Build)

| ฟีเจอร์ | แผน | สรุป |
|---|---|---|
| **ตารางสอน** | [features/timetable.md](features/timetable.md) | models (lesson_blocks, entries, publish_logs) + port solver/preflight/excel_parser + API `/kru/timetable/*` + publish + auto-assign + frontend grid + substitute matching |
| **เอกสารคำสั่ง** | [features/official-documents.md](features/official-documents.md) | models (documents, tags, read_receipts) + file + signed download + แจ้งเตือน + เชื่อมตารางสอน |
| **โครงการครู/งบ** | [features/teacher-projects.md](features/teacher-projects.md) | models (teacher_projects) + approval workflow (teacher → school_admin) |
| **KRU Suite dual-mode** | [features/suite-dual-mode.md](features/suite-dual-mode.md) | `APP_MODE` (standalone/platform), `SuiteContext`, entitlements (free/paid/package), portability (export/import bundle) |
| **AI Teaching Assistant** | [features/ai-teaching-assistant.md](features/ai-teaching-assistant.md) | multi-agent 3 งานไหลต่อกัน (สื่อ→โครงงาน→คศ.4) — **โมเดล "ตัดจบทีละงาน + ส่งข้อมูลตั้งต้น (handoff)"**, master plan ของเทอมเป็นตัวตั้ง, คศ.4 ผลจาก score DB — ⚠️ **agent_core ยังไม่ต่อใช้งาน (API/service เป็น stub)** → wiring + DRAFT_PROFILES + benchmark gate |
| **UX/UI v2 (Page Architecture + Board)** | [features/ux-ui-v2.md](features/ux-ui-v2.md) | **UX Master Spec:** หลักการ 6 ข้อ + Role landing + Page Inventory ~18 หน้า + Workflows 6 เส้น + **Domain-Page Separation** (แยกหน้าโดเมน แผน/ข้อสอบ/ผลสอบ/ผลการเรียนรู้ — ข้อมูลเดียว shared DB; ห้ามต่อยอด workspace 2,679 บรรทัด) + **Migration Path 3 เฟส** (หน้าแรก role-based + ระบบเดิม demote ไม่ลบทันที — dual-path) + Board จาก board_v2.html — ~9–10 wk |
| **GovDoc Engine (สกัด/แปลงเอกสารราชการ)** | [features/govdoc-engine.md](features/govdoc-engine.md) | models (`document_templates`/`school_documents`/`teacher_duties`) + 3 engines (extraction anchors/thai locale/template hydration) + Web Smart Doc (Tiptap) + free tier (ไม่ auth) + สารบรรณ/ออกเลข + signed PDF + cross-app duties→timetable→วPA — **superset ของ official-documents (Phase C)** |
| **เอกสารรายงานของครู** | [features/teacher-reports.md](features/teacher-reports.md) | Report Service (scope resolver + section builder + grade mapper) ทับ analytics เดิม + models (`grade_mappings`/`report_documents` — reuse `document_templates` ของ GovDoc) + เอกสาร 3 กลุ่ม: **A** ปพ.1/ปพ.5/รายงานผู้ปกครอง (เกรด deterministic ต่อโรงเรียน), **B** pack รายงานวิเคราะห์ (export docx/pdf/xlsx), **C** เอกสารราชการ/วPA/คศ.4 (ต่อ GovDoc Phase I + วPA Phase F) |
| **งานใหม่แฝง (infra)** | ใน features/ | backend notifications, signed download token, suite auth |
| --- **v2.0 MVP (ทำก่อน — จาก sro 2.01 เบื้องต้น)** --- | | |
| **RBAC v2** | [sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) §8 | roles ใหม่ (`mep_head`/`academic_head`/`director`) + `department` + `program_type` (regular/mep/ep) — migration + rbac.py + UI |
| **Timetable v2 (co-teaching + substitute ledger)** | [timetable.md](features/timetable.md) §2–3 | `secondary_teacher_id` (MEP/EP ครูคู่) + `grade_group` (constraint masking) + `substitute_logs` + Ledger API |
| **AI NL-to-Constraint Engine** | [timetable.md](features/timetable.md) §9 | เปลี่ยนภาษาคนเป็นกฎจัดตาราง — AI แค่ถอดความ (LLM→Strict JSON) → HITL การ์ด → OR-Tools CP-SAT คำนวณ 100% · taxonomy 6–8 กฎ (HARD/SOFT) · Input UX 2 โหมด + validation 3 ชั้น + Entity Resolution (backend resolve ไม่ให้ AI map) · Constraint Set (append/toggle/conflict 3 ชั้น/snapshot publish) · Infeasibility Explainer (MUS+LLM) · ต่อจาก Timetable Phase B — ประมาณการ ~9–15 wk |
| **Academic Mission Control (ปฏิทินกิจกรรม/ส่งงาน + Pacing)** | [features/academic-mission-control.md](features/academic-mission-control.md) | 3 ชั้น non-destructive: ปฏิทินกิจกรรม (Layer 2) + งาน/เส้นตายจาก GovDoc/SmartDoc (Layer 3) ครอบทับตารางสอน (Layer 1 master ไม่แก้) · Rolling Horizon 7–14 วัน (APScheduler nightly — ตารางปรับรายวันตามกิจกรรม คาบไม่เปลี่ยนมาก) · Deficit Ledger + make-up 1-click (Common Free Windows deterministic) · Pacing/80% telemetry (จาก ปพ.5 entries — เตือนไม่บังคับ) — 5 ตารางใหม่ + 3 workers + Teacher Cockpit/Director Mission Control — **~7–11 wk** (ต่อจาก Timetable + GovDoc extraction) |
| **Smart Exam Multi-Format** | [sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) §2 | OCR รูปถ่าย (ตอนนี้ placeholder) + นำเข้าข้อสอบ Excel/CSV/raw paste + difficulty auto-tag + domain skills + Bookmarklet (❓รอรอบ 2) |
| **PWA & Push + Personal Portal** | [sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) §4–5 | Service Worker/VAPID push (ไม่มีเลย) + หน้า portal (ตารางวันนี้/สอนแทน/เวร/โครงการ) + dashboards MEP/Head/Director |
| **งานใหม่แฝง (infra v2.0)** | ใน features/ | Celery decision (ปัจจุบันใช้ APScheduler) — ❓รอรอบ 2 |

### ของค้างจากแผนเดิม (ย้ายมาอยู่ `plans/` — ต้องปิดให้จบใน v3.0)

| แผนเดิม | สถานะ | เหลืออะไร |
|---|---|---|
| `plans/STUDENT_ANONYMIZATION_PDPA_PLAN.md` | บางส่วน | ตรวจสอบรายการค้าง (key migration, consent flow ครบ, retention) |
| `plans/CURRICULUM_STANDARDS_IMPORT_PIPELINE.md` | ส่วนใหญ่เสร็จ | เหลืองานปลายทาง (sync/verification) |
| `plans/ANALYTICS_DASHBOARD_V2_PLAN.md` | บางส่วน | dashboard v2 ที่เหลือ (executive view) |
| `plans/COMPREHENSIVE_IMPLEMENTATION_PLAN.md` | อ้างอิง | RBAC เสร็จแล้ว — ใช้อ่านลำดับ/สถาปัตยกรรม |
| `plans/RBAC_SCHOOL_MODE_PLAN.md` | ✅ เสร็จ | ใช้อ้างอิงเท่านั้น |
| `plans/KRU_FRONTEND_MOCKUP_ADAPTATION_PLAN.md`, `frontend-backend-connection-plan.md`, `KRU_IMPLEMENTATION_PLAN.md` | ✅ เสร็จ | ใช้อ้างอิงเท่านั้น |

---

## 4. กลุ่ม 3 — กติกาที่ต้องผ่านทุกจุด (Rules)

**รายละเอียดเต็มใน [CHECKLIST.md](CHECKLIST.md)** — สรุป:

- **AGENTS.md ข้อ 1–13** — schema audit, single Teacher rule, zero-knowledge student, soft-delete scope, API contract, Alembic-only, no trailing slash, test ผ่าน proxy, UUID both-format, docs maintenance
- **ADR 0001–0010** (มีแล้ว) + **ADR ใหม่ที่ต้องเขียนใน v3.0**: `ADR-0011` ตารางสอน+auto-assign, `ADR-0012` suite dual-mode, `ADR-0013` เอกสารคำสั่ง
- **CODING_CONVENTIONS** — ไฟล์ ≤600 บรรทัด, docstring มี "Why", layer rules
- **ทุก endpoint ใหม่ต้องมี RBAC dependency** (`require_school_access` / `require_classroom_access` / `get_current_teacher`)
- **PDPA** — ห้าม student data ในโหมด standalone, ห้าม plaintext ชื่อ, download ต้อง audit, signed token
- **Deterministic-first** — solver/auto-assign เป็นกฎชัดเจน; LLM แค่แนะนำ (ผ่าน `services/llm/`)
- **Testing** — regression UUID both-format, รันผ่าน proxy :3000, ครอบ cross-DB (SQLite/PG)

---

## 5. เฟส (Phases) v3.0

| Phase | เนื้อหา | ขึ้นกับ | หมายเหตุ |
|---|---|---|---|
| **A. Suite Foundation** | mode layer (`APP_MODE`), `SuiteContext`, entitlements, suite auth, skeleton API | — | รากของ dual-mode ทั้งหมด |
| **B. Timetable** | port solver/preflight/excel_parser → models → API → frontend grid → publish + auto-assign | A | ฟีเจอร์แรก (ต่อยอดจาก POC) · **ต่อยอด (ระยะ 2): AI NL-to-Constraint Engine** (§9 — Input UX/validation + Constraint Set + Explainer MUS) ~9–15 wk · **Mission Control** (ปฏิทิน/rolling horizon/pacing — ดู academic-mission-control.md) ~7–11 wk |
| **C. Official Documents** | models + file + signed download + notifications + substitute matching | B (substitute ใช้ timetable) | ⚠️ **ถูก GovDoc (Phase I) supersede** — C เหลือ distribution module (tags/read_receipts/download_tokens/substitutes) ผูกกับ `school_documents` |
| **D. Teacher Projects** | models + approval workflow | A | |
| **E. Portability + Deploy** | export/import bundle, standalone deployment, upgrade path | B–D | เปิดขาย suite ได้ |
| **F. AI Teaching Assistant** | wiring → master plan + obec_allocator → ร่างแผน (batch/ทีละแผน) → สื่อ/โครงงาน (handoff) → คศ.4 (score DB) | A (ใช้ agent_core + LLM + OBEC ที่มี) | งานสร้างรายได้หลัก B2C; ดู features/ai-teaching-assistant.md |
| **G. UX/UI v2 (Board)** | port board_v2.html: board layout + drag-drop + AI debate cards | หลัง B/C (ข้อมูลจริงพร้อม) | ต้องผ่าน ux-review ก่อน |
| **H. ปิดของค้างแผนเดิม** | PDPA/curriculum/analytics ที่เหลือ | ขนาน A–G | ดู §3 ตารางค้าง |
| **I. GovDoc Engine** | สกัด/แปลงเอกสารราชการไทย (round-trip .docx↔JSON↔Web Smart Doc) + สารบรรณ/ออกเลข + signed PDF + teacher_duties → timetable/วPA — ดู [features/govdoc-engine.md](features/govdoc-engine.md) | A (dual-mode), E (deploy); **supersede C** (official-documents กลายเป็น distribution sub-module); ผูก B/F | ฟีเจอร์ใหม่ — ใช้โครงสร้างเดียวกัน แยก app ได้แค่ url/UI (free tier ไม่ auth + Enterprise) |
| **J. เอกสารรายงานของครู** | Report Service (scope resolver + section builder + grade mapper) + grade_mappings/report_documents + เอกสาร 3 กลุ่ม (ปพ.1/รายงานผู้ปกครอง, pack วิเคราะห์, ราชการ/วPA/คศ.4) — ดู [features/teacher-reports.md](features/teacher-reports.md) | I (reuse document_templates/hydration), F (วPA/คศ.4), A/E (dual-mode) | ต่อยอด analytics เดิม (score DB + exporters) — ไม่สร้าง GovDoc/วPA ซ้ำ |
| **MVP. v2.0 MVP (Close Beta)** | ชุดงานจาก user requirements เบื้องต้น — RBAC v2 + Timetable v2 (co-teaching/ledger) + Smart Exam Multi-Format + PWA/Push/Personal Portal + BYOT Layer 0 (ทำ core ก่อน) — ดู [sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) | **ทำก่อน A–J** (เร่งด่วนใช้งานจริง); placement ตามหลัก 3 ชั้นให้ A–J ต่อยอดได้ | ⚠️ **DRAFT — มีรอบ 2 ยืนยัน requirement หลังคุยงานจริง**; Celery/Bookmarklet/OCR scope ❓รอรอบ 2 |

**Milestones:** A เสร็จ = รัน standalone skeleton ได้ · B เสร็จ = auto-assign ครู→ห้องทำงาน · C เสร็จ = เอกสารแจ้งเตือน+หาครูแทน (distribution module ของ GovDoc) · D เสร็จ = ครบ 3 ฟีเจอร์ · E เสร็จ = suite แยก deploy + upgrade ต่อระบบหลักได้ · F เสร็จ = master plan + ร่างแผนผ่าน HITL + handoff ระหว่างงาน + คศ.4 ผลจาก DB · G เสร็จ = board ใช้กับข้อมูลจริง · **I เสร็จ = round-trip .docx↔JSON↔.docx + สารบรรณ archive ทำงาน + duties ไหลเข้า timetable** · **J เสร็จ = ปพ.1 เกรดตรงเกณฑ์ + pack วิเคราะห์ export ครบ format + เอกสารราชการ/วPA ประกอบจากข้อมูลระบบอัตโนมัติ** · **MVP เสร็จ = RBAC v2 + BYOT core + ปพ.5 render + timetable+ledger ทำงาน (ตามรอบ 2 ยืนยัน)**

**Milestones:** A เสร็จ = รัน standalone skeleton ได้ · B เสร็จ = auto-assign ครู→ห้องทำงาน · C เสร็จ = เอกสารแจ้งเตือน+หาครูแทน (distribution module ของ GovDoc) · D เสร็จ = ครบ 3 ฟีเจอร์ · E เสร็จ = suite แยก deploy + upgrade ต่อระบบหลักได้ · F เสร็จ = master plan + ร่างแผนผ่าน HITL + handoff ระหว่างงาน + คศ.4 ผลจาก DB · G เสร็จ = board ใช้กับข้อมูลจริง · **I เสร็จ = round-trip .docx↔JSON↔.docx + สารบรรณ archive ทำงาน + duties ไหลเข้า timetable** · **J เสร็จ = ปพ.1 เกรดตรงเกณฑ์ + pack วิเคราะห์ export ครบ format + เอกสารราชการ/วPA ประกอบจากข้อมูลระบบอัตโนมัติ**

---

## 6. ความเสี่ยง

1. **Feature module ผูกกับ platform code** — ต้องผ่าน `SuiteContext` ที่ inject เท่านั้น ไม่งั้น standalone รันไม่ได้ (blocking review ใน code-review)
2. **Identity matching ครู POC → `Teacher`** — match ผิด = assign ผิดห้องทั้งโรงเรียน → ต้องขั้น preview+confirm
3. **Docs เก่า/สถานะคลาดเคลื่อน** — อัปเดตสถานะใน [README.md](README.md) ทุกสิ้นเฟส (retro → update)
4. **ขอบเขตบาน** — ทุกฟีเจอร์ต้องมี acceptance criteria ใน `features/*.md` ก่อนเริ่ม implement
5. **AI debate ยังไม่พร้อม (stub)** — `agent_core` ไม่ถูกต่อ/ไม่เรียก LLM, `/debate/*` ไม่มี auth — งาน Phase F ต้องเริ่มที่ wiring + benchmark gate (ดู features/ai-teaching-assistant.md §2, §3.0, §3.5) ไม่งั้นประเมิน token cost ผิดทั้งเฟส
6. **v2.0 MVP requirement ยังไม่ final** — sro 2.01 เป็นความต้องการเบื้องต้น (DRAFT) → ต้องรอบ 2 ยืนยันเป็นชุดก่อน implement; กัน scope บานด้วยการล็อกชุดงานต่อรอบ (ดู sro-v2-gap-analysis.md §11)

---

*สร้าง: 2026-09-02 · อัปเดตตามกฎ 11–12 (ฟีเจอร์ใหม่ → อัปเดต features/ + เขียน ADR)*
