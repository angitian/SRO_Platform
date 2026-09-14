# Feature: Game Engine — 2D Extraction-Shooter Formative Assessment (Gamified Assessment Suite)

> Workstream ใหม่ (**ไม่ใช่** Phase ของ v3.0 School Suite A–H) · **Gate: ต้องเริ่มหลัง Beta 1.5 P0 เสร็จ** (tenant isolation + RLS จริง + LLM validation — ดู `docs/1.5/POST_DEPLOY_ACTION_PLAN.md`)
> หลักการหัวใจ: **4-Tier Decoupling** — Content / Visual / Engine / Analytics แยกจากกัน 100% เปลี่ยนเนื้อหาหรือหน้าตาได้ไม่จำกัด โดยไม่ต้องเจนโค้ดเกมใหม่

## 1. วัตถุประสงค์

แพลตฟอร์ม **Gamified Formative Assessment** ภาษาอังกฤษระดับประถม (ป.1–ป.6, CEFR Pre-A1–A2) ในโมเดล B2B สำหรับโรงเรียนไทย — ไม่ใช่แค่เกมบันเทิง แต่เป็น **Assessment Infrastructure** ที่:

- ผูกรหัสตัวชี้วัด สพฐ. (`obec_indicator_code`) + ระดับ CEFR เข้ากับข้อสอบทุกข้อ
- คัดกรอง "รู้จริง (Mastery)" กับ "เดาสุ่ม (Lucky Guess)" ผ่าน Behavioral Telemetry (latency/hesitation/selection path)
- ส่งออกผลคะแนนตัดเกรดลงเอกสารธุรการ (ปพ.5 / SAR) ได้ — **แบบ config**: default แยกเป็น formative analytics, ครูเลือกให้รวมเข้าปพ.5 ต่อรายการ/ต่อห้องได้
- Offline-First (PWA) รองรับเน็ตโรงเรียนไทยที่กระตุกระหว่างคาบ

**Personas:**

| กลุ่ม | อุปกรณ์ | Interaction |
|---|---|---|
| นักเรียน ป.1–ป.3 (Pre-A1) | Tablet/iPad (touch-first) | Tap-to-move, Auto-aim & auto-shoot, ไม่พิมพ์, คำถามสั้นเน้นเสียง/รูปภาพ |
| นักเรียน ป.4–ป.6 (A1–A2) | PC/Laptop/Tablet | Keyboard+Mouse หรือ Virtual Joystick, ทางเดินมีห้องซอกซอย, รองรับประโยคยาว |
| ครู / school_admin | Desktop | ตั้งห้องเรียน <1 นาที (Zero-Prompt), ควบคุมหน้าจอเด็ก (Master Freeze), ส่งออก ปพ.5 1 คลิก |

## 2. สถานะจริง (ตรวจสอบโค้ด 2026-09-14) — อ่านก่อน

### 2.1 ใช้ร่วมกับระบบหลักได้ ~50% — ฝั่ง "Assessment Backbone" พร้อมใช้ ฝั่ง "Game Experience" สร้างใหม่เกือบทั้งหมด

| Tier | ใช้ร่วมได้ | สรุป |
|---|---|---|
| 1. Content | **~80%** | item bank + extraction + OBEC binding มีครบ — เพิ่ม CEFR/tag/audio/image |
| 2. Visual | **~15%** | มีแค่ที่เก็บไฟล์ — Canva pipeline/theme ต้องสร้างใหม่ |
| 3. Game Engine | **~5%** | มีแค่ `sw.js` พื้นฐาน + `dexie` + `socket.io-client` — backend **ไม่มี WebSocket** |
| 4. Analytics | **~70%** | scoring/analytics/ปพ exporter พร้อม — ไม่มี telemetry/classifier |

### 2.2 ของที่มีแล้ว (ใช้ต่อได้ตรง)

