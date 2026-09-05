# Post-Deploy Action Plan (Beta 1.3 → 1.5)

แผนงานสิ่งที่ต้องปรับ**หลัง** deploy closed beta — รวบรวมจาก security audit, Docker readiness audit,
และผล E2E/Playwright บน Docker stack (41/52 ผ่าน)

**สถานะ:** Beta 1.3 เปิดแบบ invite-only ได้ (ต้องจำกัดผู้ใช้!) — รายการ P0 ต้องเสร็จก่อนขยายผู้ใช้

---

## P0 — ต้องเสร็จก่อนขยายผู้ใช้ (Security)

### 1. Tenant isolation (cross-tenant data access)

| จุด | ความเสี่ยง | ไฟล์ |
|-----|-----------|------|
| `student_performances` stats / longitudinal / bulk | user ใดก็อ่าน/เขียนคะแนนนักเรียนข้าม tenant ได้ถ้ารู้ token | `backend/app/api/v1/student_performances/__init__.py` |
| `ai_narrative_dataset` create / export / list | **global** — ไม่มี owner column, อ่าน/export ได้ทุก tenant | `backend/app/api/v1/ai_narrative_dataset/__init__.py` + `backend/plugins/kru/models.py` (AINarrativeDataset) |
| `analytics` hard-stats / distractor / scatter / cohort | resolve course_id/assessment_id โดยไม่เช็ค ownership + fallback คืนข้อมูล global 50 แถว | `backend/app/api/v1/analytics/_analytics_endpoints.py` + `_analytics_helpers.py` |
| `generate-ai-narrative` | ไม่ผูก student_id กับ composite_token / teacher | `backend/app/api/v1/kru/_score_endpoints.py` |
| `assessment-items/bulk` | IDOR: อัปเดต item ของ tenant อื่นด้วย item_id | `backend/app/api/v1/kru/_assessment_items.py` |
| `extraction-runs` create/retry/sros | ไม่เช็คว่า user เป็นเจ้าของ document/project | `backend/app/api/v1/extraction_runs.py` + `app/services/extraction_service.py` |
| `training-dataset/export` | ดึงเอกสาร consent ทุกรายการ ไม่กรอง owner | `backend/app/api/v1/kru/_training_dataset.py` |
| `admin` teacher-classroom-assignments / schools/{id}/mode / encryption migrate | school_admin จัดการโรงเรียนอื่นได้ | `backend/app/api/v1/admin/__init__.py`, `backend/app/api/v1/encryption/__init__.py` |
| `encryption/school-key/verify` | **ไม่มี auth** — บอกได้ว่า school มี key ไหม | `backend/app/api/v1/encryption/__init__.py` |

**Accept:** ทดสอบ teacher จาก school A อ่าน school B ผ่าน API ตรงไม่ได้ (RBAC + filter) และ endpoint ทั้งหมดมี ownership check

### 2. RLS — ทำให้เป็นกำแพงจริง (ปัจจุบันเป็น defense-in-depth ที่ข้ามได้)

- [ ] `ALTER TABLE ... FORCE ROW LEVEL SECURITY` ทุกตารางที่มี policy
- [ ] App DB role **ไม่เป็น table owner** และไม่มี `BYPASSRLS` (แยก role สำหรับ app)
- [ ] `set_db_user_context` middleware ใน `backend/app/api/middleware/db_context.py` ปัจจุบันเป็น **no-op** — ต้อง inject `app.current_user_id` **และ `app.current_school_id`** ให้ทุก request
- [ ] **Admin school-switching / impersonation (session context):** เมื่อ inject `app.current_school_id` แล้ว ต้องเขียน logic ให้ superadmin/`admin` สลับหรือ impersonate เข้าไปตรวจงานของโรงเรียนใดโรงเรียนหนึ่งได้ — RLS policy ของ admin ต้องอ่าน `current_school_id` ที่ตั้งไว้ (แทนการ bypass ทั้งหมด) เพื่อให้คำสั่ง SQL ของ admin สลับ context ตามโรงเรียนที่เลือกถูกต้อง ดู endpoint ที่เกี่ยวข้อง: `frontend/app/admin/usage/page.tsx`, `frontend/components/admin/usage/UserUsageDrawer.tsx` (ตัวเลือกสลับโรงเรียน)
- [ ] เพิ่ม policy ให้ตารางที่ยังไม่มี: `students`, `assessment_items`, `exam_batches`, `score_analysis_reports`, `ai_narrative_dataset`, `classrooms`, `academic_contexts`, `learning_objectives`, `projects`, `users` (อย่างน้อย role-based), `sros`, `teacher_consents`, `key_migration_logs`
- [ ] Policy `viewer` บน `student_performances` ต้องผูก school/classroom/teacher ไม่ใช่ role อย่างเดียว

