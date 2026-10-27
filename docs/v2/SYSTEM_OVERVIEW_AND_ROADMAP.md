# ภาพรวมระบบ + Flow ทั้งหมด + Roadmap (v2.0 MVP → v2.0 → v3.0)

> เอกสารตัดสินใจทิศทางการพัฒนา — สรุปภาพรวมระบบ, Flow ครบทุกเส้น, สถานะ (มี/มีบางส่วน/ไม่มี), ช่องว่าง, ลำดับตามมุมผู้ใช้ และความครอบคลุม Ed-Tech E2E
> อ้างอิง: [PLAN.md](PLAN.md) · [sro-v2-gap-analysis.md](features/sro-v2-gap-analysis.md) · [govdoc-engine.md](features/govdoc-engine.md) · [teacher-reports.md](features/teacher-reports.md) · [timetable.md](features/timetable.md) · [ai-teaching-assistant.md](features/ai-teaching-assistant.md) · [teacher-projects.md](features/teacher-projects.md) · [suite-dual-mode.md](features/suite-dual-mode.md)
> ตรวจสอบโค้ดจริง: 2026-10-02 (branch `mvp-beta-1.3-backup`)

---

## 1. บทนำ + วิธีอ่าน

**สถานะ:** ✅ มีแล้ว (ทำงานได้) · 🟡 มีบางส่วน/ออกแบบเสร็จรอ implement · 🔴 ยังไม่มี · ❓ รอรอบ 2 ยืนยัน (ความต้องการยังไม่ final)

**ความสัมพันธ์เวอร์ชัน:**

```
v2.0 MVP (Close Beta)  ──ทำก่อน──►  v2.0 (เต็ม)  ──ต่อยอด──►  v3.0 (School Suite)
เร่งด่วน ใช้งานจริง      │            6 มิติครบ sro 2.01     │  Phases A–J (PLAN.md)
จาก sro 2.01 เบื้องต้น  │            + รอบ 2 ยืนยัน          │  suite dual-mode, GovDoc เต็ม
(DRAFT — รอบ 2 เพิ่ม)   └────────────┴───────────────────────┘
                        หลักการวางโค้ดเดียวกัน (3 ชั้น) — ไม่ต้องย้ายทีหลัง
```

---

## 2. ภาพรวมระบบปัจจุบัน (Current State)

```
┌───────────────────────────  CLIENT (Next.js / React)  ───────────────────────────┐
│  app/plugins/kru/  workspace · analytics · gradebook · exam-analyzer ·           │
│                    classroom-report · courses · curriculum-auditor · executive · │
│                    students · profile                                             │
│  app/             admin · dashboard · documents · upload · settings · login/onboard│
└──────────────────────────────────┬───────────────────────────────────────────────┘
                                   │ HTTP /api (proxy :3000 → :8000)
┌──────────────────────────────────▼───────────────────────────────────────────────┐
│              BACKEND (FastAPI) — app/ + plugins/kru/ + core_system/               │
│  api/v1: auth/users/documents/analysis/agents/projects/plugins/sro/teacher-profile │
│          + kru/ (extraction, scores, analytics, classrooms, assessment)           │
│          + analytics/ (item/student/class/curriculum/term) + admin/students/...   │
│  services: llm/ · plugins/ (kru_plugin — refactor แล้ว) · score_analytics ·       │
│            score_extractor · term_summary · ai_diagnostic · document_service ·    │
│            encryption · redis · auth                                                │
│  plugins/kru: models (32 ตาราง) · docx_payload (mammoth) · exam_parser_core ·     │
│               docx_exporter · pdf_exporter · obec_db · curriculum_importer        │
│  core_system: agent_core (library — ยังไม่ต่อ) · sro_core · pipeline · cache      │
└──────────────────────────────────┬───────────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼───────────────────────────────────────────────┐
│  DATA: PostgreSQL (sro_app) · Redis · uploads/ · obec/obec_curriculum.db (read)  │
│  Infra: docker compose (PG15/Redis/backend/frontend/nginx/backup) · VPS runbook  │
└──────────────────────────────────────────────────────────────────────────────────┘
```

