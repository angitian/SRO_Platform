# Comprehensive Implementation Plan — แผนการพัฒนาระบบแบบแยกเฟส

> **Purpose:** แผนการพัฒนาแบบรวมทุก feature (RBAC, Anonymization, Curriculum Import, KRU Frontend) พร้อม frontend-backend integration  
> **Created:** 2026-05-24  
> **Status:** Planning  
> **Total Estimated Time:** 4-6 weeks

---

## สรุป Feature ทั้งหมด

| Feature | ความสำคัญ | ความซับซ้อน | Dependencies |
|---|---|---|---|
| **RBAC + School Mode** | 🔴 สูงมาก | กลาง | Foundation สำหรับทุก feature |
| **Student Anonymization (PDPA)** | 🔴 สูงมาก | สูง | ต้องมี RBAC ก่อน |
| **Curriculum Standards Import** | 🟡 กลาง | กลาง | สามารถทำแยกได้ |
| **KRU Frontend Mockup** | 🟡 กลาง | กลาง | ต้องมี backend APIs ก่อน |

---

## แผนการพัฒนาแบบเฟส (Phased Implementation)

### 📋 Phase 1: Foundation & RBAC (Week 1-2)
**เป้าหมาย:** สร้างระบบสิทธิ์และโหมดโรงเรียนเป็นพื้นฐาน

#### 1.1 Database Schema (Day 1-2)
**Backend Tasks:**
- [ ] เพิ่ม `role` column ใน `users` table
- [ ] สร้าง `teacher_classroom_assignments` table
- [ ] เพิ่ม `school_mode_enabled` column ใน `schools` table
- [ ] สร้าง `access_audit_logs` table
- [ ] สร้าง Alembic migration
- [ ] Run migration บน development
- [ ] Seed initial data (admin users, test teachers)

**Files:**
- `backend/alembic/versions/xxx_add_rbac_school_mode.py` (ใหม่)
- `backend/plugins/kru/models.py` (แก้ - เพิ่ม TeacherClassroomAssignment)
- `backend/plugins/kru/schemas.py` (แก้ - เพิ่ม schemas)

#### 1.2 Row-Level Security Policies (Day 3-4)
**Backend Tasks:**
- [ ] Enable RLS บน `student_performances`
- [ ] Enable RLS บน `lesson_plans`
- [ ] Enable RLS บน `assessment_items`
- [ ] Enable RLS บน `learning_objectives`
- [ ] Create policies สำหรับ admin (full access)
- [ ] Create policies สำหรับ school_admin (school-level access)
- [ ] Create policies สำหรับ teacher (classroom-level access)
- [ ] Create policies สำหรับ viewer (read-only)
- [ ] Test policies ด้วย SQL queries
- [ ] Document policies

**SQL Files:**
- `backend/alembic/versions/xxx_enable_rls_policies.sql` (ใหม่)

#### 1.3 API Middleware (Day 5-6)
**Backend Tasks:**
- [ ] สร้าง `backend/app/api/dependencies/rbac.py`
- [ ] Implement `require_role()` dependency
- [ ] Implement `require_school_access()` dependency
- [ ] Implement `require_classroom_access()` dependency
- [ ] Implement `get_current_teacher()` dependency
- [ ] เขียน unit tests สำหรับ RBAC dependencies
- [ ] Update existing endpoints ให้ใช้ RBAC dependencies:
  - `backend/app/api/v1/students.py`
  - `backend/app/api/v1/lesson_plans.py`
  - `backend/app/api/v1/assessments.py`

**Files:**
- `backend/app/api/dependencies/rbac.py` (ใหม่)
- `backend/app/api/v1/students.py` (แก้)
- `backend/app/api/v1/lesson_plans.py` (แก้)
- `backend/app/api/v1/assessments.py` (แก้)

#### 1.4 Admin UI - RBAC Management (Day 7-8)
**Frontend Tasks:**
- [ ] สร้าง `frontend/app/admin/rbac-management.tsx`
- [ ] Implement `UserTable` component (จัดการ users + roles)
- [ ] Implement `TeacherClassroomAssignmentForm` component
- [ ] Implement `SchoolModeSettings` component
- [ ] เชื่อมกับ API endpoints:
  - `GET /api/v1/users`
  - `POST /api/v1/users/{id}/role`
  - `POST /api/v1/teacher-classroom-assignments`
  - `PUT /api/v1/schools/{id}/mode`