### 3. LLM output validation (A08 — data integrity)

- [ ] Pydantic schema (`SROCreate`, `AssessmentItemCreate`, `AIDiagnostic`, `TermSummary`, `AINarrative`) + validate ก่อน write DB
- [ ] Enforce domain constraints: `confidence` 0–1, enums (relationship_type/subject_type/object_type), length limits
- [ ] ตรวจว่า entity อ้างอิง (student/item/objective) มีอยู่จริง + เป็นของ teacher/school นั้น
- [ ] `verify-extraction` ต้องเป็น gate ก่อน persist (`backend/app/api/v1/kru/_extraction_endpoints.py` + `app/services/extraction_service.py`)
- [ ] anonymization แบบ regex อย่างเดียวไม่พอ → ใช้ NER/context-aware + verify หลัง redact; **ห้ามคืน narrative ดิบ** ให้ client (`_score_endpoints.py` generate-ai-narrative)
- [ ] Validate JSON columns (`raw_extracted_json`, `verification_report`, diagnostic/summary JSON)

### 4. Encryption keys / token lifecycle

- [ ] `frontend/lib/keyStorage.ts`: key ใน localStorage เป็น **plaintext** — การเข้ารหัสซ้ำด้วย JS ฝั่ง client ไม่ได้เพิ่มความปลอดภัยจริง (ตัวถอดรหัสอยู่ใน JS ด้วยกัน) → ทางออกเชิงสถาปัตยกรรม: ใช้ **Web Crypto API (`SubtleCrypto`)** สร้างกุญแจแบบ **non-extractable** (`extractable: false`) เก็บใน **IndexedDB** — แม้มี XSS สคริปต์แปลกปลอมก็ export private key ออกมาตรงๆ ไม่ได้ (ต้องผ่าน flow ที่เจาะจง) — หรือหากยังไม่ปรับ ให้เข้มงวด CSP (ปิด `unsafe-eval`/`unsafe-inline` ให้ได้มากที่สุด, จำกัด `connect-src`) และชี้แจง risk ใน docs
- [ ] ถอด token ออกจาก JSON body (เหลือ cookie อย่างเดียว) — ลด XSS surface
- [ ] Refresh token blacklist / rotation — ตอนนี้ logout ไม่ revoke (token ใช้ได้ 7 วันหลัง logout)
- [ ] `xlsx@0.18.5` มี CVE รู้จัก (prototype pollution/ReDoS) — ดูทางเลือก SheetJS CE 0.19.3+ หรือจำกัดไฟล์ที่รับ

---

## P1 — ก่อน GA / v2.0 (Operations)

### 5. Closed-beta operations
- [ ] **ด่วน — `backend/uploads` → Docker Volume (Named/Host volume)** — ทำวันแรกที่ deploy ก่อนให้ครูอัปโหลดจริง: ปัจจุบัน uploads อยู่ใน container (`/app/backend/uploads`) — ถ้า `docker compose down && up` หรือ recreate container เพื่ออัปเดตโค้ด ไฟล์ข้อสอบ (.docx/.pdf) ที่ครูอัปโหลดจะ **หายทันที** → แก้โดยเพิ่ม volume mount ให้ service `backend` (เช่น `sro_uploads:/app/backend/uploads`) + `.dockerignore` ยังกัน uploads ไม่ให้เข้า image ตามเดิม
- [ ] เปลี่ยนรหัส admin (`admin@sro.app`) หลัง login ครั้งแรก (seed password ใช้ครั้งเดียว)
- [ ] ตรวจ `postgresql-backup` service รันจริง: `docker compose logs postgresql-backup` มี dump ทุก 02:00 + ทดสอบ restore 1 ครั้ง
- [ ] `COOKIE_SECURE=true` ยืนยันแล้วตอน deploy บน HTTPS จริง (ค่า default ใน compose)
- [ ] TLS cert renewal: cron/systemd timer `certbot renew --deploy-hook "docker compose restart nginx"`
- [ ] ตั้ง `SENTRY_DSN` / `NEXT_PUBLIC_SENTRY_DSN` — ปัจจุบัน off
- [ ] ตรวจ `frontend/ssl/*.pem` ถูก gitignore + ไม่มี cert หลุดใน repo

### 6. จำกัด surface
- [ ] Trim CORS `allowed_origins` (`settings.py`) — เหลือเฉพาะ domain beta จริง (ตอนนี้มี dev origins: 3005/51097)
- [ ] พิจารณาปิด `/docs` + `/redoc` ใน production (หรือ gate ด้วย DEBUG)
- [ ] `/metrics` ควรให้ scrape ได้เฉพาะ internal (nginx access list)

