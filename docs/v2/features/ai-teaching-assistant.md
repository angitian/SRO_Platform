# Feature: AI Teaching Assistant — Multi-Agent ร่างงานครู (แผน/สื่อ/คศ.4)

> แผนย่อยของ [PLAN.md](../PLAN.md) · ⚠️ **สถานะจริง (ตรวจ 2026-09-02):** `core_system/agent_core` มีโค้ดกรอบครบ แต่ **API/service ปัจจุบันเป็น stub ยังไม่ต่อใช้งานจริง** — งานนี้ = **สร้าง wiring ใหม่ทั้งเส้น** + ใช้ agent_core เป็น library
> การออกแบบนี้รวม 5 รอบการตกลง: (1) wiring จาก stub (2) token budget (3) master plan ของเทอมเป็นตัวตั้ง (4) สื่อ join กับแผน (5) **ตัดจบทีละงาน + ส่งข้อมูลตั้งต้น (handoff)**

## 1. วัตถุประสงค์

ประยุกต์ระบบ multi-agent (7 บทบาท: system_architect, business_analyst, ux_designer, quality_assurance, devops_engineer, user_representative + coordinator) ทำงานครู 3 อย่างที่ **ไหลต่อกันได้**:

1. **ร่างแผนการสอน** — OBEC (สาระ/ชั้น/เทอม) → master plan ของเทอม → ร่างรายสัปดาห์/กล่อง
2. **ผู้ช่วยทำสื่อ/นวัตกรรม/โครงงาน** — ไอเดีย 2–3 บรรทัด → ร่างทีละส่วน (ครูเติมเนื้อหาสำคัญ)
3. **ผู้ช่วยทำเล่มวิจัย คศ.4** — ห่อรวมงานที่สะสมมา → บทที่ 1–5

**Flow ต่อเนื่อง (เรื่องเดียวกันข้ามปี):**
```
ปี 1: สื่อ/นวัตกรรม ──┐
                     ├─ "ตัดจบทีละงาน" + ส่งเฉพาะฟิลที่เกี่ยวข้อง
ปี 2: โครงงาน ───────┤
                     │
ปี 3: คศ.4 ──────────┘  (ผลจาก score DB)
                     │
      └─ intervention ที่เลือก → master plan เทอม → แผนรายสัปดาห์ (ทุกเทอมระหว่างทาง)
```

## 2. สถานะจริง (ตรวจสอบโค้ด 2026-09-02) — สำคัญ อ่านก่อน

| ชั้น | สถานะ | หลักฐาน |
|---|---|---|
| `core_system/agent_core/` (debate_engine, orchestrator, 7 agents, `token/*`) | ✅ โค้ดมีครบ (POC) แต่ **ไม่ถูก import ที่ไหนเลย** | grep `agent_core.` ใน backend = 0 |
| ตัว agent_core เรียก LLM ไหม | ❌ **ไม่รู้จัก LLM** (ไม่มี provider import) | grep `services.llm|openai|google` ใน agent_core = 0 |
| `/api/v1/debate/*` | ❌ **stub** — in-memory dict, ไม่มี auth/RBAC, ไม่เรียก LLM | `_debate_registry = {}` |
| `app/services/debate_service.py`, `agent_service.py` | ❌ **stub** — ทุก method คืน mock data | "In production, this would insert..." |
| tests (`test_debate_system/`) | ❌ placeholder — import pytest อย่างเดียว | ไม่ import สิ่งที่ทดสอบ |

**สรุป:** agent_core = library/กรอบที่ยังไม่มีท่อส่ง (LLM, DB, API) — ต้องสร้าง wiring ใหม่ (§7)

## 3. โมเดลการใช้งาน: "ตัดจบทีละงาน + ส่งข้อมูลตั้งต้น" (Work Unit + Handoff)

### 3.1 หลักการ
- **งานแต่ละชิ้น = หน่วยที่จบในตัวเอง** — ร่าง → HITL → **ตัดจบ (done)** → เก็บเป็น snapshot (เป็นหลักฐานได้)
- **ต่อยอด = ส่งเฉพาะฟิลที่เกี่ยวข้อง** (handoff fields) เป็นข้อมูลตั้งต้นของงานถัดไป — **ไม่ใช่ live link** ไม่ต้อง sync (ไม่มีปัญหา "ตาราง stale")
- ทุก handoff มี **provenance**: `derived_from_id` + ฟิลที่ส่งต่อ + วันที่ (สำคัญตอนตรวจ วิทยฐานะ)