**หลักสถาปัตยกรรม (ยึดทุกเวอร์ชัน):**
- **3 ชั้น:** shared logic → `app/services/` · cross-cutting data → `app/models/` · โดเมน → `plugins/kru/` (+ `plugins/govdoc/` ใหม่) · HTTP → `app/api/v1/*`
- **PDPA zero-knowledge:** ชื่อนักเรียนเข้ารหัส/anonymized — ห้าม plaintext (AGENTS 3)
- **Deterministic-first:** solver/เกรด/กฎชัดเจนก่อน LLM (LLM แค่แนะนำ — ADR-0002)
- **UUID both-format / soft-delete scope / Alembic-only / ทดสอบผ่าน proxy :3000**

---

## 3. Flow ระบบทั้งหมด (End-to-End)

### Flow A — หลักสูตร → แผน → สอน → วัดผล → คะแนน → วิเคราะห์ → รายงาน ✅ ทำงานแล้ว
```
OBEC import ─► LessonPlan ─► สอน ─► ข้อสอบ (AssessmentItem) ─► StudentPerformance
   │                            │                              │
   └── CurriculumStandard       └── Bloom/OBEC mapping         ├─► report cards (Excel/PDF/DOCX)
                                        │                     ├─► analytics 5 ระดับ (item/student/
                                        │                     │    class/curriculum/term)
                                        │                     └─► AI diagnostic + สรุปเทอม (ไทย)
```
**สถานะ:** ข้อมูลครบ 90% · **ช่องว่าง:** เกรด (GradeMapper) + render ปพ.5/ปพ.6 ผ่าน BYOT (ออกแบบเสร็จ — งาน MVP รอบ 1)

### Flow B — Smart Exam Studio (นำเข้าข้อสอบหลายรูปแบบ) 🟡
```
.docx ✅ ─┐
.pdf  🟡 ─┤──► สกัดโครงสร้าง (docx_payload/exam_parser_core) ──► AI Auto-Tagging ──► AssessmentItem
OCR   🔴 ─┤        (Bloom ✅ · สพฐ. ✅ · difficulty 🔴 · domain skills 🔴)              │
Excel 🔴 ─┤        Auto Answer Key 🟡 (LLM+HITL)                                        ├─► Question Bank
paste 🔴 ─┘                                                                             └─► Bookmarklet ยิงระบบเทศบาล 🔴
```
**ช่องว่าง:** OCR (placeholder), Excel/paste, difficulty, domain skills, Bookmarklet (❓)

### Flow C — ตารางสอน → ครูแทน → Ledger (ฝ่ายจัดการ) 🔴
```
ข้อความภาษาคน (Line: "ครูสมชายติดเวรจันทร์เช้า") ──► AI NL-to-Constraint (🔴 ระยะ 2)
      │  LLM→Strict JSON→HITL การ์ด→CP-SAT (AI ถอดความเท่านั้น — deterministic 100%)
      ▼
ครู/ห้อง/วิชา ─► Solver (OR-Tools POC ✅) ─► publish ─► TeacherClassroomAssignment
                                              │            ├─► ครูเห็นนักเรียนอัตโนมัติ
                                              ├─► Co-teaching (secondary_teacher_id 🔴)
                                              ├─► Constraint masking ตามช่วงชั้น (grade_group 🔴)
                                              ├─► INFEASIBLE → AI Explainer (MUS→ไทย 🔴)
                                              └─► ครูแทน ─► substitute_logs ─► Ledger สะสมชั่วโมง 🔴
        ┌──────────────────────────────────────────┴───────────────────────────┐
        ▼  Academic Mission Control (🔴 ระยะ 2 — ปฏิทินครอบทับตารางสอน)        ▼
GovDoc/SmartDoc ─► กิจกรรม/เส้นตาย (Layer 2/3) ─► Rolling Horizon 7–14 วัน
   (extracted)         └► suppress คาบ ─► Deficit Ledger ─► Make-up 1-click
                                              └► Pacing/80% telemetry (จาก ปพ.5)
```
**สถานะ:** แผน Phase B (timetable.md) + ขยาย co-teaching/ledger (v2.0 MVP) + **AI NL-to-Constraint Engine = ระยะ 2** (timetable.md §9 — ~9–15 wk ต่อจาก Phase B) + **Academic Mission Control = ระยะ 2** (academic-mission-control.md — ~7–11 wk ต่อจาก Timetable + GovDoc)

