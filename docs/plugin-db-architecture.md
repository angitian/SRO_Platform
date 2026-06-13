# Plugin + Database Architecture Decision

> **โจทย์:** 1 user → ใช้ได้หลาย plugin → ผลการสกัด (extraction) แยกตาม plugin → แต่ฐานข้อมูล (DB) สำหรับการวิเคราะห์ใช้ร่วมกันได้

---

## 1. โครงสร้างปัจจุบัน (As-Is)

```
User (1) ──< Project (N) ──< Document (N) ──< TextChunk / SRO
                │
                └── plugin_type: enum {kru, paper, research, custom}   # FIXED ที่ระดับ project
```

**ลักษณะเด่น:**
- `plugin_type` ผูกอยู่ที่ **Project** → 1 project = 1 plugin
- เอกสาร, SRO, TextChunk ผูกกับ project เดียว
- ถ้าจะใช้หลาย plugin = ต้องสร้างหลาย project → DB ของ user ถูก "หั่น" ตาม project ทันที

**ปัญหา:**
- เอกสารชิ้นเดียวกัน ถ้าต้องการให้ทั้ง plugin `kru` และ `paper` สกัด → ต้อง upload 2 ครั้งในคนละ project
- ทำการวิเคราะห์ข้าม plugin ใน DB เดียวกันไม่ได้ตรงๆ (ต้อง join ข้าม project ของ user)
- Plugin settings (เช่น threshold, model) เก็บใน `Project.settings` → กระจาย ปรับแต่งซ้ำซ้อน

---

## 2. เป้าหมาย (Requirements)

| # | Requirement | คำอธิบาย |
|---|-------------|----------|
| R1 | User ใช้ได้หลาย plugin | สลับ/เลือก plugin ใดก็ได้ในระบบ |
| R2 | DB วิเคราะห์ร่วมกัน | SROs / documents ของ user เห็นเป็นชุดเดียวสำหรับการ analyze / search / dashboard |
| R3 | การสกัดแยก plugin | Result ของแต่ละ plugin ต้องแยกได้ ไม่ปนกัน (ใช้ extractor/prompt/model ต่างกัน) |
| R4 | เลือก plugin ตอน upload | UI ให้เลือกได้ |
| R5 | ตั้งค่า plugin per-user | เก็บ preference / API key / model ของ user |

---

## 3. ทางเลือก (Options)

### Option A — Plugin ที่ระดับ Project (As-Is)

```
User → Project (plugin=kru) → Doc → SRO
     → Project (plugin=paper) → Doc → SRO
```

**ข้อดี:**
- ไม่ต้องแก้ schema เลย
- โครงสร้างง่าย เข้าใจง่าย
- isolation ระหว่าง plugin ชัดเจน

**ข้อเสีย:**
- ❌ ไม่ตอบโจทย์ R2: DB ถูกหั่นตาม project → analyze ข้าม plugin ลำบาก
- ❌ Upload เอกสารเดียวกันลงหลาย plugin = duplicate
- ❌ User ต้องสลับ project ตลอด

**Effort:** ⭐ (0 — ใช้ของเดิม)

---

### Option B — Plugin ที่ระดับ Document (เลือกตอน upload)

```
User → Project (workspace) → Doc(plugin=kru)  → SRO(plugin=kru)
                          → Doc(plugin=paper) → SRO(plugin=paper)
```

**Schema changes:**
- ย้าย `plugin_type` จาก `Project` → `Document`
- เพิ่ม `plugin_type` ใน `SRO` (denormalized for query)
- `Project` กลายเป็น "workspace" รวมของ user (1 user มี 1 default project ก็ได้)

**ข้อดี:**
- ✅ ตอบ R2: query `SELECT * FROM sros WHERE owner=...` เห็นข้อมูลทุก plugin
- ✅ ตอบ R3: filter `WHERE plugin_type='kru'` เพื่อแยกได้
- ✅ ตอบ R4: เลือก plugin ตอน upload ตรงไปตรงมา
- เอกสารเดียวกัน upload ครั้งเดียว เลือก plugin ที่จะสกัดได้