| ของเดิม | ไฟล์ | ใช้ทำอะไร |
|---|---|---|
| `assessment_items` — question_text, question_type_v2, choices JSON, correct_answer, obec_indicator_code, obec_indicators, grade_level, difficulty_label, bloom_level, parent_context (text/table/image), question_body_hash (dedup) | `backend/plugins/kru/models.py:329` | Item bank ของเกม — ตรงกับ schema ข้อสอบใน spec |
| Extraction pipeline (docx → deterministic + LLM verify) | `plugins/kru/document_processor.py`, `extraction_validator.py`, `llm_verifier.py` | ผลิตข้อสอบเข้าคลัง + tag distractor (ต่อ) |
| `kru_assessment_maps` — teacher↔item↔classroom, usage_type, display_order, is_shuffled | `backend/plugins/kru/models.py:919` | **Item pool ต่อห้องเรียน** — เพิ่ม `usage_type="game_run"` |
| `student_performances` — score/max/percentage/composite_token/grade_level/classroom_token/academic_year/subject_code | `backend/plugins/kru/models.py:495` | ปลายทางคะแนน (เมื่อครูเปิดปพ.5 config) |
| Analytics + ปพ exporter | `plugins/kru/analytics_engine.py`, `report_generator.py`, `pdf_exporter.py` | รายงาน mastery/misconception + ปพ.5 |
| Distractor analysis (สถิติ "weak_distractor") | `backend/app/api/v1/analytics/_analytics_endpoints.py:74` | ต่อยอดเป็น misconception report แบบมี diagnostic tag |
| Zero-knowledge student — anonymized_id + encrypted_name + composite_token | `backend/plugins/kru/models.py:440`, `identity_factory.py` | ระบุตัวนักเรียนใน telemetry **โดยไม่มี plaintext ID** |
| RBAC + RLS school-mode | `backend/app/api/dependencies/rbac.py` | ทุก endpoint เกมต้องผ่าน |
| `document_assets` + download endpoint + path guard | `backend/plugins/kru/models.py:791`, `_assessment_items.py:621` | เก็บ asset theme |
| `sw.js` (cache-first พื้นฐาน) + `dexie` (IndexedDB) | `frontend/public/sw.js`, `frontend/lib/lookup-matrix.ts` | ฐานของ Offline-First |

### 2.3 ของที่ไม่มีเลย (ต้องสร้างใหม่)

- **CEFR** — ไม่มี field/table ใดในระบบ (grep = 0 ผลลัพธ์) → ต้องเพิ่ม + สร้าง mapping ป.1–6 → Pre-A1/A1/A2
- **Distractor diagnostic tags** — `choices` เป็น dict ธรรมดา (`{"A": "x"}`) ไม่มีโครงสร้าง tag ต่อ option
- **Telemetry** — ไม่มีตาราง latency/hesitation/selection_path
- **Psychometric classifier** — ไม่มีกลไกแยก Mastery/Lucky Guess
- **Game engine** — ไม่มี Phaser/Pixi, ไม่มี PWA manifest/icon, ไม่มี route ฝั่งนักเรียน
- **Backend realtime** — backend เป็น REST ล้วน (Master Freeze ต้องเพิ่ม WebSocket/SSE)

## 3. สถาปัตยกรรม 4-Tier Decoupling

```
┌────────────────────────────────────────────────────────────────────────┐
│ 1. Content Tier (Parser & Item Bank Engine)                            │
│    Docx Parser -> Regex/LLM Tagging -> assessment_items                │
│    + OBEC indicator + CEFR + distractor diagnostic tags                │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────┴────────────────────────────────────┐
│ 2. Visual Tier (Canva Master Pipeline)                                 │
│    Canva Multi-Page Template -> ZIP -> Client Ingest/Sanitize          │
│    -> game_themes manifest (webp) — ไม่แตะโค้ดเกม                       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────┴────────────────────────────────────┐
│ 3. Core Game Engine (Phaser 3 — HTML5/Canvas, Offline-First PWA)       │
│    Tilemap Navigation -> Interaction Terminals -> Telemetry Capture    │
│    โหลดเนื้อหาจาก Tier 1 + หน้าตาจาก Tier 2 (runtime, ไม่ compile)      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────┴────────────────────────────────────┐
│ 4. Analytics & Psychometrics Tier                                      │
│    Telemetry Stream -> Latency/Distractor Classifier (deterministic)   │
│    -> student_mastery_states -> ปพ.5 Engine (config)                   │
└────────────────────────────────────────────────────────────────────────┘
```

