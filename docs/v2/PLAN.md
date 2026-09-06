# v3.0 — School Suite: แผนแม่ (Master Plan)

> **โฟลเดอร์ `docs/v2/` = ศูนย์กลางแผนเวอร์ชันถัดไป** (ธีม: **v3.0 — School Suite**)
> เหตุผลแยกเวอร์ชันใหญ่: ฟีเจอร์ใหม่ (ตารางสอน/เอกสารคำสั่ง/โครงการ) จะแยกเป็น **KRU Suite** app อิสระ (free/paid) ที่อัปเกรดต่อระบบหลักได้ — เปลี่ยนโมเดลการใช้งานจาก "platform เดียว" เป็น "1 codebase, 2 modes"
> รายละเอียด: [README.md](README.md) (ดัชนี+สถานะ) · [CHECKLIST.md](CHECKLIST.md) (กลุ่ม 3 กติกา) · [features/](features/) (แผนฟีเจอร์ย่อย)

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
| **UX/UI v2 (Board)** | [features/ux-ui-v2.md](features/ux-ui-v2.md) | port `board_v2.html` → Kanban board + AI debate cards (sidebar context + canvas) |
| **งานใหม่แฝง (infra)** | ใน features/ | backend notifications, signed download token, suite auth |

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
| **B. Timetable** | port solver/preflight/excel_parser → models → API → frontend grid → publish + auto-assign | A | ฟีเจอร์แรก (ต่อยอดจาก POC) |
| **C. Official Documents** | models + file + signed download + notifications + substitute matching | B (substitute ใช้ timetable) | |
| **D. Teacher Projects** | models + approval workflow | A | |
| **E. Portability + Deploy** | export/import bundle, standalone deployment, upgrade path | B–D | เปิดขาย suite ได้ |
| **F. AI Teaching Assistant** | wiring → master plan + obec_allocator → ร่างแผน (batch/ทีละแผน) → สื่อ/โครงงาน (handoff) → คศ.4 (score DB) | A (ใช้ agent_core + LLM + OBEC ที่มี) | งานสร้างรายได้หลัก B2C; ดู features/ai-teaching-assistant.md |
| **G. UX/UI v2 (Board)** | port board_v2.html: board layout + drag-drop + AI debate cards | หลัง B/C (ข้อมูลจริงพร้อม) | ต้องผ่าน ux-review ก่อน |
| **H. ปิดของค้างแผนเดิม** | PDPA/curriculum/analytics ที่เหลือ | ขนาน A–G | ดู §3 ตารางค้าง |

**Milestones:** A เสร็จ = รัน standalone skeleton ได้ · B เสร็จ = auto-assign ครู→ห้องทำงาน · C เสร็จ = เอกสารแจ้งเตือน+หาครูแทน · D เสร็จ = ครบ 3 ฟีเจอร์ · E เสร็จ = suite แยก deploy + upgrade ต่อระบบหลักได้ · F เสร็จ = master plan + ร่างแผนผ่าน HITL + handoff ระหว่างงาน + คศ.4 ผลจาก DB · G เสร็จ = board ใช้กับข้อมูลจริง

---

## 6. ความเสี่ยง

1. **Feature module ผูกกับ platform code** — ต้องผ่าน `SuiteContext` ที่ inject เท่านั้น ไม่งั้น standalone รันไม่ได้ (blocking review ใน code-review)
2. **Identity matching ครู POC → `Teacher`** — match ผิด = assign ผิดห้องทั้งโรงเรียน → ต้องขั้น preview+confirm
3. **Docs เก่า/สถานะคลาดเคลื่อน** — อัปเดตสถานะใน [README.md](README.md) ทุกสิ้นเฟส (retro → update)
4. **ขอบเขตบาน** — ทุกฟีเจอร์ต้องมี acceptance criteria ใน `features/*.md` ก่อนเริ่ม implement
5. **AI debate ยังไม่พร้อม (stub)** — `agent_core` ไม่ถูกต่อ/ไม่เรียก LLM, `/debate/*` ไม่มี auth — งาน Phase F ต้องเริ่มที่ wiring + benchmark gate (ดู features/ai-teaching-assistant.md §2, §3.0, §3.5) ไม่งั้นประเมิน token cost ผิดทั้งเฟส

---

*สร้าง: 2026-09-02 · อัปเดตตามกฎ 11–12 (ฟีเจอร์ใหม่ → อัปเดต features/ + เขียน ADR)*