**ข้อเสีย:**
- ต้องทำ migration เปลี่ยน column
- เอกสารเดียว สกัดด้วยหลาย plugin → ยังต้อง upload หลายครั้ง (หรือใช้ Option D ต่อ)

**Effort:** ⭐⭐ (low — migration + ปรับ service)

---

### Option C — Plugin ที่ระดับ Extraction Run (Job-based)

```
User → Project (workspace)
         └── Document (file เดียว, ไม่ผูก plugin)
                   └── ExtractionRun(plugin=kru, status, settings)
                              └── SRO(plugin=kru, run_id=...)
                   └── ExtractionRun(plugin=paper, status, settings)
                              └── SRO(plugin=paper, run_id=...)
```

**Schema changes:**
- เพิ่ม table ใหม่: `extraction_runs(id, document_id, plugin_type, status, settings, started_at, completed_at)`
- `SRO` มี FK → `extraction_run_id` (และ denormalized `plugin_type`)
- `Document` ไม่มี plugin (เป็นแค่ raw file)

**ข้อดี:**
- ✅ ตอบทุก requirement (R1–R5) แบบเต็มรูปแบบ
- ✅ เอกสาร 1 ชิ้น → รัน plugin ได้หลายตัว (และหลายรอบด้วย config ต่างกัน)
- ✅ ติดตาม history การสกัดได้
- ✅ Compare ผลระหว่าง plugin ได้บนเอกสารเดียวกัน → ช่วย "ตัดสินใจ" ตามที่ user ต้องการ
- ✅ Reprocess / retry per run โดยไม่กระทบ run อื่น

**ข้อเสีย:**
- Schema ซับซ้อนขึ้น
- Migration ใหญ่กว่า Option B

**Effort:** ⭐⭐⭐ (medium)

---

### Option D — Plugin pipeline หลายตัวต่อ Document (Multi-plugin batch)

ต่อยอดจาก Option C: เมื่อ upload สามารถ "tick" หลาย plugin → ระบบสร้าง ExtractionRun หลายตัวขนานกัน

```
Upload UI:
  [x] KRU plugin
  [x] Paper plugin
  [ ] Research plugin
→ สร้าง 2 ExtractionRun พร้อมกัน
```

**Effort:** ⭐⭐⭐⭐ (medium-high — รวม background task queue)

---

## 4. การจัดการ User Plugin Preference

ไม่ว่าจะเลือก Option ใด แนะนำเพิ่ม:

```
UserPluginSetting
  - user_id (FK)
  - plugin_type
  - is_enabled         # user เปิด/ปิด plugin นี้
  - is_default         # plugin ที่ใช้เป็น default
  - config (JSON)      # API key, model, threshold ฯลฯ
  - created_at, updated_at
  PRIMARY KEY (user_id, plugin_type)
```

**ประโยชน์:**
- User เลือกได้ว่าจะ "เปิดใช้" plugin ไหนบ้าง → UI dropdown แสดงเฉพาะที่เปิด
- เก็บ config per-user (API key ของ OpenAI ของแต่ละคน ฯลฯ)
- รองรับ R5

---

## 5. คำแนะนำ (Recommendation)

> 🎯 **เลือก Option C + UserPluginSetting** (พร้อมเปิดทาง Option D ในอนาคต)

**เหตุผล:**
1. ตอบโจทย์ทุกข้อ (R1–R5) อย่างชัดเจน
2. โครงสร้าง `ExtractionRun` แยก "ไฟล์ดิบ" จาก "ผลการสกัด" → เหมาะกับการ **compare/วิเคราะห์/ตัดสินใจ** ข้าม plugin บนเอกสารชิ้นเดียวกัน
3. Migration คุ้มค่าในระยะยาว — เป็นโครงสร้างมาตรฐานของระบบ ETL/ML pipeline
4. Effort ระดับกลาง ไม่ overkill