- [ ] เพิ่ม error handling และ loading states
- [ ] Test UI ด้วย user journey

**Files:**
- `frontend/app/admin/rbac-management.tsx` (ใหม่)
- `frontend/components/UserTable.tsx` (ใหม่)
- `frontend/components/TeacherClassroomAssignmentForm.tsx` (ใหม่)

**API Endpoints ที่ต้องสร้าง:**
- `GET /api/v1/users` - ดึงรายการ users
- `PUT /api/v1/users/{id}/role` - เปลี่ยน role user
- `POST /api/v1/teacher-classroom-assignments` - assign ครู → ห้อง
- `DELETE /api/v1/teacher-classroom-assignments/{id}` - ลบ assignment
- `PUT /api/v1/schools/{id}/mode` - toggle school mode

#### 1.5 Integration Testing (Day 9-10)
**Testing Tasks:**
- [ ] Test teacher access ใน default mode (เห็นเฉพาะห้องตัวเอง)
- [ ] Test teacher access ใน school mode (เห็นทุกคนในโรงเรียน)
- [ ] Test school admin access (เห็นทุกอย่างในโรงเรียน)
- [ ] Test admin access (เห็นทุกอย่างในทุกโรงเรียน)
- [ ] Test cross-school access (ต้องถูก block)
- [ ] Test audit logging
- [ ] Performance testing (query performance หลังใช้ RLS)
- [ ] Security testing (role escalation, unauthorized access)

---

### 🔐 Phase 2: Student Anonymization & PDPA (Week 2-3)
**เป้าหมาย:** ปกป้องข้อมูลนักเรียนด้วยระบบ encryption และ anonymization

#### 2.1 Database Schema for Encryption (Day 11-12)
**Backend Tasks:**
- [ ] เพิ่ม columns ใน `students` table:
  - `anonymized_id` VARCHAR(50) UNIQUE
  - `encrypted_name` TEXT
  - `encrypted_student_id` TEXT
  - `teacher_id` UUID FK (สำหรับ teacher key mode)
  - `school_encryption_key_version` INTEGER (สำหรับ school key mode)
- [ ] สร้าง `teacher_encryption_keys` table
- [ ] สร้าง `school_encryption_keys` table
- [ ] สร้าง `key_migration_logs` table
- [ ] สร้าง Alembic migration
- [ ] Run migration

**Files:**
- `backend/alembic/versions/xxx_add_encryption_tables.py` (ใหม่)
- `backend/plugins/kru/models.py` (แก้ - เพิ่ม encryption models)

#### 2.2 Encryption Service (Day 13-14)
**Backend Tasks:**
- [ ] สร้าง `backend/app/services/encryption.py`
- [ ] Implement AES-256-GCM encryption/decryption
- [ ] Implement key generation (32 bytes)
- [ ] Implement key hashing (SHA-256)
- [ ] Implement key verification
- [ ] Implement anonymized ID generation (HMAC-SHA256 + Base32)
- [ ] เขียน unit tests สำหรับ encryption service

**Files:**
- `backend/app/services/encryption.py` (ใหม่)
- `backend/tests/test_encryption.py` (ใหม่)

#### 2.3 API Endpoints - Key Management (Day 15-16)
**Backend Tasks:**
- [ ] สร้าง `backend/app/api/v1/encryption/__init__.py`
- [ ] Implement `POST /api/v1/encryption/teacher-key/generate`
- [ ] Implement `POST /api/v1/encryption/teacher-key/verify`
- [ ] Implement `POST /api/v1/encryption/school-key/generate`
- [ ] Implement `POST /api/v1/encryption/school-key/verify`
- [ ] Implement `POST /api/v1/encryption/migrate-to-school-mode`
- [ ] เพิ่ม RBAC dependencies (admin/school_admin only)
- [ ] เขียน integration tests

**Files:**
- `backend/app/api/v1/encryption/__init__.py` (ใหม่)
- `backend/plugins/kru/schemas.py` (แก้ - เพิ่ม encryption schemas)