### 7. Dependency & build hygiene
- [ ] `npm audit` / `pip-audit` ใน CI — ตั้งเกณฑ์ fail ถ้ามี high
- [ ] รักษา lockfile + `npm ci` (แก้แล้ว) + pin `requirements.txt` (แก้แล้ว) — อย่าเผลอกลับเป็น `>=`
- [ ] ลบ `frontend/nginx.conf` เก่า (ถูกแทนที่ด้วย `nginx.conf.tpl`) หลัง review diff

---

## P2 — คุณภาพ (Beta 1.5 → GA)

### 8. E2E: แก้ 12 failures ให้ green (เป้า 52/52)

| spec | สาเหตุ | วิธีแก้ |
|------|--------|--------|
| `upload-audit` B-1/B-2/B-3/C (4 tests) | selector เก่า vs UI ใหม่ (course-first metadata, in-card switcher, score-upload restructure) | อัปเดต locators ให้ตรง UI ปัจจุบัน |
| `curriculum:42` | นับปุ่ม/input ไม่ตรง | อัปเดต assertion |
| `curriculum:72` | console error 2 รายการ (401/403 ของ unauthenticated + RSC prefetch noise) | กรอง `Failed to load resource: ...401/403` + `RSC payload` ในตัวกรอง console |
| `exam-docx:77` | `setInputFiles` ค้างกับ input ใน tab ที่ยังไม่เปิด | สลับ tab ก่อน + `waitForSelector` |
| `obec-selector:80` | redirect หลัง login ไป `/workspace-selector` ที่ regex เก่าไม่ match | เพิ่ม `/workspace-selector` ใน `waitForURL` regex |
| `sro-audit:429` (Flow 5) | dropdown/UI ไม่ตรง | อัปเดต selector |
| `sro-audit:511` (Flow 6) | AI narrative 5-click → request count ≠ 1 (LLM/CSRF ระหว่าง run) | ตรวจ event หลัง fix LLM gate |
| `wave2:120` | full flow วิ่งครบแต่ timeout 120s (LLM extraction ช้า) | เพิ่ม timeout / mock LLM / แยกเป็น integration test |
| `full-workflow:115` | flaky (ผ่านรอบแรก) | rerun / เพิ่ม retry |

**เพิ่มเติม:**
- [ ] รัน webkit + firefox (`npx playwright install firefox`) ก่อน GA
- [ ] CI: เพิ่ม job รัน `playwright.e2e-docker.config.ts` หลัง build images (ปัจจุบัน CI เทสแค่ pytest)

### 9. Performance / robustness
- [ ] ไล่ N+1: endpoints ที่ loop แล้ว query ใน loop (analytics, admin usage)
- [ ] `query.all()` ที่ไม่มี pagination: documents, projects, admin lists
- [ ] Rate limiter: หลัง fix `X-Forwarded-For` แล้ว ทดสอบว่า nginx `limit_req` + backend Redis limiter ทำงานร่วมกัน (login 15/min/IP จริง)
  - _หมายเหตุ: `backend/uploads` → volume ย้ายไปทำที่ P1 §5 แล้ว (ด่วน — กันข้อมูลครูหายตอน recreate container)_

### 10. Code cleanup
- [ ] `backend/app/api/v1/sro.py` เป็น placeholder (PUT/DELETE ตอบ success ปลอม) — implement หรือลบ
- [ ] `user_plugins.py` ใช้ค่าเก่าหลัง `db.refresh` — แก้
- [ ] `_get_or_create_school` / teacher-profile upsert — เพิ่ม `school_id` validation
- [ ] เก็บ ADR สำหรับการตัดสินใจใหม่ (เช่น reconciliation migration pattern, env.py DDL guards)

---

## ตรวจหลัง deploy (วันแรก)

- [ ] `https://<domain>/health/api` → healthy + DB connected
- [ ] login admin + เปลี่ยนรหัสทันที
- [ ] login teacher ทดสอบ + upload เอกสารจริง (docx/pdf) + extraction 1 flow
- [ ] **ทดสอบ uploads volume (P1 §5):** อัปโหลดไฟล์ทดสอบ 1 ไฟล์ → `docker compose restart backend` → ไฟล์ยังอยู่และเปิดดูได้
- [ ] ตรวจ `docker compose ps` ทั้ง 5 services healthy 24 ชม.
- [ ] ดู logs: ไม่มี `InFailedSQLTransactionError` / `Unhandled exception`
- [ ] ยืนยันพอร์ต: เปิดแค่ 80/443 (test จากนอก VPS)
- [ ] ทดสอบ backup/restore 1 รอบ