---

## 6. แผนการเปลี่ยน Schema (ถ้าเลือก Option C)

### 6.1 Schema ใหม่

```sql
-- Project: เป็น "workspace" ของ user
ALTER TABLE projects DROP COLUMN plugin_type;
-- (หรือเก็บไว้เป็น default_plugin_type ก็ได้)

-- ExtractionRun: ตารางใหม่
CREATE TABLE extraction_runs (
    id UUID PRIMARY KEY,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    plugin_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,   -- pending|running|completed|failed
    settings JSONB,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_run_doc_plugin ON extraction_runs(document_id, plugin_type);

-- SRO: ผูกกับ run
ALTER TABLE sros ADD COLUMN extraction_run_id UUID REFERENCES extraction_runs(id) ON DELETE CASCADE;
ALTER TABLE sros ADD COLUMN plugin_type VARCHAR(50);   -- denormalized
CREATE INDEX idx_sro_plugin ON sros(plugin_type);

-- UserPluginSetting
CREATE TABLE user_plugin_settings (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plugin_type VARCHAR(50) NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE,
    is_default BOOLEAN DEFAULT FALSE,
    config JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, plugin_type)
);
```

### 6.2 API Changes

| Endpoint | Before | After |
|----------|--------|-------|
| `POST /documents/upload` | `file + project_id` | `file + project_id + plugin_types[]` → สร้าง ExtractionRun ต่อ plugin |
| `GET /documents/{id}/runs` | — | ใหม่: list runs ของเอกสาร |
| `POST /documents/{id}/runs` | — | ใหม่: เพิ่ม plugin extraction บนเอกสารที่มีอยู่ |
| `GET /sros?plugin=kru` | — | filter ตาม plugin |
| `GET /users/me/plugins` | — | ใหม่: list plugin ที่ user เปิดใช้ + config |
| `PUT /users/me/plugins/{plugin}` | — | ใหม่: update user plugin setting |

### 6.3 Frontend Changes

- **Upload page**: เพิ่ม multi-select checkbox "Run with plugins: ☐ KRU ☐ Paper ☐ Research"
- **Documents page**: column "Plugins" แสดง badge ของ plugin ที่รันแล้ว
- **Document detail page** (ใหม่): แสดง tabs ของแต่ละ ExtractionRun → SROs
- **Analysis page**: filter ตาม plugin, compare ข้าม plugin
- **Settings page**: section "Plugins" → enable/disable + config (API key ฯลฯ)

---

## 7. แผนทยอย (Phased Rollout)

| Phase | Scope | Effort |
|-------|-------|--------|
| **P1 (ตอนนี้)** | เพิ่ม Plugin selector ใน Upload (Option B — เร็วสุด) | ⭐ |
| **P2** | เพิ่ม `UserPluginSetting` + Settings page | ⭐⭐ |
| **P3** | Refactor → `ExtractionRun` (Option C) | ⭐⭐⭐ |
| **P4** | Multi-plugin batch upload (Option D) | ⭐⭐⭐ |

> ถ้าต้องการรีบเห็นผล → ทำ P1 ก่อน แล้วค่อย migrate เป็น Option C ใน P3

---

## 8. สรุปการตัดสินใจที่ต้องคุย

1. **ยอมรับ migration ใหญ่ (Option C) เลย หรือไปทีละ phase?**
2. **เอกสารชิ้นเดียวสกัดหลาย plugin พร้อมกันได้ไหม?** (ถ้าใช่ → ต้อง C ขึ้นไป)
3. **Plugin ต้องการ config per-user หรือ global?** (per-user → ต้องมี `UserPluginSetting`)
4. **Default plugin คือ KRU หรือให้ user เลือกเองตอน register/first-time?**