### Flow D — GovDoc & BYOT (เอกสารราชการ) 🟡 ออกแบบเสร็จ
```
แม่แบบ .docx (โรงเรียนจัดหน้าเอง) ─► upload ─► Tag Validation ─► Dry-Run (mock) ─► Approve
                                                                                      │
   เอกสารปลายทาง ──render (docxtpl คง layout 100%)──► school_documents ─► archive + แจกจ่าย
   (ปพ.5/คำสั่ง/หนังสือ/โครงการ)  ▲  document_templates = core shared
```
**ช่องว่าง:** implement ทั้งก้อน (BYOT core = MVP รอบ 1)

### Flow E — โครงการ/งบประมาณ 🟡
```
ครูเสนอโครงการ ─► school_admin อนุมัติ ─► project_expenses ─► สรุปงบ (ใช้/เหลือ)
```
**สถานะ:** แผน Phase D (teacher-projects.md) · **เพิ่ม:** Personal Portal รวมการ์ด

### Flow F — วPA / คศ.4 / CAR (AI Assistant) 🟡
```
สื่อ/นวัตกรรม ─(handoff)─► โครงงาน ─(handoff)─► เล่มวิจัย คศ.4 (บท 1–3 AI ร่าง)
                                                └── บท 4 (ผล) ดึงจาก Score DB อัตโนมัติ ✅
วPA: ตัวเลขจาก score DB + เอกสารหลักฐานจาก GovDoc archive
```
**สถานะ:** ออกแบบเสร็จ (ai-teaching-assistant.md) · **ช่องว่าง:** agent_core wiring (stub) — Phase F

### Flow G — ผู้บริหาร / ฝ่ายวิชาการ (Dashboard + อนุมัติ) 🔴
```
Teacher View 🟡 (workspace บางส่วน) → MEP Head 🔴 → Academic Head 🔴 → Director 🔴 (read-only + KPI + Pending Approvals Hub)
```
**ช่องว่าง:** RBAC v2 (roles ใหม่) + dashboards + อนุมัติ hub = งาน MVP

---

## 4. Feature Inventory Matrix

| ฟีเจอร์ | ปัจจุบัน | v2.0 MVP | v2.0 (เต็ม) | v3.0 |
|---|---|---|---|---|
| สกัดข้อสอบ .docx/.pdf + Bloom/OBEC | ✅ | — | — | — |
| OCR / Excel / paste นำเข้าข้อสอบ | 🔴 | 🔴 | 🟡 | ✅ |
| difficulty / domain skills auto-tag | 🔴 | ❓ | 🟡 | ✅ |
| Bookmarklet ยิงระบบภายนอก | 🔴 | ❓ | ❓ | 🟡 |
| คะแนน + report cards + analytics 5 ระดับ | ✅ | — | — | — |
| AI diagnostic / สรุปเทอม (ไทย) | ✅ | — | — | — |
| **GradeMapper + ปพ.5/ปพ.6/ผู้ปกครอง (BYOT)** | 🔴 | 🟡 รอบ 1 | ✅ | ✅ |
| **BYOT core (docxtpl + lifecycle)** | 🔴 | 🟡 รอบ 1 | ✅ | ✅ |
| GovDoc เอกสารราชการ + archive | 🔴 | 🟡 | ✅ | ✅ |
| ตารางสอน solver + auto-assign | 🔴 | 🟡 รอบ 2 | ✅ | ✅ |
| Co-teaching / grade_group / substitute Ledger | 🔴 | 🟡 รอบ 2 | ✅ | ✅ |
| **AI NL-to-Constraint Engine** (ภาษาคน→กฎ→CP-SAT + Explainer) | 🔴 | — (ต่อจาก Timetable) | 🟡 ระยะ 2 | ✅ |
| **Academic Mission Control** (ปฏิทินกิจกรรม/ส่งงาน + Rolling Horizon + Pacing/80%) | 🔴 | — (ต่อจาก Timetable+GovDoc) | 🟡 ระยะ 2 | ✅ |
| โครงการ/งบ | 🔴 | ❓ | 🟡 | ✅ |
| Personal Portal | 🔴 | 🟡 รอบ 2 | ✅ | ✅ |
| PWA + Web Push (VAPID) | 🔴 | 🟡 รอบ 2 | ✅ | ✅ |
| Read receipts เอกสาร | 🔴 | — | 🟡 | ✅ |
| RBAC v2 (mep_head/academic_head/director/program_type) | 🔴 | 🟡 รอบ 1 | ✅ | ✅ |
| Dashboards MEP/Head/Director + อนุมัติ hub | 🔴 | ❓ | 🟡 | ✅ |
| วPA/คศ.4 (AI Assistant wiring) | 🔴 | — | 🟡 | ✅ |
| **Attendance / SDQ / คุณลักษณะ 8 ประการ** | 🔴 | ❓ ควรเพิ่ม | 🟡 | ✅ |
| Suite dual-mode (standalone) | 🔴 | — | — | ✅ |