#### 2.4 Frontend Encryption Library (Day 17-18)
**Frontend Tasks:**
- [ ] สร้าง `frontend/lib/encryption.ts`
- [ ] Implement `ClientEncryption` class:
  - `generateKey()` - สร้าง key ใหม่
  - `importKey()` - import key จาก base64
  - `exportKey()` - export key เป็น base64
  - `encrypt()` - encrypt ข้อมูล (AES-256-GCM)
  - `decrypt()` - decrypt ข้อมูล
  - `generateAnonymizedId()` - สร้างรหัสโคด
- [ ] เขียน unit tests สำหรับ encryption library

**Files:**
- `frontend/lib/encryption.ts` (ใหม่)
- `frontend/__tests__/lib/encryption.test.ts` (ใหม่)

#### 2.5 Frontend Key Storage (Day 19-20)
**Frontend Tasks:**
- [ ] สร้าง `frontend/lib/keyStorage.ts`
- [ ] Implement `KeyStorage` class:
  - `storeTeacherKey()` - เก็บ teacher key ใน localStorage
  - `getTeacherKey()` - ดึง teacher key
  - `storeSchoolKey()` - เก็บ school key
  - `getSchoolKey()` - ดึง school key
  - `removeKey()` - ลบ key
  - `exportKeyFile()` - export key เป็น .key file
  - `importKeyFile()` - import key จาก .key file
- [ ] Test localStorage operations
- [ ] Test key file import/export

**Files:**
- `frontend/lib/keyStorage.ts` (ใหม่)

#### 2.6 Admin UI - Key Management (Day 21-22)
**Frontend Tasks:**
- [ ] สร้าง `frontend/app/admin/key-management.tsx`
- [ ] Implement `TeacherKeyGenerator` component
- [ ] Implement `SchoolKeyGenerator` component
- [ ] Implement `KeyMigrationTool` component
- [ ] Implement `KeyUpload` component (สำหรับครู import key)
- [ ] เชื่อมกับ API endpoints
- [ ] เพิ่ม warnings และ security notices
- [ ] Test key generation workflow
- [ ] Test key migration workflow

**Files:**
- `frontend/app/admin/key-management.tsx` (ใหม่)
- `frontend/components/TeacherKeyGenerator.tsx` (ใหม่)
- `frontend/components/SchoolKeyGenerator.tsx` (ใหม่)
- `frontend/components/KeyMigrationTool.tsx` (ใหม่)

#### 2.7 Student Data Encryption Integration (Day 23-24)
**Backend Tasks:**
- [ ] Update `backend/app/api/v1/students.py`:
  - เพิ่ม encryption ตอน create student
  - เพิ่ม decryption ตอน get student (ถ้ามี key)
  - เพิ่ม anonymized_id generation
- [ ] Update student upload endpoint ให้รองรับ encryption
- [ ] Test encryption/decryption flow
- [ ] Test anonymized ID uniqueness

**Frontend Tasks:**
- [ ] Update student upload form ให้ encrypt ก่อนส่ง
- [ ] Update student display ให้ decrypt ถ้ามี key
- [ ] Add "🔒 Locked" indicator ถ้าไม่มี key
- [ ] Add key upload prompt ถ้าไม่มี key
- [ ] Test full workflow: upload → encrypt → store → decrypt → display

---

### 📚 Phase 3: Curriculum Standards Import (Week 3-4)
**เป้าหมาย:** สร้างท่อเชื่อม import มาตรฐานหลักสูตรจากหน่วยงานภายนอก

#### 3.1 Database Schema (Day 25-26)
**Backend Tasks:**
- [ ] สร้าง `school_curriculum_standards` junction table
- [ ] เพิ่ม `preferred_standards` column ใน `teachers` table
- [ ] เพิ่ม `default_standards` column ใน `schools` table
- [ ] สร้าง Alembic migration
- [ ] Run migration

**Files:**
- `backend/alembic/versions/xxx_add_curriculum_standards.py` (ใหม่)
- `backend/plugins/kru/models.py` (แก้ - เพิ่ม SchoolCurriculumStandard)

#### 3.2 Import Pipeline (Day 27-28)
**Backend Tasks:**
- [ ] สร้าง `backend/plugins/kru/curriculum_importer.py`
- [ ] Implement `CurriculumImporter` class:
  - `parse_obec_csv()` - parse OBEC CSV format
  - `parse_moe_json()` - parse MOE JSON format
  - `sync_obec_api()` - sync จาก OBEC API (placeholder)
  - `validate_duplicate()` - remove duplicates
  - `update_effective_dates()` - ตั้งค่าวันที่มีผล
  - `bulk_insert_to_db()` - bulk insert ลง DB
  - `_map_subject()` - map วิชาภาษาไทย → enum