**Mapping กับระบบปัจจุบัน:** ทั้ง 4 Tier อยู่ใต้ plugin architecture (ADR-0001) — เสนอเป็น plugin ใหม่ `plugins/game/` (ลงทะเบียนผ่าน `plugin_registry.py`) ไม่ฝังลง `plugins/kru` เพื่อรักษาขอบเขตการ decoupling; `plugins/kru` ยังเป็นเจ้าของ item bank/student/analytics เดิม

**กฎ decoupling (ต้องตรวจใน code-review):**
- Engine **ไม่ import** โค้ด Content/Visual — โหลดผ่าน JSON manifest (item pool, theme manifest) เท่านั้น
- Visual Tier เปลี่ยนได้โดยไม่ recompile engine (พิสูจน์ด้วย Acceptance G4)
- Content Tier ไม่รู้ว่าข้อสอบจะถูกแสดงเป็นเกมหรือข้อสอบปกติ

## 4. Game Mechanics

### 4.1 Gameplay Loop (ตาม spec)

```
Spawn ──▶ Corridor/Map (Tilemap) ──▶ Zone Patrol (ศัตรูเฝ้าจุดตรวจ 3–8 ตัว/segment)
   │                                     │
   │        Auto-Aim & Fire (อัตโนมัติ — ลดภาระเด็ก ป.1–3) │
   ▼                                     ▼
Strategic Terminals (จุดดักเก็บข้อมูล) ──▶ Extraction (Helipad/Exit Portal)
   ├─ Supply Consoles: เดินชน → หยุดเวลา → คำถาม 1 ข้อ       └─ Final Verification (คำถามปิด Run)
   │    ตอบถูก: สุ่มการ์ดอัปเกรด 3 ใบ (Bullet Speed+20% / Drone / Speed Boost)
   │    ตอบผิด: ไฟลัดวงจร ไม่ได้บัฟ **ไม่หัก HP ตาย** (คงสภาพจิตใจเชิงบวก)
   └─ Security Gates: ประตูไฟฟ้ากั้นทางลัด — ตอบถูกเพื่อปลดล็อก
```

- **1 Run:** 3–5 นาที · เจอคำถาม 5–8 ข้อ · 1 คาบเรียน = 3–4 Runs = นักเรียนสัมผัสข้อสอบ 15–25 ครั้ง
- **Item pool ต่อคาบ:** 25–30 ข้อ (จาก `kru_assessment_maps` ต่อ classroom)
- **Dynamic Distractor:** สุ่มตัวเลือกหลอก 3 ตัวจาก pool 5–6 ตัวต่อข้อ → เล่นซ้ำจำตำแหน่งช้อยส์ไม่ได้
- **Spaced Repetition:** ข้อที่ตอบถูกแล้วพักไว้ (TTL ต่อ Run) · ข้อที่ตอบผิด (หรือ Lucky Guess) วนกลับมาในตู้ถัดไป/Run ถัดไป

### 4.2 Telemetry Capture (ทุก interaction)

ทุกครั้งที่นักเรียนตอบคำถามใน Terminal → capture payload ลง IndexedDB ทันที:

```json
{
  "session_id": "GMS-<uuid>",
  "student_token": "<anonymized_id หรือ composite_token — ห้าม plaintext>",
  "item_id": "<assessment_item_id>",
  "run_number": 1,
  "time_to_first_touch_ms": 1850,
  "total_response_latency_ms": 3420,
  "hesitation_count": 1,
  "selection_path": ["opt_1", "opt_2"],
  "final_selected_id": "opt_2",
  "is_correct": true,
  "device_context": {"platform": "tablet", "viewport_width": 1024, "viewport_height": 768}
}
```

> ⚠️ **PDPA:** spec เดิมใช้ `student_id: "STU_20412"` — **ห้าม** (Zero-Knowledge Student Rule, ADR-0003) เปลี่ยนเป็น `anonymized_id` + `composite_token` ตาม `identity_factory.py`