---

## 5. Roadmap & Timeline

```
[ v2.0 MVP — ~14–20 wk (คนเดียว+AI) ]
  รอบ 1 (~6–8 wk):  RBAC v2 → BYOT core → ปพ.5/ปพ.6/ผู้ปกครอง render   ← ออกเอกสารได้จริง
  รอบ 2 (~8–12 wk): Timetable v2 (co-teaching/ledger) → Smart Exam Multi-Format
                    → PWA/Portal → dashboards (+ ❓: attendance/SDQ/Celery/Bookmarklet ตามรอบ 2)
  ระยะ 2 (ต่อจาก Timetable — v2.0/v3.0): AI NL-to-Constraint Engine (~9–15 wk —
                    AI ถอดความภาษาคน→กฎ→CP-SAT + Input UX/validation + Constraint Set
                    + Infeasibility Explainer; ดู timetable.md §9)
                    Academic Mission Control (~7–11 wk — ปฏิทินกิจกรรม/ส่งงานจาก GovDoc
                    ครอบทับตาราง + Rolling Horizon 7–14 วัน + Pacing/80%; ดู academic-mission-control.md)
        ▼
[ v2.0 (เต็ม) — ~4–6 wk เพิ่ม ]
  ปิดของค้าง 6 มิติ + รอบ 2 ยืนยัน + GovDoc เอกสารราชการ full + read receipts
        ▼
[ v3.0 School Suite — Phases A–J (PLAN.md) ]
  A dual-mode → B timetable → (C→GovDoc I) → D projects → E portability → F AI assistant
  → G UX v2 → H ปิดค้าง → I GovDoc → J teacher-reports → MVP (ปพ.1 เต็มตามระเบียบ)
```

**ขึ้นต่อกันสำคัญ:** ทุกอย่างที่ใช้แม่แบบต้องรอ **BYOT core** · dashboard ต้องรอ **RBAC v2** · GovDoc เต็มต้องรอ suite (A/E) · วPA เต็มต้องรอ AI wiring (F)

---

## 6. Gap & ลำดับตามมุมผู้ใช้ (User-Priority)

| ลำดับ | ผู้ใช้ | "อยากได้อะไรก่อน" | ระบบทำได้เมื่อไหร่ |
|---|---|---|---|
| 1 | **ครู** | ออก ปพ.5/ปพ.6/รายงานผู้ปกครองจากคะแนน (ปลายเทอม) | **MVP รอบ 1 (~6–8 wk)** |
| 2 | **ครู** | นำเข้าข้อสอบเร็วขึ้น (รูปถ่าย/Excel) + รู้ระดับข้อสอบอัตโนมัติ | MVP รอบ 2 (~+3–5 wk) |
| 3 | **ครู** | เช็คชื่อ/โฮมรูม + SDQ คัดกรอง | ❓ ต้องเพิ่มขอบเขต (รอบ 2) |
| 4 | **หัวหน้าวิชาการ** | ตารางสอน + จัดครูแทน + ดูภาระครูแทนยุติธรรมไหม | MVP รอบ 2 (~+4–5 wk) |
| 5 | **หัวหน้าวิชาการ** | รับ-ตรวจแผน/เอกสาร, curriculum coverage, red-zone | ตัวเลขมี ✅ — หน้า dashboard + flow อนุมัติ ต้องสร้าง |
| 6 | **ผอ.** | KPI รวม + งบโครงการ + อนุมัติ/ลงนามคำสั่ง | RBAC v2 (รอบ 1) → dashboard/อนุมัติ hub (รอบ 2) |
| 7 | **โรงเรียน** | คลังเอกสารราชการ + ลงชื่อรับทราบ (ไม่หลุดเหมือนไลน์) | GovDoc (v2.0) |
| 8 | **ครู (วิทยฐานะ)** | วPA/คศ.4 อัตโนมัติ | Phase F (v3.0) — ตัวเลขพร้อมแล้ว |