- [ ] เขียน unit tests สำหรับ parser
- [ ] Test กับ sample CSV/JSON files

**Files:**
- `backend/plugins/kru/curriculum_importer.py` (ใหม่)
- `backend/tests/test_curriculum_importer.py` (ใหม่)

#### 3.3 API Endpoints (Day 29-30)
**Backend Tasks:**
- [ ] สร้าง `backend/app/api/v1/curriculum/__init__.py`
- [ ] Implement `POST /api/v1/curriculum/import/obec`
- [ ] Implement `POST /api/v1/curriculum/import/moe`
- [ ] Implement `GET /api/v1/curriculum/status`
- [ ] Implement `POST /api/v1/curriculum/school-preferences`
- [ ] เพิ่ม RBAC dependencies (admin only)
- [ ] เขียน integration tests

**Files:**
- `backend/app/api/v1/curriculum/__init__.py` (ใหม่)
- `backend/plugins/kru/schemas.py` (แก้ - เพิ่ม curriculum schemas)

#### 3.4 Admin UI - Curriculum Import (Day 31-32)
**Frontend Tasks:**
- [ ] สร้าง `frontend/app/admin/curriculum-import.tsx`
- [ ] Implement `ImportCard` component (แสดง status ของแต่ละ standard body)
- [ ] Implement upload form (drag & drop)
- [ ] Implement `SchoolPreferenceSelector` component
- [ ] เชื่อมกับ API endpoints
- [ ] เพิ่ม progress indicators
- [ ] เพิ่ม error handling
- [ ] Test import workflow

**Files:**
- `frontend/app/admin/curriculum-import.tsx` (ใหม่)
- `frontend/components/ImportCard.tsx` (ใหม่)
- `frontend/components/SchoolPreferenceSelector.tsx` (ใหม่)

#### 3.5 Cron Job for Auto-Sync (Day 33)
**Backend Tasks:**
- [ ] สร้าง `backend/scripts/sync_curriculum_standards.py`
- [ ] Implement sync logic สำหรับ OBEC/MOE APIs
- [ ] ตั้งค่า cron job (ทุกวันอาทิตย์ 02:00)
- [ ] Test sync script
- [ ] Add logging และ error handling

**Files:**
- `backend/scripts/sync_curriculum_standards.py` (ใหม่)

#### 3.6 Integration with KRU (Day 34)
**Backend Tasks:**
- [ ] เชื่อม curriculum standards กับ KRU extraction pipeline
- [ ] Update KRU analysis ให้เทียบกับมาตรฐานที่ import มา
- [ ] Test curriculum alignment check

**Frontend Tasks:**
- [ ] Update Analytics Dashboard ให้แสดง curriculum standards alignment
- [ ] Test dashboard display

---

### 🎨 Phase 4: KRU Frontend Mockup Adaptation (Week 4-5)
**เป้าหมาย:** ปรับปรุง frontend KRU plugin ให้สอดคล้องกับ mockup

#### 4.1 Sidebar Menu (Day 35-36)
**Frontend Tasks:**
- [ ] สร้าง `frontend/components/kru/kru-sidebar.tsx`
- [ ] Implement navigation menu items:
  - 📚 จัดการวิชาเรียน (Courses)
  - 📋 พื้นที่ทำงาน (Workspace)
  - 📊 วิเคราะห์ผลสัมฤทธิ์ (Analytics)
  - 📄 รายงาน (Reports)
- [ ] Implement filter section (collapsible):
  - ปีการศึกษา (multi-select)
  - ภาคเรียน (multi-select)
  - กลุ่มสาระ (dropdown)
  - ห้องเรียน (multi-select)
- [ ] Implement quick stats summary
- [ ] Implement context lock badge
- [ ] Test sidebar navigation
- [ ] Test filter functionality

**Files:**
- `frontend/components/kru/kru-sidebar.tsx` (ใหม่)