### 3.2 HANDOFF_RULES (ตาราง deterministic — ไม่ให้ agent ตัดสินใจเอง)

| จาก | ไป | ฟิลที่ส่งต่อ |
|---|---|---|
| สื่อ/นวัตกรรม | โครงงาน | หลักการ/เหตุผล, เป้าหมาย, กลุ่มเป้าหมาย, ขั้นตอนการสร้าง (→ "นวัตกรรมที่ใช้") |
| สื่อ + โครงงาน | คศ.4 บท 1–3 | ปัญหา (บท 1), แนวคิด/เอกสาร (บท 2), นวัตกรรม+วิธีดำเนินการ (บท 3) |
| คศ.4 (intervention) | master plan เทอม | กิจกรรม/สื่อ/วิธีวัดผล ที่ครูเลือก (เฉพาะฟิลที่เกี่ยวข้อง) |
| **DB คะแนน** (`score_analytics`, StudentPerformance) | คศ.4 บท 4 | pretest/posttest, ค่าเฉลี่ย, %ผ่าน — เลือกห้อง/ช่วงเวลา → aggregate อัตโนมัติ (มีอยู่แล้ว) |

**HITL ทุก handoff:** ครูเห็น "ข้อมูลตั้งต้นที่จะนำเข้า" ก่อนยืนยัน (เลือก/ตัดฟิลได้)

### 3.3 Completeness gate
- งานแต่ละชิ้นมี checklist ความครบ (ปัญหา/แนวทาง/ผล/หลักฐาน ตามชนิดงาน)
- **คศ.4 unlock เมื่อ:** งานต้นทาง (สื่อ/โครงงาน) มีสถานะ `done` + ครบ checklist + ครูยืนยัน

## 4. ร่างแผนการสอน — Master Plan ของเทอมเป็นตัวตั้ง (Priority สูงสุด)

```
ขั้น 1: เลือก OBEC (สาระ/ชั้น/เทอม) → ตัวชี้วัด
ขั้น 2: ครูกำหนด วิธีสอน/สื่อ/เครื่องมือ
        (หรือดึงจาก "สกัดแผนเดิม" — ใช้แผนเก่าเป็นตัวอย่าง few-shot)
ขั้น 3: กระจาย OBEC ลงรายสัปดาห์ — obec_allocator (กฎ deterministic ไม่ใช่ agent)
        → ครู review/แก้ allocation ก่อนร่าง (HITL บน master plan)
ขั้น 4: ร่างกล่องทีละสัปดาห์ — โหมด "ทำทีเดียว" (batch) หรือ "ทีละแผน" ก็ได้
        ทั้งคู่ chain จาก master plan → coherence ไม่ขึ้นกับโหมด
ขั้น 5: HITL ทีละกล่อง → ตัดจบ
```

- **Master plan = ตัวตั้งของ "แผนทั้งเทอมเป็นเรื่องเดียวกัน"** — coherence 70% มาจากกฎชั้น master ไม่ใช่ agent "จำ" (context ยาวเกินไป)
- ระหว่างรอบ: `SummarizationEngine` สรุปส่วนก่อนหน้า (chain) + `ContextManager` truncate + `RequestOptimizer` cache OBEC
- โมเดล: `draft_documents` (kind=lesson_plan) + `parent_id` (master → weekly) + `obec_allocator.py` (service ใหม่ deterministic)

## 5. สื่อ/นวัตกรรม/โครงงาน (standalone + join กับแผนได้)

- **อิสระจากแผนได้** — ครูเติมเนื้อหาสำคัญเอง, AI วางโครง/ภาษา/ความสอดคล้อง (AI เติมโครงสร้าง ครูเติมสาระ — UX ต้องสื่อชัด)
- **join กับแผน:** ผ่าน `draft_links` (reference ไม่ copy) — "ปรับแผนให้สอดคล้องกับสื่อ" = ดึง part_id ของสื่อมาใส่ในกล่องแผน + flag "affected" เมื่อสื่อเปลี่ยน
- **flow ข้ามปี:** โครงงาน "ต่อยอด" จากสื่อ ผ่าน handoff (§3.2)

