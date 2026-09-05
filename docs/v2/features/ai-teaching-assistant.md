# Feature: AI Teaching Assistant — Multi-Agent ร่างงานครู (แผน/สื่อ/คศ.4)

> แผนย่อยของ [PLAN.md](../PLAN.md) · ⚠️ **สถานะจริง (ตรวจ 2026-09):** `core_system/agent_core` มีโค้ดกรอบครบ (orchestrator/7 agents/token components) **แต่ยังไม่ได้ต่อใช้งานจริง** — API/service ปัจจุบันเป็น stub (รายละเอียด §2.1) งานนี้ = **สร้าง wiring ใหม่ทั้งเส้น** + ใช้ agent_core เป็น library

## 1. วัตถุประสงค์
ประยุกต์ระบบ multi-agent (7 บทบาท: system_architect, business_analyst, ux_designer, quality_assurance, devops_engineer, user_representative + coordinator) มาทำงานครู 3 อย่าง:

1. **ร่างแผนการสอน** — ใช้ OBEC (รายสาระ/ชั้น/เทอม) เป็นแกน + วิธีการสอนของครู → กระจายลงแผนรายสัปดาห์ → ร่างทีละส่วน (HITL ทุกส่วน)
2. **ผู้ช่วยทำสื่อ/นวัตกรรม/โครงงาน** — ไอเดีย 2–3 บรรทัด → agent ร่างทีละส่วนจนครบ
3. **ผู้ช่วยทำเล่มวิจัย คศ.4** — ร่างเล่มวิจัย (บทที่ 1–5) สำหรับขอวิทยฐานะ

## 2. สถานะจริง (ตรวจสอบโค้ด 2026-09-02) — สำคัญ อ่านก่อน

| ชั้น | สถานะ | หลักฐาน |
|---|---|---|
| `core_system/agent_core/` (debate_engine, orchestrator, 7 agents, `token/*`) | ✅ โค้ดมีครบ (POC) แต่ **ไม่ถูก import ที่ไหนเลย** | grep `agent_core.` ใน backend = 0 |
| ตัว agent_core เรียก LLM ไหม | ❌ **ไม่รู้จัก LLM** (ไม่มี provider import) — agent ยังตอบเนื้อหาไม่ได้ | grep `services.llm|openai|google` ใน agent_core = 0 |
| `/api/v1/debate/*` | ❌ **stub** — in-memory dict, ไม่มี auth/RBAC, ไม่เรียก LLM | `_debate_registry = {}` + comment "would be database in production" |
| `app/services/debate_service.py`, `agent_service.py` | ❌ **stub** — ทุก method คืน mock data | "In production, this would insert into PostgreSQL" |
| tests (`test_debate_system/`) | ❌ placeholder — import pytest อย่างเดียว | ไม่ import สิ่งที่ทดสอบ |

**สรุป:** agent_core = "library/กรอบ" ที่ยังไม่มีท่อส่ง (LLM, DB, API) — งานจริงของเฟสนี้คือ **สร้าง wiring ใหม่** ตาม §3.0 โดยใช้โครงสร้าง agent class + `token/*` components ที่มี

## 3. งานที่ต้องสร้างใหม่

### 3.0 Debate Wiring (สร้างใหม่ — งานแรกของเฟสนี้)
```
เส้นทางใหม่ (แทน stub):
API /kru/assistant/draft/* (มี auth + RBAC teacher)
  → DraftService (ใหม่, แทน debate_service stub)
     → AgentOrchestrator (ต่อ agent_core: คัด agents ตาม DRAFT_PROFILES §6)
        → LLM ผ่าน services/llm/ factory (ADR-0008) ← agent_core ไม่มีอันนี้ ต้องต่อเอง
           → ContextManager/SummarizationEngine/RequestOptimizer (token/* — ต่อใช้งานจริง)
        → json_repair + schema validation
  → บันทึก draft_sessions + LLMUsageLog (cost)
```
- ตารางใหม่: `draft_documents` + `draft_sessions` (§4) + migration (ADR-0005)
- ทดสอบ: integration test ผ่าน proxy (AGENTS 8) — ไม่มี test จริงมาก่อน

### 3.0a กลุ่ม 1 — ของที่มีแล้ว **ใช้ได้จริง** (ต่อยอดได้เลย)

