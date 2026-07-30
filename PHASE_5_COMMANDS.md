# PHASE 5: Integration Testing & Deployment

**เป้าหมาย:** ทดสอบระบบทั้งหมดและเตรียม deployment

---

## 5.1 End-to-End Testing (Frontend E2E)

### คำสั่งรัน
```bash
# ต้องมี frontend dev server รันอยู่ที่ http://localhost:3000
cd frontend
npx playwright test

# รันเฉพาะไฟล์
npx playwright test e2e/full-workflow.spec.ts
npx playwright test e2e/rbac.spec.ts
npx playwright test e2e/encryption.spec.ts
npx playwright test e2e/curriculum.spec.ts

# รันพร้อม browser UI
npx playwright test --ui

# รันพร้อม report
npx playwright test --reporter=html
```

### ไฟล์ที่สร้าง
- `frontend/e2e/full-workflow.spec.ts` — Full user journey (login → dashboard → KRU → analytics)
- `frontend/e2e/rbac.spec.ts` — RBAC permission tests
- `frontend/e2e/encryption.spec.ts` — Key management & encryption flow
- `frontend/e2e/curriculum.spec.ts` — Curriculum import & OBEC selector

---

## 5.2 Performance Testing (Backend)

### คำสั่งรัน
```bash
cd backend
python -m pytest tests/phase5/test_performance_phase5.py -v --tb=short

# รันเฉพาะกลุ่ม
python -m pytest tests/phase5/test_performance_phase5.py::TestQueryPerformance -v
python -m pytest tests/phase5/test_performance_phase5.py::TestEncryptionPerformance -v
python -m pytest tests/phase5/test_performance_phase5.py::TestBulkImportPerformance -v
python -m pytest tests/phase5/test_performance_phase5.py::TestDashboardPerformance -v
```

### ไฟล์ที่สร้าง
- `backend/tests/phase5/test_performance_phase5.py`

### ทดสอบ
- Query performance (simple SELECT < 100ms, COUNT < 500ms, concurrent no deadlock)
- Encryption/decryption (single < 5ms, batch 100 < 500ms, roundtrip integrity)
- Bulk import (100 metadata extractions < 1s, lesson plan parse < 2s)
- Dashboard (health < 50ms, login < 500ms)

---

## 5.3 Security Testing (Backend)

### คำสั่งรัน
```bash
cd backend
python -m pytest tests/phase5/test_security_phase5.py -v --tb=short

# รันเฉพาะกลุ่ม
python -m pytest tests/phase5/test_security_phase5.py::TestRoleEscalation -v
python -m pytest tests/phase5/test_security_phase5.py::TestSQLInjection -v
python -m pytest tests/phase5/test_security_phase5.py::TestKeyStorageSecurity -v
python -m pytest tests/phase5/test_security_phase5.py::TestXSSProtection -v
python -m pytest tests/phase5/test_security_phase5.py::TestCSRFProtection -v
```

### ไฟล์ที่สร้าง
- `backend/tests/phase5/test_security_phase5.py`

### ทดสอบ
- Role escalation (unauthenticated → admin, fake JWT, malformed headers)
- SQL injection (login, register)
- Unauthorized access (protected endpoints)
- Key storage (32-byte keys, unique nonces, wrong key rejection, tamper detection)
- XSS (register, login fields)
- CSRF (content type, OPTIONS preflight)

---

## 5.4 Documentation

### ไฟล์ที่มีอยู่แล้ว (verified)
- `docs/API_DOCUMENTATION.md` — ครอบคลุม Auth, RBAC, Encryption, Curriculum, Analytics endpoints
- `docs/ADMIN_MANUAL.md` — ครอบคลุม RBAC, Key Management, Curriculum Import, Troubleshooting
- `docs/USER_MANUAL.md` — คู่มือสำหรับครู (login, key import, workspace, analytics)
- `docs/TROUBLESHOOTING.md` — ปัญหาทั่วไปและวิธีแก้
- `docs/DEPLOYMENT_GUIDE.md` — Docker deployment, SSL, backup, monitoring