## 6. เล่มวิจัย คศ.4 (ห่อรวม + ผลจาก DB)

- **master plan ของเทอมสอดคล้องกับงานวิจัย:** intervention จาก thread → ฝังใน master plan → ทุกสัปดาห์มีกิจกรรม research → เก็บผลจริง → ย้อนเติมบท 4
- **บท 4 (ผล) ดึงจาก score DB อัตโนมัติ** (`score_analytics.py` มีอยู่แล้ว) — ครูแค่เลือกห้อง/ช่วงเวลา ไม่ต้องกรอก
- ครูเติมเนื้อหาสาระ (บริบท/วิธีดำเนินการ) — agent วางโครง ภาษาเชิงวิชาการ + **template ตามเกณฑ์ คศ.4 จริง** (ต้องมี + QA pass)

## 7. Debate Wiring (สร้างใหม่ — งานแรกของเฟสนี้)

```
API /kru/assistant/draft/* (auth + RBAC teacher)
  → DraftService (ใหม่, แทน debate_service stub)
     → AgentOrchestrator (ต่อ agent_core: คัด agents ตาม DRAFT_PROFILES §8)
        → LLM ผ่าน services/llm/ factory (ADR-0008) ← agent_core ไม่มี ต้องต่อเอง
           → ContextManager/SummarizationEngine/RequestOptimizer (token/* — ต่อใช้งานจริง)
        → json_repair + schema validation
  → บันทึก draft_sessions + LLMUsageLog (cost)
```
- ปิด/ย้าย endpoint `/debate/*` เดิม (ไม่มี auth, stub)

## 8. Token Budget & DRAFT_PROFILES

| Profile | โหมด | agents | rounds | output |
|---|---|---|---|---|
| `lesson_plan` | **master_anchored** (chain จาก master) | 3–4 (OBEC expert, ครู, QA) | 2 | JSON กล่อง |
| `media` | **standalone** (ครูเติมสาระ) | 2–3 | 1–2 | ฟอร์มส่วน |
| `research` | **master_anchored + handoff** | 3 | 2–3 | ทีละบท |

- `max_agents`, `max_rounds`, `max_tokens_per_call`, `context_budget` ต่อ profile
- Deterministic-first: โครงสร้าง/สัดส่วนคาบ/หัวข้อ มาจาก template + OBEC — agent เติมเนื้อหาเท่านั้น
- ทุก call → `LLMUsageLog` — รู้ cost ต่อ draft ต่อ profile

## 9. Benchmark Gate (บังคับก่อนเปิด)

| ตัวชี้วัด | เป้าหมายเริ่มต้น |
|---|---|
| cost/ร่างแผน 1 ฉบับ | กำหนดหลัง benchmark ครั้งแรก (ตั้งงบ ≤ X บาท) |
| latency/draft-part | ≤ 60–90s |
| token saved จาก optimization | วัดเทียบ baseline — ต้อง > 30% |
| success rate (json_repair) | ≥ 95% |
| ทดสอบ 3 งาน | กับข้อมูลจริง (OBEC + วิชาจริง) ไม่ใช่ fixture |

เกินเป้า → ลด rounds/agents (profile) ก่อน ไม่ใช่เพิ่ม prompt

## 10. Data Model (ใหม่)