---

## 7. Ed-Tech E2E Coverage

วงจรการศึกษา 6 ช่วง × ความครอบคลุม (ปัจจุบัน / หลัง 2.0 MVP / หลัง 3.0):

| ช่วงวงจร | ปัจจุบัน | หลัง MVP | หลัง 3.0 | ช่องว่างหลัก |
|---|---|---|---|---|
| **Curriculum** (หลักสูตร/ตัวชี้วัด สพฐ.) | ✅ 90% | 90% | 95% | การกระจาย OBEC ลงรายสัปดาห์ (allocator) |
| **Instruction** (แผน/สื่อ/การจัดการเรียน) | 🟡 40% | 50% | 75% | แผนเต็ม+สื่อ (AI), Syllabus builder, นิเทศภายใน 🔴 |
| **Assessment** (ข้อสอบ/วัดผล/สอบ) | 🟡 60% | 75% | 90% | OCR/Excel/paste, วัดผลกลาง O-NET/RT/NT 🔴, เกณฑ์การให้คะแนน |
| **Analytics & Reporting** (คะแนน/วิเคราะห์/รายงาน) | ✅ 80% | 95% | 98% | เกรด ปพ.1 เต็ม, dashboard หัวหน้า/ผอ. |
| **Improvement** (วิจัย/PLC/วPA/คศ.4) | 🟡 20% | 30% | 70% | PLC log 🔴, AI wiring, CAR บท 1–3/5 |
| **Operations & Admin** (ตาราง/ครูแทน/เอกสาร/งบ/นักเรียน) | 🟡 25% | 55% | 85% | **Attendance 🔴, SDQ 🔴**, คุณลักษณะ 8 ประการ 🔴, เกียรติบัตร 🔴, SAR 🔴 |

**สรุป E2E:** ระบบปัจจุบันเก่ง **Assessment → Analytics → Reporting** (ข้อมูลผลการเรียนรู้ครบ) แต่**ยังบางในปลายน้ำฝั่งบุคคล** (เช็คชื่อ/SDQ/คุณลักษณะ — ที่ ปพ.1 เต็มตามระเบียบต้องใช้) และ**ต้นน้ำฝั่งการจัดการ** (นิเทศ/วัดผลกลาง/SAR) — **E2E ปัจจุบัน ≈ 45% → หลัง 2.0 MVP ≈ 65% → หลัง 3.0 ≈ 85%**

---

## 8. คำแนะนำทิศทาง (Recommendation)

1. **ทำก่อน (MVP รอบ 1 — 6–8 wk):** RBAC v2 + BYOT core + ปพ.5/ปพ.6/ผู้ปกครอง — ผลตอบแทนเร็วสุด (เอกสารที่โรงเรียนรออยู่แล้วจากข้อมูลที่มี)
2. **เพิ่มขอบเขตรอบ 2 (ต้องตัดสินใจตอนคุยงานจริง):** **Attendance + SDQ + คุณลักษณะ 8 ประการ** — เพราะ ปพ.1/ปพ.6 ตามระเบียบขาดส่วนนี้ไม่ได้ และครูใช้งานทุกวัน (บวก ~3–5 wk) — ถ้าไม่เพิ่ม เอกสารผลการเรียนจะ "ครึ่งใบ"
3. **ผลักไป v3.0:** Suite dual-mode (ขาย app), วPA/คศ.4 เต็ม (ต้อง AI wiring + ปีสะสมผลงาน), SAR/นิเทศ (งานฝ่ายบริหารเชิงคุณภาพ)
4. **ความเสี่ยงหลัก:** requirement ยังเป็น DRAFT (sro 2.01) → **ล็อกชุดงานต่อรอบ** (รอบ 2 ยืนยันก่อน implement); ขอบเขตบานจาก "เอกสาร" สู่ "ระบบโรงเรียนเต็มรูปแบบ" — ต้องยึดลำดับผู้ใช้ (ครูออกเอกสารก่อน → จัดการตามหลัง)

---

*สร้าง: 2026-10-02 · อ้างอิงโค้ดจริง (branch mvp-beta-1.3-backup, HEAD a6fb23c) + feature docs ทั้งหมด · สำหรับตัดสินใจทิศทาง — อัปเดตเมื่อ roadmap เปลี่ยน*