#### 4.2 Layout Wrapper (Day 37)
**Frontend Tasks:**
- [ ] สร้าง `frontend/components/kru/kru-layout.tsx`
- [ ] Implement layout structure (sidebar + main content)
- [ ] สร้าง `frontend/app/plugins/kru/layout.tsx`
- [ ] Update existing pages ให้ใช้ layout ใหม่
- [ ] Test responsive design

**Files:**
- `frontend/components/kru/kru-layout.tsx` (ใหม่)
- `frontend/app/plugins/kru/layout.tsx` (ใหม่)
- `frontend/app/plugins/kru/page.tsx` (แก้)

#### 4.3 Course Command Hub (Day 38-39)
**Frontend Tasks:**
- [ ] สร้าง `frontend/components/kru/course-card.tsx`
- [ ] Implement course card ตาม mockup (gradient header, icon, stats)
- [ ] เพิ่ม hover effects
- [ ] แสดงสถิติ: แผนการสอน, ข้อสอบ, คะแนน
- [ ] ปรับ search bar (icon ภายใน input)
- [ ] เพิ่ม filter dropdowns
- [ ] ปรับ modal (backdrop blur, rounded corners)
- [ ] เพิ่ม fields: ประเภทหลักสูตร, ห้องเรียน tags
- [ ] Test course cards
- [ ] Test search and filter

**Files:**
- `frontend/components/kru/course-card.tsx` (ใหม่)
- `frontend/app/plugins/kru/page.tsx` (แก้ - ใช้ course-card)

#### 4.4 Course Workspace - 3-Column Layout (Day 40-41)
**Frontend Tasks:**
- [ ] สร้าง `frontend/components/kru/workspace-tabs.tsx`
- [ ] Implement tab system (Assessment / Performance)
- [ ] ปรับ layout เป็น 3-column:
  - Left (3 cols): เลือกแผนการสอน/ข้อสอบแม่
  - Center (4 cols): อัปโหลดและตั้งค่า
  - Right (5 cols): AI Extraction & ตรวจสอบ
- [ ] สร้าง `frontend/components/kru/hitl-panel.tsx`
- [ ] Implement HITL verification panel
- [ ] เพิ่ม inline live editing panel
- [ ] Test tab switching
- [ ] Test 3-column layout

**Files:**
- `frontend/components/kru/workspace-tabs.tsx` (ใหม่)
- `frontend/components/kru/hitl-panel.tsx` (ใหม่)
- `frontend/app/plugins/kru/workspace/page.tsx` (แก้)

#### 4.5 Analytics Dashboard (Day 42-44)
**Frontend Tasks:**
- [ ] สร้าง `frontend/app/plugins/kru/analytics/page.tsx`
- [ ] Implement analytics sections:
  1. Hard Stats (Mean, SD, Pass Rate, Red Zone)
  2. Bloom Heatmap
  3. Curriculum Standards Alignment
  4. Item Analysis (p-value, r-value)
  5. Behavioral Scatter (Time vs Score)
  6. Assessment Gap
  7. SRO Knowledge Map
  8. Student Table
- [ ] Implement AI Macro Workspace:
  - AI Classroom Summary
  - AI Grade Analysis + Discrepancy Alert
  - Cross-Class Comparison
- [ ] Implement Individual SRO Report
- [ ] เชื่อมกับ API endpoints:
  - `GET /api/v1/analytics/hard-stats`
  - `GET /api/v1/analytics/bloom-heatmap`
  - `GET /api/v1/analytics/curriculum-alignment`
  - `GET /api/v1/analytics/item-analysis`
  - `GET /api/v1/analytics/behavioral-scatter`
  - `GET /api/v1/analytics/assessment-gap`
  - `GET /api/v1/analytics/knowledge-map`
- [ ] Test all analytics sections
- [ ] Test data visualization

**Files:**
- `frontend/app/plugins/kru/analytics/page.tsx` (ใหม่)
- `frontend/components/kru/analytics-dashboard.tsx` (ใหม่)

**API Endpoints ที่ต้องสร้าง:**
- `GET /api/v1/analytics/hard-stats/{course_id}`
- `GET /api/v1/analytics/bloom-heatmap/{course_id}`
- `GET /api/v1/analytics/curriculum-alignment/{course_id}`
- `GET /api/v1/analytics/item-analysis/{assessment_id}`
- `GET /api/v1/analytics/behavioral-scatter/{assessment_id}`
- `GET /api/v1/analytics/assessment-gap/{course_id}`
- `GET /api/v1/analytics/knowledge-map/{course_id}`