## 5. Psychometric Classification (Guessing vs Mastery)

### 5.1 สูตรเวลา (ปรับตามวัย — แก้จาก spec เดิม)

$$\text{Estimated Minimum Reading Time } (T_{min}) = \frac{\text{word\_count}}{\text{reading\_rate(grade)}} \times 1000 \text{ ms}$$

| ช่วงชั้น | CEFR | reading_rate (ค่า default, config ได้) |
|---|---|---|
| ป.1–ป.3 | Pre-A1 | **1.5 words/sec** (spec เดิมใช้ 2.5 ตรงๆ — จะตัด ป.1–3 เป็น Lucky Guess หมด) |
| ป.4–ป.6 | A1–A2 | **2.5 words/sec** |

`word_count` คำนวณจาก `question_body` + parent context (อัตโนมัติตอน ingest) — ข้อสอบฟัง/รูปภาพ (audio_mc/image_mc) ไม่ใช้สูตรนี้ (ใช้เกณฑ์ latency แยกที่ config ได้)

### 5.2 สถานะ 4 ประเภท (deterministic-first ตาม ADR-0002)

| สถานะ | เงื่อนไข | ผลทางการศึกษา |
|---|---|---|
| **Lucky Guess** | is_correct == true AND latency < T_min | ตัดทิ้ง: ไม่นับคะแนน, ส่งข้อสอบเดิมกลับเข้าคิว (spaced repetition) |
| **Fluent Mastery** | is_correct == true AND T_min ≤ latency ≤ 6000ms AND hesitation == 0 | คะแนนเต็ม: นับ Mastered ในตัวชี้วัดนั้น |
| **Effortful / Emerging** | is_correct == true AND (latency > 6000ms OR hesitation > 0) | คะแนนระดับผ่าน: ขึ้น flag Needs Fluency Practice |
| **Diagnosed Misconception** | is_correct == false | บันทึก diagnostic tag ของตัวเลือกที่เลือก → แจ้งครูหัวข้อที่เข้าใจผิด |

**Edge cases:** latency=0 → Lucky Guess (บังคับ) · timeout/no-selection → ไม่นับคะแนน + บันทึก `no_response` แยก · ข้อสอบฟัง/ภาพ → ใช้เกณฑ์ config แยก · distractor tag ว่าง → `untagged_misconception` (ไม่ fail pipeline — ลง flag ให้ครูเติม)

**LLM ใช้ได้แค่ช่วย:** สร้าง diagnostic tag ตอน extraction (`llm_verifier` ต่อ) + ครูแก้ได้ผ่าน HITL endpoint — **การตัดสินสถานะเป็น deterministic ล้วน** (ตัดเกรดต้อง audit ได้)

## 6. Student Access & Session Flow (Hybrid)

ระบบปัจจุบันมีเฉพาะ account ครู/admin — **นักเรียนไม่มี user account** และไม่ควรสร้าง (PDPA) → ใช้:

1. **Session code (หลัก):** ครูเลือกห้อง + item pool → `POST /kru/game/sessions` → ได้รหัส 4–6 หลัก → นักเรียนเปิด `/game/<code>` ใส่รหัสเข้าเล่นทันที (Zero-Prompt <1 นาที) — ไม่สร้าง user row, ไม่ต้อง login
2. **Student ID link (เสริม, เล่นที่บ้าน):** ครูให้รหัส + นักเรียน/ผู้ปกครองผูก `student_id` → hash ฝั่ง client เป็น `anonymized_id` (HMAC pattern เดิม) → telemetry ผูกกับนักเรียนได้ แม้ไม่มี account

**Security:**
- Session code หมดอายุตาม `ended_at` + จำกัดจำนวน device/run (config)
- Endpoint `/game/sessions/{code}/telemetry` gate ด้วย session code + origin check — **ไม่เข้า RBAC user model**
- ทุก endpoint ฝั่งครู (`/kru/game/*`) ต้อง `require_school_access`/`require_classroom_access` (ADR-0009)

## 7. Data Model (ใหม่ — Alembic เท่านั้น, ADR-0005)

### 7.1 คอลัมน์เพิ่มใน `assessment_items`