| ตาราง | คอลัมน์หลัก | FK |
|---|---|---|
| `draft_documents` | school_id, teacher_id, kind (lesson_plan/media/research), title, **parent_id** (master→weekly), **derived_from_id** (handoff chain), **handoff_fields** (JSON: ฟิลที่ส่งต่อ), parts (JSON: [{part_no, title, content, status}]), source_idea, status (drafting/reviewing/**done**), academic_context_id, academic_year | → school, teachers, academic_contexts, draft_documents (self) |
| `draft_sessions` | draft_id, agent_id, role, input, output, model, tokens, created_at | → draft_documents (audit + cost) |
| `draft_links` | source_draft_id, target_draft_id, link_type (plan_uses_media / research_informs_plan) | → draft_documents ×2 (reference ไม่ copy) |
| `draft_completeness` | draft_id, checklist (JSON: ฟิลจำเป็น × สถานะ), confirmed_by | → draft_documents (completeness gate) |
| `obec_allocator.py` | **service deterministic** (ไม่ใช่ตาราง) — กระจาย OBEC → สัปดาห์ + ให้ครู review | — |

## 11. API (RBAC: teacher)

- `POST /kru/assistant/threads` — สร้างสายงาน/เรื่อง (title + หัวข้อ) — v1: 1 สายต่อเรื่อง
- `POST /kru/assistant/drafts` — สร้างงาน (kind + params + `derived_from_id`/`handoff_fields` ถ้ามี)
- `POST /kru/assistant/drafts/{id}/handoff-preview` — แสดงข้อมูลตั้งต้นที่จะนำเข้า (HITL)
- `POST /kru/assistant/drafts/{id}/draft-part` — ร่างส่วนถัดไป (ทีละส่วน/ทีละบท)
- `POST /kru/assistant/master-plans` + `/allocate` — สร้าง master plan + กระจาย OBEC (review ก่อนร่าง)
- `PUT /kru/assistant/drafts/{id}/parts/{no}` — ครูแก้ส่วน (HITL)
- `POST /kru/assistant/drafts/{id}/complete` — **ตัดจบ** (รัน completeness check)
- `POST /kru/assistant/drafts/{id}/export` — docx (reuse `docx_exporter`)
- `GET /kru/assistant/drafts` — รายการ + filter kind/status/year
- ทุก call บันทึก `draft_sessions` → cost ผ่าน `LLMUsageLog`

## 12. Acceptance Criteria

- [ ] **Wiring จริง:** draft API → orchestrator → `services/llm/` → DB — integration test ผ่าน proxy; `/debate/*` stub ถูกปิด
- [ ] **Master plan:** กระจาย OBEC ด้วย `obec_allocator` (deterministic ตรวจได้) + ครู review ได้ก่อนร่าง
- [ ] **Coherence:** ร่างแบบ batch และทีละแผน ได้ผลเหมือนกัน (อ้าง master เดียวกัน) — ตัวชี้วัดครบไม่ซ้ำ (เทียบ OBEC)
- [ ] **Handoff:** `handoff-preview` แสดงฟิลจากต้นทาง + ครูเลือกได้ → งานใหม่มีข้อมูลตั้งต้นถูกต้อง; provenance ครบ (derived_from/ฟิล/วันที่)
- [ ] **Completeness gate:** คศ.4 unlock เฉพาะเมื่อต้นทาง done + checklist ครบ + ครูยืนยัน
- [ ] **คศ.4 บท 4:** ดึงจาก score DB (เลือกห้อง/ช่วงเวลา) — ไม่มี field ให้กรอกผลเอง
- [ ] **Token budget:** ทุก profile มี limit + test เกิน limit = fail
- [ ] **Benchmark gate ผ่าน** (§9) ก่อนเปิด
- [ ] export docx เปิดได้ + เนื้อหาครบ
- [ ] ข้อมูลจริงมาจาก input ครู/DB — agent ไม่เดา (test ด้วย prompt ที่ไม่มีข้อมูล)

## 13. ประมาณการ (รวม wiring)

| งาน | ประมาณ |
|---|---|
| Debate wiring + token budget + benchmark | ~3 wk (ต้นทุนคงที่ แชร์ทุกงาน) |
| Master plan + obec_allocator + ร่างแผน (batch/ทีละแผน) | ~3–4 wk |
| สื่อ/นวัตกรรม/โครงงาน (standalone + join + handoff) | ~1.5–2 wk |
| คศ.4 (ห่อรวม + ผลจาก score DB + template เกณฑ์) | ~1.5–2 wk |
| **รวม** | **~9–11 wk** (คนเดียว + AI) |

## 14. ADR ที่ต้องเขียน

`ADR-0014-ai-teaching-assistant.md` — ครอบ: deterministic-first, HITL บังคับ, ห้าม agent เดาข้อมูลจริง, DRAFT_PROFILES + budget, **โมเดล "ตัดจบ + handoff" (snapshot ไม่ live link)**, master plan เป็นตัวตั้ง, completeness gate, บันทึกสถานะ stub เดิมที่ถูกแทนที่