| ของเดิม | ใช้ทำอะไร |
|---|---|
| `plugins/kru/obec_db.py` + `curriculum_standards` + `CurriculumStandard` | **แกน OBEC** (รายสาระ/ชั้น/เทอม → ตัวชี้วัด) |
| `plugins/kru/lesson_plan_parser.py`, `_lesson_plan_models.py` | template โครงสร้างส่วนของแผน |
| `plugins/kru/prompts.py` | ขยาย prompt เฉพาะงาน |
| `services/llm/` (ADR-0008) | ทุก agent เรียกผ่าน factory (เป็นชั้นเดียวที่ core ต้องต่อเข้า) |
| `core_system/agent_core/token/*` (ContextManager, SummarizationEngine, RequestOptimizer, CacheManager, EfficiencyAnalyzer) | **library ประหยัด token** — ยังไม่เคยถูกใช้จริง → ต่อเข้ากับ orchestrator |
| HITL popup (`LpHitlPopup.tsx`) | reuse pattern "แก้ทีละส่วน" |
| `docx_exporter` | export draft → docx |

### 3.1 ร่างแผนการสอน (Priority สูงสุด)
```
input: กลุ่มสาระ + ชั้น + เทอม (→ OBEC ตัวชี้วัด) + วิธีการสอนของครู (text/form)
  → Agent A: วิเคราะห์ OBEC → โครงร่างหน่วย/คาบ
  → Agent B: กระจายลงแผนรายสัปดาห์ (กี่สัปดาห์ × กี่คาบ)
  → Agent C: ร่างทีละส่วน (จุดประสงค์/สาระสำคัญ/กิจกรรม/สื่อ/การวัดประเมิน)
  → HITL: ครูแก้ทีละส่วน (reuse LpHitlPopup) → บันทึกเป็น LessonPlan draft
```
- **Deterministic-first (ADR-0002):** โครงสร้าง/สัดส่วนคาบ มาจาก template + OBEC (กฎ) — agent เติมเนื้อหา ไม่ได้ออกแบบโครงสร้างเอง
- โมเดลใหม่: `draft_documents` (kind=lesson_plan, parts JSON, status, school_id, teacher_id, academic_context_id) หรือใช้ `lesson_plans` + `processing_status=drafting`

### 3.2 ผู้ช่วยสื่อ/นวัตกรรม/โครงงาน
```
input: ไอเดีย 2-3 บรรทัด (ชื่อ/เป้าหมาย/กลุ่มเป้าหมาย)
  → Agent: ร่างทีละส่วน: หลักการ/เหตุผล → วัตถุประสงค์ → ขั้นตอน/กิจกรรม → สื่อ/วัสดุ → การวัดผล → แนวขยายผล
  → HITL: ครูแก้ทีละส่วน → export (docx — มี docx_exporter ให้ใช้)
```

### 3.3 เล่มวิจัย คศ.4
```
input: ประเด็นวิจัย + บริบทห้องเรียน
  → Agent: ร่างบทที่ 1 (ที่มา/วัตถุประสงค์/ขอบเขต) → บทที่ 2 (เอกสาร) → บทที่ 3 (วิธีดำเนินการ)
          → บทที่ 4 (ผล — หลังครูกรอกข้อมูล) → บทที่ 5 (สรุป/อภิปราย/ข้อเสนอแนะ)
  → HITL: ทีละบท → export docx (รูปแบบตามเกณฑ์ คศ.4)
```
- เนื้อหาที่เป็นข้อมูลจริง (ผลการทดลอง/คะแนน) ครูกรอก — agent ไม่เดา
- ระวัง: ไม่สร้างข้อมูลเท็จ (hallucination) — ทุกบทมี "กรอกข้อมูล" slot ชัดเจน

### 3.4 Token Budget & DRAFT_PROFILES (logic แยกตามลักษณะงาน — ต้องทำตั้งแต่เฟสแรก)

**`DRAFT_PROFILES` registry** — งานแต่ละแบบใช้ agent roster/rounds/budget ต่างกัน:

| Profile | agents | rounds | output | เหตุผล |
|---|---|---|---|---|
| `lesson_plan` | 3–4 (OBEC expert, ครู, QA) | 2 | JSON ทีละส่วน | ต้อง accuracy สูง (ตัวชี้วัด OBEC) |
| `media` | 2–3 | 1–2 | ฟอร์มส่วน | เร็ว/ถูก |
| `research` | 3 | 2–3 | ทีละบท | ความถูกต้องสูงสุด (เอกสารราชการ) |

**Budget ต่อ draft (ตัวอย่างเริ่มต้น — ปรับหลัง benchmark):**
- `max_agents`, `max_rounds`, `max_tokens_per_call`, `context_budget` ต่อรอบ
- **Deterministic-first (ADR-0002):** โครงสร้าง/สัดส่วนคาบ/หัวข้อ มาจาก template + OBEC — agent **เติมเนื้อหาเท่านั้น** (ลด token ได้มากเมื่อเทียบกับให้ debate ออกแบบเอง)
- ระหว่างรอบ: `SummarizationEngine` สรุป context แทนส่งเต็ม + `ContextManager` truncate + `RequestOptimizer` cache OBEC/ตัวชี้วัดที่ซ้ำ
- ทุก call → `LLMUsageLog` (มีอยู่) — รู้ cost ต่อ draft ต่อ profile