#### 4.6 Styles & Theme (Day 45)
**Frontend Tasks:**
- [ ] ปรับ `frontend/tailwind.config.ts`:
  - เพิ่ม custom colors (kru-blue, kru-indigo, kru-emerald, kru-amber, kru-purple)
- [ ] ปรับ `frontend/app/globals.css`:
  - เพิ่ม animations (fadeIn, slideIn)
  - เพิ่ม custom utilities
- [ ] Apply styles ทั้งหมด
- [ ] Test responsive design

**Files:**
- `frontend/tailwind.config.ts` (แก้)
- `frontend/app/globals.css` (แก้)

---

### 🧪 Phase 5: Integration Testing & Deployment (Week 5-6)
**เป้าหมาย:** ทดสอบระบบทั้งหมดและเตรียม deployment

#### 5.1 End-to-End Testing (Day 46-48)
**Testing Tasks:**
- [ ] Test user journey: login → RBAC setup → key generation → student upload → curriculum import → KRU workspace → analytics
- [ ] Test teacher workflow (default mode)
- [ ] Test teacher workflow (school mode)
- [ ] Test school admin workflow
- [ ] Test admin workflow
- [ ] Test encryption/decryption flow
- [ ] Test key migration flow
- [ ] Test curriculum import flow
- [ ] Test all RBAC permissions
- [ ] Test audit logging

**Files:**
- `frontend/e2e/full-workflow.spec.ts` (ใหม่)
- `frontend/e2e/rbac.spec.ts` (ใหม่)
- `frontend/e2e/encryption.spec.ts` (ใหม่)
- `frontend/e2e/curriculum.spec.ts` (ใหม่)

#### 5.2 Performance Testing (Day 49)
**Testing Tasks:**
- [ ] Test query performance หลังใช้ RLS
- [ ] Test encryption/decryption performance
- [ ] Test bulk import performance (curriculum standards)
- [ ] Test dashboard loading performance
- [ ] Optimize ถ้าจำเป็น

#### 5.3 Security Testing (Day 50)
**Testing Tasks:**
- [ ] Test role escalation attacks
- [ ] Test SQL injection ผ่าน RLS
- [ ] Test unauthorized access attempts
- [ ] Test key storage security
- [ ] Test XSS attacks
- [ ] Test CSRF protection
- [ ] Fix security issues

#### 5.4 Documentation (Day 51-52)
**Documentation Tasks:**
- [ ] Update API documentation (`docs/API_DOCUMENTATION.md`)
- [ ] Update admin manual (`docs/ADMIN_MANUAL.md`)
- [ ] Create user manual สำหรับครู
- [ ] Create troubleshooting guide
- [ ] Create deployment guide
- [ ] Document RBAC policies
- [ ] Document encryption architecture
- [ ] Document curriculum import process

**Files:**
- `docs/API_DOCUMENTATION.md` (แก้)
- `docs/ADMIN_MANUAL.md` (แก้)
- `docs/USER_MANUAL.md` (ใหม่)
- `docs/TROUBLESHOOTING.md` (ใหม่)
- `docs/DEPLOYMENT_GUIDE.md` (ใหม่)

#### 5.5 Deployment Preparation (Day 53-54)
**Deployment Tasks:**
- [ ] Review all migrations
- [ ] Backup production database
- [ ] Test migrations บน staging
- [ ] Prepare environment variables
- [ ] Update docker-compose configuration
- [ ] Test deployment บน staging
- [ ] Monitor logs และ errors
- [ ] Fix deployment issues

**Files:**
- `docker-compose.yml` (แก้)
- `.env.production` (แก้)
- `scripts/deploy.sh` (ใหม่)

#### 5.6 Production Deployment (Day 55-56)
**Deployment Tasks:**
- [ ] Schedule deployment window
- [ ] Notify users
- [ ] Run migrations บน production
- [ ] Deploy backend
- [ ] Deploy frontend
- [ ] Verify deployment
- [ ] Monitor for issues
- [ ] Rollback plan ถ้าจำเป็น

---

## สรุปไฟล์ที่ต้องสร้าง/แก้ไข