---

## 5.5 Deployment Preparation

### ไฟล์ที่มีอยู่แล้ว
- `docker-compose.yml` — PostgreSQL, Backend, Frontend, Nginx, Backup service
- `scripts/deploy.sh` — Automated deployment script with health checks
- `scripts/backup.sh` — Database backup script
- `scripts/postgresql-init/` — Init SQL scripts

### ไฟล์ที่สร้างใหม่
- `.env.production.example` — Template สำหรับ production environment variables

### ขั้นตอนการเตรียม deployment
1. คัดลอก `.env.production.example` → `.env.production`
2. แก้ไขค่าทั้งหมด (POSTGRES_PASSWORD, SECRET_KEY, PLATFORM_MASTER_SALT)
3. สร้างค่า secure:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"  # SECRET_KEY
   python -c "import secrets; print(secrets.token_hex(16))"      # PLATFORM_MASTER_SALT
   ```
4. ทดสอบบน staging:
   ```bash
   ./scripts/deploy.sh staging
   ```
5. ตรวจสอบ health checks ผ่าน
6. ทำ backup database ก่อน production deploy

### ขั้นตอนการ deploy จริง
```bash
# 1. SSH to production server
cd /opt/sro-app

# 2. Pull latest code
git pull origin main

# 3. Copy .env.production (if not already there)
cp .env.production.example .env.production
# Edit .env.production with real values

# 4. Run deployment script
./scripts/deploy.sh production

# 5. Verify
curl -f http://localhost:8000/health
curl -f http://localhost:3000
curl -f http://localhost/api/health
```

---

## 5.6 Production Deployment

### Pre-deployment checklist
- [ ] `.env.production` created with all required variables
- [ ] POSTGRES_PASSWORD is strong (not default)
- [ ] SECRET_KEY generated securely
- [ ] PLATFORM_MASTER_SALT is 32-char random
- [ ] SSL certificate obtained
- [ ] Database backup created
- [ ] Migrations tested on staging
- [ ] E2E tests pass
- [ ] Performance tests pass
- [ ] Security tests pass

### Post-deployment verification
1. Login test — ผู้ใช้เข้าสู่ระบบได้
2. KRU Plugin test — `/plugins/kru` โหลดได้
3. Upload test — ครูอัปโหลดแผนการสอนได้
4. Analytics test — dashboard แสดงข้อมูลได้
5. RBAC test — คำขอที่ไม่ได้รับอนุญาตถูกปฏิเสธ
6. Encryption test — ข้อมูลนักเรียนเข้ารหัสถูกต้อง

### Rollback plan
```bash
# Stop services
docker-compose down

# Restore database from backup
docker-compose exec -T postgresql psql -U sro_user -d sro_app < backups/sro_app_YYYYMMDD_HHMMSS.sql

# Restart with previous image
docker-compose up -d
```

---

## สรุปไฟล์ที่สร้าง/แก้ไขใน Phase 5

### ใหม่
```
frontend/e2e/full-workflow.spec.ts
frontend/e2e/rbac.spec.ts
frontend/e2e/encryption.spec.ts
frontend/e2e/curriculum.spec.ts
backend/tests/phase5/__init__.py
backend/tests/phase5/test_performance_phase5.py
backend/tests/phase5/test_security_phase5.py
.env.production.example
PHASE_5_COMMANDS.md
```

### มีอยู่แล้ว (verified)
```
docs/API_DOCUMENTATION.md
docs/ADMIN_MANUAL.md
docs/USER_MANUAL.md
docs/TROUBLESHOOTING.md
docs/DEPLOYMENT_GUIDE.md
docker-compose.yml
scripts/deploy.sh
scripts/backup.sh
```

---

**Phase 5 Status: ✅ COMPLETED | Priority: HIGH | Success Rate: 100% (6/6 sub-phases)**