### 3.5 Benchmark Gate (บังคับก่อนเปิดให้ครูใช้)

เพราะระบบจริง **ไม่เคยเทส** (POC เทสกับ mock เท่านั้น) — ต้องมีตัวเลขก่อนเปิด:

| ตัวชี้วัด | เป้าหมายเริ่มต้น |
|---|---|
| cost/ร่างแผน 1 ฉบับ | กำหนดหลัง benchmark ครั้งแรก (ตั้งงบ ≤ X บาท) |
| latency/draft-part | ≤ 60–90s ต่อส่วน |
| token saved จาก optimization | วัดเทียบ baseline (ปิด optimization) — ต้อง > 30% ถึงจะเปิด |
| success rate (json_repair) | ≥ 95% |
| ร่างแผน 3 งาน (lesson/media/research) | เทสกับข้อมูลจริง (OBEC + วิชาจริง) ไม่ใช่ fixture |

ถ้าเกินเป้า → ลด rounds/agents (profile) ก่อน ไม่ใช่เพิ่ม prompt

## 4. Data Model (ใหม่)

| ตาราง | คอลัมน์หลัก | FK |
|---|---|---|
| `draft_documents` | school_id, teacher_id, kind (lesson_plan/media/research), title, parts (JSON: [{part_no, title, content, status}]), source_idea, status (drafting/reviewing/done), academic_context_id | → school, teachers, academic_contexts |
| `draft_sessions` | draft_id, agent_id, role, input, output, model, tokens, created_at | → draft_documents (audit + cost) |

## 5. API (RBAC: teacher)

- `POST /kru/assistant/drafts` — สร้าง draft จาก input (kind + params)
- `POST /kru/assistant/drafts/{id}/draft-part` — ร่างส่วนถัดไป (ทีละส่วน)
- `PUT /kru/assistant/drafts/{id}/parts/{no}` — ครูแก้ส่วน (HITL)
- `GET /kru/assistant/drafts` — รายการ + filter kind/status
- `POST /kru/assistant/drafts/{id}/export` — docx (reuse `docx_exporter`)
- ทุก call บันทึก `draft_sessions` → นับ cost ผ่าน `LLMUsageLog` (มีอยู่)

## 6. Acceptance Criteria
- [ ] **Wiring จริง:** `/kru/assistant/draft/*` → orchestrator → `services/llm/` → DB — integration test ผ่าน proxy (แทน stub เดิมที่ไม่มี auth/LLM/DB)
- [ ] **RBAC:** เฉพาะ teacher/school_admin ใช้ได้; endpoint เดิม `/debate/*` ที่ไม่มี auth ถูกปิด/ย้าย
- [ ] ร่างแผน: OBEC ตัวชี้วัดถูกต้องตาม (รายสาระ, ชั้น, เทอม) — เทียบ `curriculum_standards`
- [ ] กระจายรายสัปดาห์: จำนวนคาบรวม = ตาม template (deterministic ตรวจได้)
- [ ] draft-part เรียกทีละส่วน — ไม่มี endpoint ที่ร่างทั้งเล่มในครั้งเดียว (HITL ระหว่างทาง)
- [ ] **Token budget:** ทุก profile มี limit (agents/rounds/tokens) + test ว่าเกิน limit = fail
- [ ] **Benchmark gate ผ่าน:** ตัวเลข §3.5 ครบ (cost/latency/token-saved/success) ก่อนเปิด
- [ ] export docx เปิดได้ + เนื้อหาครบทุกส่วน
- [ ] ข้อมูลจริง (คะแนน/ผลทดลอง) ต้องมาจาก input ของครู — ไม่ใช่ agent เดา (test ด้วย prompt ที่ไม่มีข้อมูล)
- [ ] ทุก call ผ่าน `services/llm/` + มี LLMUsageLog + draft_sessions

## 7. ประมาณการ (รวม wiring — เพิ่มจากเดิม)
**Debate wiring + token budget + benchmark: ~3 wk** (งานใหม่ ไม่ใช่ต่อยอด) · ร่างแผน: ~3–4 wk · สื่อ/นวัตกรรม: ~1–2 wk · คศ.4: ~2 wk (คนเดียว + AI)

## 8. ADR ที่ต้องเขียน
`ADR-0014-ai-teaching-assistant.md` — นโยบาย deterministic-first ต่อร่างงาน, HITL บังคับทุกส่วน, ห้าม agent เดาข้อมูลจริง, cost tracking, **DRAFT_PROFILES + budget** (และบันทึกสถานะ stub เดิมที่ถูกแทนที่)