### Backend Files (ใหม่)
```
backend/alembic/versions/
  - xxx_add_rbac_school_mode.py
  - xxx_enable_rls_policies.sql
  - xxx_add_encryption_tables.py
  - xxx_add_curriculum_standards.py

backend/app/api/dependencies/
  - rbac.py

backend/app/api/v1/
  - encryption/__init__.py
  - curriculum/__init__.py

backend/app/services/
  - encryption.py

backend/plugins/kru/
  - curriculum_importer.py

backend/scripts/
  - sync_curriculum_standards.py

backend/tests/
  - test_encryption.py
  - test_curriculum_importer.py
```

### Backend Files (แก้)
```
backend/plugins/kru/models.py
backend/plugins/kru/schemas.py
backend/app/api/v1/students.py
backend/app/api/v1/lesson_plans.py
backend/app/api/v1/assessments.py
```

### Frontend Files (ใหม่)
```
frontend/lib/
  - encryption.ts
  - keyStorage.ts

frontend/components/kru/
  - kru-sidebar.tsx
  - kru-layout.tsx
  - course-card.tsx
  - workspace-tabs.tsx
  - hitl-panel.tsx
  - analytics-dashboard.tsx

frontend/components/
  - UserTable.tsx
  - TeacherClassroomAssignmentForm.tsx
  - TeacherKeyGenerator.tsx
  - SchoolKeyGenerator.tsx
  - KeyMigrationTool.tsx
  - ImportCard.tsx
  - SchoolPreferenceSelector.tsx

frontend/app/admin/
  - rbac-management.tsx
  - key-management.tsx
  - curriculum-import.tsx

frontend/app/plugins/kru/
  - layout.tsx
  - analytics/page.tsx

frontend/e2e/
  - full-workflow.spec.ts
  - rbac.spec.ts
  - encryption.spec.ts
  - curriculum.spec.ts
```

### Frontend Files (แก้)
```
frontend/app/plugins/kru/page.tsx
frontend/tailwind.config.ts
frontend/app/globals.css
```

### Documentation Files (ใหม่)
```
docs/USER_MANUAL.md
docs/TROUBLESHOOTING.md
docs/DEPLOYMENT_GUIDE.md
```

### Documentation Files (แก้)
```
docs/API_DOCUMENTATION.md
docs/ADMIN_MANUAL.md
```

---

## Dependencies ระหว่าง Features

```
┌─────────────────────────────────────────────────────────────┐
│ Phase 1: RBAC + School Mode (Foundation)                    │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 2: Student Anonymization (Depends on RBAC)            │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 3: Curriculum Import (Can run in parallel with Phase 2)│
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 4: KRU Frontend (Depends on all backend APIs)         │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 5: Integration & Deployment                          │
└─────────────────────────────────────────────────────────────┘
```

---

## Risk Assessment

| Risk | ความเสี่ยง | วิธีลดความเสี่ยง | เฟสที่เกี่ยวข้อง |
|---|---|---|---|
| RLS policies ซับซ้อนเกินไป | กลาง | เริ่มจาก policies ง่ายๆ ก่อน, test ทีละอัน | Phase 1 |
| Performance impact จาก RLS | กลาง | ใช้ indexes ที่เหมาะสม, monitor query performance | Phase 1, 5 |
| Bug ทำให้ข้อมูลรั่ว | สูง | Test อย่างละเอียด, ใช้ audit logging, code review | Phase 1, 2, 5 |
| Key migration ล้มเหลว | สูง | Backup DB ก่อน, test บน staging, rollback plan | Phase 2 |
| Encryption performance | กลาง | Benchmark, optimize ถ้าจำเป็น | Phase 2, 5 |
| Curriculum import format เปลี่ยน | กลาง | เขียน parser ที่ flexible, version control | Phase 3 |
| Frontend-backend API mismatch | กลาง | API documentation ละเอียด, contract testing | Phase 4, 5 |
| Deployment failure | กลาง | Test บน staging, rollback plan, monitoring | Phase 5 |

---

## Success Criteria

### Phase 1: RBAC
- [ ] Admin สามารถเข้าถึงข้อมูลทุกอย่างในทุกโรงเรียนได้
- [ ] School Admin สามารถเข้าถึงข้อมูลทุกอย่างในโรงเรียนตัวเองได้
- [ ] Teacher เข้าถึงได้เฉพาะนักเรียนในห้องที่รับผิดชอบ (default mode)
- [ ] Teacher เข้าถึงได้นักเรียนทุกคนในโรงเรียนเดียวกัน (school mode)
- [ ] Audit logging บันทึกการเข้าถึงทุกครั้ง
- [ ] Performance ไม่ลดลงมากกว่า 10% หลังใช้ RLS