| คอลัมน์ | Type | หมายเหตุ |
|---|---|---|
| `cefr_level` | String(10) | `Pre-A1`/`A1`/`A2` — mapping ป.1–6 ลงตาราง reference + ครูแก้ได้ |
| `word_count` | Integer | คำนวณจาก question_body + parent context (สำหรับ T_min) |
| `distractor_tags` | JSON | `{"B": "Subject-Verb Agreement Confusion", ...}` — tag ต่อ option |
| `audio_url` / `image_url` | Text | สื่อ stimulus (ตอนนี้มีแค่ parent_image_url สำหรับ passage) |
| `interaction_type` | String(20) | `text_mc` / `image_mc` / `audio_mc` |

### 7.2 ตารางใหม่

| ตาราง | คอลัมน์หลัก | FK / Constraint |
|---|---|---|
| `game_sessions` | id, school_id, teacher_id, classroom_id, session_code (unique, 4–6 หลัก), item_pool (JSON), status (`active`/`ended`/`archived`), include_in_papor5 (bool, default false), started_at, ended_at, is_active | → schools, teachers, classrooms |
| `game_telemetry_events` | id, session_id, student_token (anonymized_id/composite_token — **ห้าม plaintext**), assessment_item_id, run_number, time_to_first_touch_ms, total_response_latency_ms, hesitation_count, selection_path (JSON), final_selected_id, is_correct, classification (enum: lucky_guess/fluent_mastery/emerging/misconception/no_response), device_context (JSON), sync_status (`pending`/`synced`), created_at | → game_sessions, assessment_items · **Unique (session_id, student_token, item_id, run_number)** กัน sync ซ้ำ |
| `student_mastery_states` | id, student_id, assessment_item_id, obec_indicator_code, state (enum), attempt_count, consecutive_correct, last_encounter_at, updated_at | → students, assessment_items · Unique (student_id, assessment_item_id) |
| `game_themes` | id, school_id (nullable = shared), teacher_id, name, manifest (JSON — asset key → url), asset_urls (JSON), is_active, created_at | → schools, teachers |

### 7.3 `kru_assessment_maps` (มีอยู่)

- `usage_type` enum + ค่า `game_run` (ปัจจุบันมี `online_exam`)
- + column `include_in_papor5` (bool) — คำตอบ "ทั้งคู่ (config)": default แยก formative, ครูเปิดต่อรายการ/ห้องได้

## 8. งาน Backend

ใหม่เป็น plugin `plugins/game/` (ADR-0001 — register ผ่าน `plugin_registry.py`):

| ไฟล์ | หน้าที่ |
|---|---|
| `psychometrics.py` | Classifier deterministic: T_min ตามวัย + 4 สถานะ + edge cases (§5) |
| `session_service.py` | สร้าง/ปิด session, จ่าย item pool (dynamic distractor + spaced repetition queue) |
| `telemetry_ingest.py` | รับ batch telemetry (idempotent โดย Unique key) → classify → upsert mastery → (ถ้า config) เขียน student_performances |
| `mastery_service.py` | Query mastery matrix ต่อตัวชี้วัด สพฐ. + misconception aggregation |
| `theme_service.py` | Canva ZIP → sanitize → webp → `document_assets` + manifest |

**API (RBAC ทุก endpoint — รายละเอียดล็อกใน architecture-review):**

| Endpoint | สิทธิ์ | หน้าที่ |
|---|---|---|
| `POST /kru/game/sessions` | teacher/school_admin | สร้าง session + session_code (Zero-Prompt) |
| `GET /kru/game/sessions/{id}/pool` | teacher (scope classroom) | จ่าย item pool + dynamic distractor |
| `POST /kru/game/sessions/{id}/freeze` / `unfreeze` | teacher | Master Freeze — ทุก device หยุดทันที |
| `POST /game/sessions/{code}/telemetry` | session-code gate (ไม่ใช่ user) | batch ingest telemetry (offline sync) |
| `GET /kru/game/analytics/{classroom_id}/mastery` | teacher | Mastery matrix ต่อตัวชี้วัด |
| `GET /kru/game/analytics/{classroom_id}/misconceptions` | teacher | รายงาน diagnostic tag (ต่อ distractor-analysis เดิม) |
| `POST /kru/game/themes` | teacher | อัปโหลด Canva ZIP → theme |
| `PUT /kru/assessment-items/{id}/distractor-tags` | teacher (owner) | HITL แก้ diagnostic tag |