### Phase 2: Anonymization
- [ ] ข้อมูลนักเรียนใน DB เป็น encrypted format
- [ ] Teacher สามารถ decrypt ด้วย key ของตัวเองได้
- [ ] Key migration จาก teacher → school ทำงานได้
- [ ] Key storage ใน browser ปลอดภัย
- [ ] PDPA compliance

### Phase 3: Curriculum Import
- [ ] Admin สามารถ import มาตรฐานจาก CSV/JSON ได้
- [ ] ระบบ validate duplicate และ update ข้อมูลเดิมได้
- [ ] โรงเรียนสามารถเลือกมาตรฐานที่ใช้ได้
- [ ] KRU extraction เทียบกับมาตรฐานที่ import มาได้
- [ ] Dashboard แสดง curriculum alignment ได้ถูกต้อง

### Phase 4: KRU Frontend
- [ ] Sidebar menu ทำงานได้
- [ ] Filter system ทำงานได้
- [ ] 3-column workspace layout แสดงถูกต้อง
- [ ] Analytics dashboard แสดงข้อมูลครบถ้วน
- [ ] UI สวยงามตาม mockup
- [ ] Responsive design

### Phase 5: Integration
- [ ] E2E tests ผ่านทั้งหมด
- [ ] Performance tests ผ่าน
- [ ] Security tests ผ่าน
- [ ] Documentation ครบถ้วน
- [ ] Deployment สำเร็จ

---

## Next Steps

1. **เริ่มจาก Phase 1 Day 1:** สร้าง migration เพิ่ม RBAC tables/columns
2. **ทำตามแผนทีละเฟส:** อย่าข้ามเฟสเพราะ dependencies
3. **Test ทุกเฟส:** อย่าไปต่อจนกว่าจะ test ผ่าน
4. **Document ตลอด:** บันทึกทุกการเปลี่ยนแปลง
5. **Code review:** ให้ทีม review code ก่อน merge

---

## ทรัพยากรเพิ่มเติม

### Dependencies ที่ต้องติดตั้ง
```txt
# backend/requirements.txt
cryptography>=41.0.0  # สำหรับ encryption
pandas>=2.0.0  # สำหรับ parse CSV/JSON
openpyxl>=3.0.0  # ถ้าต้องรองรับ Excel
requests>=2.28.0  # สำหรับ sync API
```

```json
// frontend/package.json
{
  "dependencies": {
    "recharts": "^2.10.0",  // สำหรับ charts
    "lucide-react": "^0.300.0"  // icons (มีอยู่แล้ว)
  }
}
```

### External APIs ที่อาจต้องใช้
- OBEC API (สำหรับ sync มาตรฐาน - ยังไม่มี)
- MOE API (สำหรับ sync มาตรฐาน - ยังไม่มี)

---

## เวลาโดยประมาณรวม

| Phase | Days | Notes |
|---|---|---|
| Phase 1: RBAC | 10 days | Foundation สำคัญมาก |
| Phase 2: Anonymization | 10 days | Security critical |
| Phase 3: Curriculum Import | 6 days | สามารถทำ parallel กับ Phase 2 ได้ |
| Phase 4: KRU Frontend | 11 days | ต้องรอ backend APIs |
| Phase 5: Integration | 11 days | Testing & deployment |
| **Total** | **48 days** | **~7 weeks** (รวม buffer) |

---

## หมายเหตุสำคัญ

- **RBAC เป็น foundation:** ต้องทำก่อนเสมอ
- **Security สำคัญที่สุด:** Anonymization ต้อง test อย่างละเอียด
- **Parallel development:** Phase 2 และ Phase 3 สามารถทำ parallel ได้
- **Frontend ต้องรอ backend:** Phase 4 ต้องรอ Phase 1-3 เสร็จก่อน
- **Testing เยอะมาก:** E2E tests สำคัญมาก
- **Documentation:** อย่าลืม document ทุกอย่าง
- **Rollback plan:** เตรียมไว้สำหรับทุก deployment