**Master Freeze:** backend ยังเป็น REST ล้วน (CODEBASE_MAP §4) → ต้องเพิ่ม **WebSocket (socket.io — frontend มี client แล้ว)** หรือ SSE: ส่งคำสั่ง freeze ไปยัง session room → ทุก device (Phaser) รับแล้วหยุดเกมชั่วคราว + แสดง overlay ครูสั่ง

**ปพ.5 hook:** เมื่อ session `include_in_papor5=true` และจบ session → batch เขียน `student_performances` (เฉพาะ Fluent Mastery + Effortful/Emerging — **ตัด Lucky Guess**) + log ลง audit — reuse `report_generator.py`/`pdf_exporter.py` เดิม

## 9. Frontend

**Dependency ใหม่:** `phaser@^3.80` (tilemap/tween สมบูรณ์ — แนะนำเหนือ Pixi ที่ต้องประกอบเอง), `jszip`

| งาน | รายละเอียด |
|---|---|
| `app/game/[session_code]/page.tsx` | หน้าเกมฝั่งนักเรียน — ใส่ code, เลือกผูก student ID (optional), canvas Phaser; **ไม่ต้อง login** |
| `app/plugins/kru/game/*` | ครู: session launcher (เลือกห้อง+pool → ได้ code), live board (progress + freeze), themes manager |
| `components/game/` | `PhaserGame` (canvas host), `TerminalDialog` (UI คำถาม — ใหญ่/อ่านง่าย ป.1–3), `Hud`, `TeacherLiveBoard`, `ThemeUploader` |
| PWA | `manifest.webmanifest` + icons + `sw.js` v2 (pre-cache engine + assets แบบ versioned) — ต่อ `service-worker-register.tsx` |
| Offline queue | Dexie `game-telemetry-queue` (pattern จาก `lib/lookup-matrix.ts`) + background sync |
| types | `frontend/types/game.ts` — ตรง Pydantic (AGENTS ข้อ 5) |

**Game engine (Phaser):** tilemap corridor + auto-aim/fire + terminal interaction + extraction portal; โหลด item pool + theme manifest แบบ runtime; เล่นแบบ client-side 100%

## 10. Visual Asset Pipeline (Canva)

**Canva Master Template** — หน้าคงที่, ตั้งชื่อ Page ให้ตรง Asset Key:

| Asset Key | ขนาด |
|---|---|
| `bg_level_floor` | 1920×1080 |
| `bg_level_wall` | 512×512 seamless tile |
| `player_sprite` | 256×256 transparent PNG |
| `enemy_patrol` | 256×256 transparent PNG |
| `terminal_interactive` | 256×256 transparent PNG |
| `ui_dialog_card` | 800×400 PNG |

**Flow:** ครู export ZIP (PNG transparent) → frontend `jszip` แยกไฟล์ **ในเครื่องครู** (client-side) → validate: มีครบ asset key + ตรวจ aspect ratio → compress เป็น `.webp` (canvas) → **Instant 2D Mockup Preview** ให้ครูดูความชัดเจน/สีสันก่อนบันทึก → อัปโหลด `POST /kru/game/themes` → ผูก `game_themes` → ครูเลือก theme ต่อ session ได้ทันที **โดยไม่แตะโค้ดเกม** (พิสูจน์ decoupling)

## 11. Offline-First (Thai School Context)

ตาม spec §8 — ต่อจากของเดิมที่มี:

- **Pre-caching:** ครั้งแรกที่เครื่องต่อเน็ต → `sw.js` v2 โหลด game engine + canvas framework + visual assets เก็บ Cache Storage (versioned)
- **Session start:** ก่อนเริ่มคาบ ดาวน์โหลดเฉพาะ `item_pool` JSON (~15–30 KB)
- **Execution:** เกมรัน client-side 100% — เน็ตกระตุกระหว่างเล่นไม่มีผล
- **Persistence:** ทุก telemetry event เขียน IndexedDB (Dexie) **ทันที** ก่อนส่ง
- **Background Sync:** เมื่อเน็ตเสถียร → ส่ง batch ขึ้น `POST /game/sessions/{code}/telemetry` — idempotent ด้วย Unique (session_id, student_token, item_id, run_number) → เน็ตล่มระหว่าง sync ไม่สูญ/ไม่ซ้ำ

## 12. Acceptance Criteria (แยกตามเฟส)

| เฟส | เกณฑ์ผ่าน |
|---|---|
| **G1 Data Foundation** | ส่ง telemetry JSON จำลอง → classification 4 สถานะถูกต้อง (รวม edge: latency=0, timeout) + mastery ต่อ indicator — **ทดสอบได้โดยยังไม่มีเกม** (พิสูจน์ "Assessment Infrastructure") |
| **G2 Game Engine Core** | 1 run จบ 3–5 นาที (5–8 ข้อ); เล่น 3–4 runs; ตอบผิดไม่ตาย; telemetry ครบ schema ทุก interaction |
| **G3 Session + Offline-First** | ครูสร้าง session <1 นาที; ใส่ code เข้าเล่นได้; ตัดเน็ตเล่นต่อได้; ต่อเน็ต sync ไม่สูญ/ไม่ซ้ำ |
| **G4 Visual Pipeline** | อัปโหลด Canva ZIP → เล่นด้วย theme ใหม่ได้ **ไม่แตะโค้ดเกม** (code-review ยืนยัน zero import ระหว่าง tier) |
| **G5 Live Control + Reporting** | Freeze 1 คลิก = ทุก device หยุด; misconception report ต่อตัวชี้วัด สพฐ.; ปพ.5 export ตาม config (ตัด Lucky Guess) |
| **Cross-cutting** | ตารางเกมทุกตารางมี RLS policy + scope filter; UUID both-format ทุก query (ADR-0004); ทดสอบผ่าน proxy :3000 (ADR-0006); ไฟล์ใหม่ ≤600 บรรทัด; Pydantic ↔ TS types ตรง |

## 13. ประมาณการ

| เฟส | ขอบเขต | ประมาณการ |
|---|---|---|
| G1 | schema + classifier + ingest + mastery | ~2–3 wk |
| G2 | Phaser + tilemap + terminals + item pool | ~4–6 wk |
| G3 | PWA + session flow + offline sync | ~2–3 wk |
| G4 | Canva pipeline + theme | ~1–2 wk |
| G5 | WebSocket freeze + live board + ปพ.5 hook | ~2–3 wk |
| **รวม** | | **~11–17 wk** (คนเดียว + AI) |

## 14. ADR ที่ต้องเขียน

**`ADR-0014-game-engine-suite.md`** (พร้อมโค้ดใน PR แรกของ G1) — ล็อก:
- 4-Tier Decoupling: plugin ใหม่ `plugins/game/` (ไม่ฝังใน `plugins/kru`), engine โหลดผ่าน JSON manifest เท่านั้น
- Session-code auth: นักเรียนไม่ใช่ `users` — game-session token แยก, ไม่สร้าง user row
- Telemetry schema + deterministic classification (T_min ตามวัย, 4 สถานะ) — เกณฑ์ตัดเกรดต้อง audit ได้; LLM แค่ช่วย tag
- ปพ.5 config policy: default formative, `include_in_papor5` ต่อ item/classroom, ตัด Lucky Guess เสมอ

**Deferred (ตัดออกจากรอบแรก):** student accounts เต็มรูปแบบ · AI adaptive difficulty · multiplayer/PvP · B2G province analytics · อัปเดต `docs/v2/README.md`/`PLAN.md` + CODEBASE_MAP (ทำเมื่อเริ่ม implement จริง)

---

*สร้าง: 2026-09-14 · อิงความเข้ากันได้จากโค้ดจริง (ดู §2) · ผ่าน architecture-review + pdpa-compliance ก่อนเริ่ม G1*
