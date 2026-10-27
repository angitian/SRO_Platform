---
name: phase-5-integration-deployment
description: Phase 5: Integration Testing & Deployment - ทดสอบระบบทั้งหมดและเตรียม deployment
---

# Phase 5: Integration Testing & Deployment

## Overview
ทดสอบระบบทั้งหมด (E2E, Performance, Security) และเตรียม deployment ไปยัง production

## Prerequisites
- Phase 1-4 เสร็จสมบูรณ์
- ทุก feature ทำงานได้ใน development
- Code review ผ่าน

---

## Step 0: Pre-flight — ตรวจสอบ Router Registration (ก่อน Testing ทั้งหมด)

Phase 1-4 สร้าง routers ใหม่ 4 ตัว ที่ **ยังไม่ได้ register** ใน `backend/app/api/router.py` — ต้องเพิ่มก่อน รันtest ไม่เช่นนั้นจะได้ 404 ทุก endpoint

### 0.1 อัปเดต `backend/app/api/router.py`

เพิ่ม imports และ `include_router` ต่อจาก existing routers:

```python
# เพิ่ม imports
from app.api.v1.admin import router as admin_router
from app.api.v1.encryption import router as encryption_router
from app.api.v1.curriculum import router as curriculum_router
from app.api.v1.analytics import router as analytics_router

# เพิ่มใน v1_router (ต่อจาก include_router ที่มีอยู่)
v1_router.include_router(admin_router, prefix="/admin", tags=["admin"])
v1_router.include_router(encryption_router, prefix="/encryption", tags=["encryption"])
v1_router.include_router(curriculum_router, prefix="/curriculum", tags=["curriculum"])
v1_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
```

### 0.2 ตรวจสอบ import ไม่ error
```bash
cd backend
python -c "
from app.api.router import v1_router
import app.api.v1.admin
import app.api.v1.encryption
import app.api.v1.curriculum
import app.api.v1.analytics
print('All routers import OK')
"
```

### 0.3 ตรวจสอบ endpoints ผ่าน Swagger
```bash
cd backend
# จำกัด --reload-dir เฉพาะเพื่อไม่ให้ reload ตอน SQLite WAL files
uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system
# เปิด http://localhost:8000/docs
# ต้องเห็น sections: admin, encryption, curriculum, analytics (นอกจาก kru, auth, users ที่มีอยู่แล้ว)
```

### 0.4 Checklist ก่อนไป Step 1
- [ ] `/api/v1/admin/users` → 200 (ด้วย admin token)
- [ ] `/api/v1/encryption/teacher-key/generate` → 200
- [ ] `/api/v1/curriculum/status` → 200
- [ ] `/api/v1/analytics/hard-stats/{id}` → 200 หรือ 404 (not 405/500)
- [ ] `frontend/lib/api.ts` สร้างแล้ว (Phase 0 Step 9)

---

## Step 1: End-to-End Testing (Day 46-48)

### 1.1 สร้าง E2E Test Framework
ติดตั้ง Playwright ถ้ายังไม่มี:

```bash
cd frontend
npm install -D @playwright/test
npx playwright install
```

### 1.2 สร้าง Full Workflow Test
สร้าง `frontend/e2e/full-workflow.spec.ts`:

```typescript
import { test, expect } from '@playwright/test';

test.describe('Full User Workflow', () => {
  test('complete teacher workflow', async ({ page }) => {
    // Login
    await page.goto('/login');
    await page.fill('input[name="email"]', 'teacher@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    
    // Navigate to KRU plugin
    await page.goto('/plugins/kru');
    await expect(page.locator('h1')).toContainText('KRU Plugin');
    
    // Navigate to courses
    await page.click('text=จัดการวิชาเรียน');
    await expect(page.locator('h1')).toContainText('จัดการวิชาเรียน');
    
    // Select a course
    await page.click('.course-card:first-child');
    
    // Navigate to workspace
    await page.click('text=พื้นที่ทำงาน');
    await expect(page.locator('h1')).toContainText('พื้นที่ทำงาน');
    
    // Upload file
    await page.setInputFiles('input[type="file"]', 'test-files/lesson-plan.pdf');
    
    // Verify extraction
    await expect(page.locator('.hitl-panel')).toBeVisible();
    
    // Navigate to analytics
    await page.click('text=วิเคราะห์ผลสัมฤทธิ์');
    await expect(page.locator('h1')).toContainText('วิเคราะห์ผลสัมฤทธิ์');
    
    // Verify analytics sections
    await expect(page.locator('.hard-stats')).toBeVisible();
    await expect(page.locator('.bloom-heatmap')).toBeVisible();
    await expect(page.locator('.curriculum-alignment')).toBeVisible();
  });
});
```

### 1.3 สร้าง RBAC Test
สร้าง `frontend/e2e/rbac.spec.ts`:

```typescript
import { test, expect } from '@playwright/test';

test.describe('RBAC Testing', () => {
  test('teacher cannot access other school data', async ({ page }) => {
    // Login as teacher from School A
    await page.goto('/login');
    await page.fill('input[name="email"]', 'teacher-school-a@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    
    // Try to access School B data
    await page.goto('/api/v1/students/school/school-b-id');
    await expect(page.locator('text=403')).toBeVisible();
  });

  test('school admin can access all school data', async ({ page }) => {
    // Login as school admin
    await page.goto('/login');
    await page.fill('input[name="email"]', 'school-admin@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    
    // Access school data
    await page.goto('/api/v1/students/school/school-a-id');
    await expect(page.locator('text=200')).toBeVisible();
  });

  test('admin can access all data', async ({ page }) => {
    // Login as admin
    await page.goto('/login');
    await page.fill('input[name="email"]', 'admin@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    
    // Access any school data
    await page.goto('/api/v1/students/school/any-school-id');
    await expect(page.locator('text=200')).toBeVisible();
  });
});
```

### 1.4 สร้าง Encryption Test
สร้าง `frontend/e2e/encryption.spec.ts`:

```typescript
import { test, expect } from '@playwright/test';

test.describe('Encryption Testing', () => {
  test('student data is encrypted in database', async ({ page }) => {
    // Upload student data
    await page.goto('/admin/students/upload');
    await page.setInputFiles('input[type="file"]', 'test-files/students.csv');
    await page.click('button:has-text("Upload")');
    
    // Verify encryption
    await page.goto('/api/v1/students');
    const response = await page.evaluate(() => fetch('/api/v1/students').then(r => r.json()));
    
    // Check that names are encrypted
    expect(response[0].name).not.toBe('Real Name');
    expect(response[0].encrypted_name).toBeDefined();
  });

  test('decryption works with correct key', async ({ page }) => {
    // Import key
    await page.goto('/admin/key-management');
    await page.click('text=Import Key');
    await page.setInputFiles('input[type="file"]', 'test-keys/teacher.key');
    await page.click('button:has-text("Import")');
    
    // View students
    await page.goto('/plugins/kru/students');
    
    // Verify names are decrypted
    await expect(page.locator('text=Real Student Name')).toBeVisible();
  });
});
```

### 1.5 สร้าง Curriculum Test
สร้าง `frontend/e2e/curriculum.spec.ts`:

```typescript
import { test, expect } from '@playwright/test';

test.describe('Curriculum Import Testing', () => {
  test('admin can import curriculum standards', async ({ page }) => {
    // Login as admin
    await page.goto('/login');
    await page.fill('input[name="email"]', 'admin@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    
    // Navigate to curriculum import
    await page.goto('/admin/curriculum-import');
    
    // Upload OBEC file
    await page.setInputFiles('input[type="file"]', 'test-files/obec-standards.csv');
    await page.click('button:has-text("Import")');
    
    // Verify import
    await expect(page.locator('text=Import successful')).toBeVisible();
    await expect(page.locator('.import-card').first()).toContainText('OBEC');
  });

  test('curriculum alignment is calculated correctly', async ({ page }) => {
    // Navigate to analytics
    await page.goto('/plugins/kru/analytics');
    
    // Check curriculum alignment section
    await expect(page.locator('.curriculum-alignment')).toBeVisible();
    await expect(page.locator('text=85%')).toBeVisible();
  });
});
```

### 1.6 Run E2E Tests
```bash
cd frontend
npx playwright test
```

### 1.7 View Test Report
```bash
npx playwright show-report
```

---

## Step 2: Performance Testing (Day 49)

### 2.1 Install Performance Tools
```bash
cd backend
pip install locust pytest-benchmark
```

### 2.2 สร้าง Load Test
สร้าง `backend/tests/load_test.py`:

```python
from locust import HttpUser, task, between

class SROUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # Login
        response = self.client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "password"
        })
        self.token = response.json()["access_token"]
    
    @task(3)
    def get_courses(self):
        self.client.get("/api/v1/courses", headers={
            "Authorization": f"Bearer {self.token}"
        })
    
    @task(2)
    def get_students(self):
        self.client.get("/api/v1/students", headers={
            "Authorization": f"Bearer {self.token}"
        })
    
    @task(1)
    def get_analytics(self):
        self.client.get("/api/v1/analytics/hard-stats/course-id", headers={
            "Authorization": f"Bearer {self.token}"
        })
```

### 2.3 Run Load Test
```bash
cd backend
locust -f tests/load_test.py --host=http://localhost:8000
```

### 2.4 Benchmark Database Queries
สร้าง `backend/tests/test_query_performance.py`:

```python
import pytest
import time
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config.database import AsyncSessionLocal
from plugins.kru.models import Student, StudentPerformance

# หมายเหตุ: Depends() ใช้ได้แค่ใน FastAPI routes — pytest ใช้ fixture แทน

@pytest.fixture
async def db_session():
    async with AsyncSessionLocal() as session:
        yield session
        await session.rollback()

@pytest.mark.asyncio
async def test_student_query_performance(db_session: AsyncSession):
    """Test student query performance with RLS"""
    start = time.time()
    result = await db_session.execute(
        select(Student).where(Student.school_id == "test-school-id")
    )
    _ = result.scalars().all()
    query_time = time.time() - start
    assert query_time < 0.5, f"Query too slow: {query_time:.3f}s"

@pytest.mark.asyncio
async def test_analytics_query_performance(db_session: AsyncSession):
    """Test analytics query performance"""
    start = time.time()
    result = await db_session.execute(
        select(StudentPerformance).where(StudentPerformance.lesson_plan_id == "test-course-id")
    )
    _ = result.scalars().all()
    query_time = time.time() - start
    assert query_time < 1.0, f"Analytics query too slow: {query_time:.3f}s"
```

### 2.5 Run Performance Tests
```bash
cd backend
pytest tests/test_query_performance.py -v
```

### 2.6 Optimize if Necessary
ถ้า performance ไม่ผ่าน:
- เพิ่ม indexes
- Optimize queries
- Use caching (Redis)
- Add query result caching

---

## Step 3: Security Testing (Day 50)

### 3.1 Install Security Tools
```bash
cd backend
pip install bandit safety
```

### 3.2 Run Security Scans
```bash
# Python security scan
bandit -r backend/

# Dependency vulnerability check
safety check

# Frontend security
cd frontend
npm audit
```

### 3.3 Test Role Escalation
สร้าง `backend/tests/test_security.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

# หมายเหตุ: FastAPI app ใช้ async lifespan — ต้องใช้ httpx.AsyncClient ไม่ใช่ TestClient


async def _login(client: AsyncClient, email: str, password: str) -> str:
    response = await client.post("/api/v1/auth/login",
                                  json={"email": email, "password": password})
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_teacher_cannot_become_admin():
    """Test that teacher cannot escalate to admin"""
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as client:
        token = await _login(client, "teacher@example.com", "password")
        response = await client.put(
            "/api/v1/admin/users/teacher-id/role",
            headers={"Authorization": f"Bearer {token}"},
            json={"role": "admin"}
        )
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_cross_school_access_blocked():
    """Test that teacher cannot access other school data"""
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as client:
        token = await _login(client, "teacher-school-a@example.com", "password")
        response = await client.get(
            "/api/v1/students/school/school-b-id",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403
```

### 3.4 Test SQL Injection
```python
@pytest.mark.asyncio
async def test_sql_injection_protection():
    """Test that SQL injection is prevented"""
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as client:
        response = await client.get("/api/v1/students?classroom=' OR '1'='1")
        assert response.status_code in (400, 422)
```

### 3.5 Test XSS Protection
```python
@pytest.mark.asyncio
async def test_xss_protection():
    """Test that XSS is prevented"""
    malicious_input = "<script>alert('xss')</script>"
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as client:
        response = await client.post("/api/v1/students", json={
            "name": malicious_input,
            "student_id": "STD001"
        })
        assert response.status_code == 400 or "<script>" not in response.text
```

### 3.6 Run Security Tests
```bash
cd backend
pytest tests/test_security.py -v
```

### 3.7 Fix Security Issues
แก้ไข security issues ที่พบ:
- Sanitize user inputs
- Use parameterized queries
- Implement CSRF protection
- Add rate limiting
- Enable HTTPS only

---

## Step 4: Documentation (Day 51-52)

### 4.1 Update API Documentation
แก้ไข `docs/API_DOCUMENTATION.md`:

```markdown
# API Documentation

## Authentication
POST /api/v1/auth/login
- Request: { email, password }
- Response: { access_token, token_type }

## RBAC Endpoints
GET /api/v1/admin/users
PUT /api/v1/admin/users/{id}/role
POST /api/v1/teacher-classroom-assignments
PUT /api/v1/schools/{id}/mode

## Encryption Endpoints
POST /api/v1/encryption/teacher-key/generate
POST /api/v1/encryption/teacher-key/verify
POST /api/v1/encryption/school-key/generate
POST /api/v1/encryption/migrate-to-school-mode

## Curriculum Endpoints
POST /api/v1/curriculum/import/obec
POST /api/v1/curriculum/import/moe
GET /api/v1/curriculum/status
POST /api/v1/curriculum/school-preferences

## Analytics Endpoints
GET /api/v1/analytics/hard-stats/{course_id}
GET /api/v1/analytics/bloom-heatmap/{course_id}
GET /api/v1/analytics/curriculum-alignment/{course_id}
```

### 4.2 Create User Manual
สร้าง `docs/USER_MANUAL.md`:

```markdown
# User Manual - SRO App V2

## For Teachers

### Getting Started
1. Login with your email and password
2. Navigate to KRU Plugin
3. Import your encryption key (first time only)

### Managing Courses
1. Go to "จัดการวิชาเรียน"
2. Click "สร้างวิชาใหม่"
3. Fill in course details
4. Save

### Uploading Lesson Plans
1. Go to "พื้นที่ทำงาน"
2. Select a course
3. Upload lesson plan file
4. Review AI extraction
5. Confirm and save

### Viewing Analytics
1. Go to "วิเคราะห์ผลสัมฤทธิ์"
2. Select a course
3. View hard stats, Bloom heatmap, curriculum alignment

## For School Admins

### Managing Teachers
1. Go to Admin Panel
2. Navigate to RBAC Management
3. Assign teachers to classrooms
4. Set school mode preferences

### Managing Curriculum Standards
1. Go to Admin Panel
2. Navigate to Curriculum Import
3. Upload standards file (OBEC/MOE)
4. Set school preferences

## For Admins

### Managing Users
1. Go to Admin Panel
2. Navigate to RBAC Management
3. Create/edit users
4. Assign roles

### Key Management
1. Go to Admin Panel
2. Navigate to Key Management
3. Generate teacher/school keys
4. Migrate keys when enabling school mode
```

### 4.3 Create Troubleshooting Guide
สร้าง `docs/TROUBLESHOOTING.md`:

```markdown
# Troubleshooting Guide

## Common Issues

### Cannot decrypt student data
**Problem:** Student names show as "🔒 Locked"
**Solution:**
1. Check if encryption key is imported
2. Go to Key Management
3. Import your teacher key file
4. Refresh the page

### Cannot access other classrooms
**Problem:** Teacher cannot see students in other classrooms
**Solution:**
1. Check if school mode is enabled
2. Contact school admin to enable school mode
3. Or ask admin to assign you to additional classrooms

### Curriculum import fails
**Problem:** Error when importing curriculum standards
**Solution:**
1. Check file format (CSV for OBEC, JSON for MOE)
2. Verify file encoding (UTF-8)
3. Check required columns exist
4. Contact admin if issue persists

### Analytics not loading
**Problem:** Analytics dashboard shows no data
**Solution:**
1. Check if course has student performance data
2. Verify assessments are uploaded
3. Check browser console for errors
4. Contact support if issue persists

### Performance issues
**Problem:** Application is slow
**Solution:**
1. Check internet connection
2. Clear browser cache
3. Try different browser
4. Contact support if issue persists
```

### 4.4 Create Deployment Guide
สร้าง `docs/DEPLOYMENT_GUIDE.md`:

```markdown
# Deployment Guide

## Prerequisites
- Docker and Docker Compose installed
- PostgreSQL database
- Domain name configured
- SSL certificate (optional but recommended)

## Environment Variables

Create `.env.production`:

```env
# Database
# หมายเหตุ: ต้องใช้ postgresql+asyncpg:// สำหรับ async SQLAlchemy (ไม่ใช่ postgresql://)
DATABASE_URL=postgresql+asyncpg://user:password@db:5432/sro_app_v2
POSTGRES_USER=sro_user
POSTGRES_PASSWORD=secure_password
POSTGRES_DB=sro_app_v2

# JWT
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Frontend
NEXT_PUBLIC_API_URL=https://your-domain.com/api

# Encryption (generate secure keys)
ENCRYPTION_MASTER_KEY=your-encryption-master-key
```

## Deployment Steps

### 1. Build Docker Images
```bash
docker-compose -f docker-compose.yml build
```

### 2. Run Database Migrations
```bash
docker-compose run backend alembic upgrade head
```

### 3. Seed Initial Data
```bash
docker-compose run backend python scripts/seed_admin.py
```

### 4. Start Services
```bash
docker-compose -f docker-compose.yml up -d
```

### 5. Configure Nginx (optional)
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:3000;
    }
    
    location /api {
        proxy_pass http://localhost:8000;
    }
}
```

### 6. Enable SSL (recommended)
```bash
certbot --nginx -d your-domain.com
```

## Monitoring

### Check Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Health Checks
```bash
curl https://your-domain.com/api/health
```

## Backup

### Database Backup
```bash
docker-compose exec db pg_dump -U sro_user sro_app_v2 > backup.sql
```

### Restore Backup
```bash
docker-compose exec -T db psql -U sro_user sro_app_v2 < backup.sql
```

## Rollback

If deployment fails:
```bash
docker-compose down
docker-compose -f docker-compose.yml up -d
# Or restore from backup
```
```

---

## Step 5: Deployment Preparation (Day 53-54)

### 5.1 Review Migrations
```bash
cd backend
alembic history
alembic current
```

### 5.2 Backup Production Database
```bash
# If production exists
docker-compose exec db pg_dump -U sro_user sro_app_v2 > backup-before-deployment.sql
```

### 5.3 Test Migrations on Staging
```bash
# Deploy to staging first
docker-compose -f docker-compose.staging.yml up -d
docker-compose -f docker-compose.staging.yml exec backend alembic upgrade head
```

### 5.4 Prepare Environment Variables
สร้าง `.env.production`:

```env
DATABASE_URL=postgresql+asyncpg://user:password@db:5432/sro_app_v2
POSTGRES_USER=sro_user
POSTGRES_PASSWORD=your-secure-password
POSTGRES_DB=sro_app_v2
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
NEXT_PUBLIC_API_URL=https://your-domain.com/api
ENCRYPTION_MASTER_KEY=your-encryption-master-key
```

### 5.5 Update Docker Compose
แก้ไข `docker-compose.yml`:

```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  backend:
    build: ./backend
    environment:
      DATABASE_URL: ${DATABASE_URL}
      SECRET_KEY: ${SECRET_KEY}
      ALGORITHM: ${ALGORITHM}
      ACCESS_TOKEN_EXPIRE_MINUTES: ${ACCESS_TOKEN_EXPIRE_MINUTES}
    depends_on:
      - db
    ports:
      - "8000:8000"

  frontend:
    build: ./frontend
    environment:
      NEXT_PUBLIC_API_URL: ${NEXT_PUBLIC_API_URL}
    depends_on:
      - backend
    ports:
      - "3000:3000"

volumes:
  postgres_data:
```

### 5.6 Create Deployment Script
สร้าง `scripts/deploy.sh`:

```bash
#!/bin/bash

echo "Starting deployment..."

# Pull latest code
git pull origin main

# Build images
echo "Building Docker images..."
docker-compose -f docker-compose.yml build

# Stop existing services
echo "Stopping existing services..."
docker-compose down

# Run migrations
echo "Running database migrations..."
docker-compose run backend alembic upgrade head

# Start services
echo "Starting services..."
docker-compose -f docker-compose.yml up -d

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 30

# Run health checks
echo "Running health checks..."
curl -f http://localhost:8000/health || exit 1
curl -f http://localhost:3000 || exit 1

echo "Deployment successful!"
```

### 5.7 Test Deployment on Staging
```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

### 5.8 Monitor Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

### 5.9 Fix Issues
แก้ไข issues ที่พบ:
- Fix configuration errors
- Fix database connection issues
- Fix API endpoint errors
- Fix frontend build errors

---

## Step 6: Production Deployment (Day 55-56)

### 6.1 Schedule Deployment Window
- Choose low-traffic time (e.g., Sunday 2 AM)
- Notify users in advance
- Prepare rollback plan

### 6.2 Notify Users
ส่ง email/announcement:
```
Subject: Scheduled Maintenance - SRO App V2

Dear Users,

We will be performing scheduled maintenance on [date] at [time].
The system will be unavailable for approximately 1-2 hours.

New features include:
- Enhanced security with student data encryption
- RBAC system for better access control
- Curriculum standards import
- Improved analytics dashboard

Thank you for your patience.

Best regards,
SRO Team
```

### 6.3 Run Migrations on Production
```bash
# SSH into production server
ssh user@production-server

# Navigate to project directory
cd /path/to/SRO_app_V2

# Pull latest code
git pull origin main

# Backup database
docker-compose exec db pg_dump -U sro_user sro_app_v2 > backup-$(date +%Y%m%d).sql

# Run migrations
docker-compose run backend alembic upgrade head
```

### 6.4 Deploy Backend
```bash
# Build and start backend
docker-compose up -d backend

# Wait for backend to be ready
sleep 20

# Check backend health
curl http://localhost:8000/health
```

### 6.5 Deploy Frontend
```bash
# Build and start frontend
docker-compose up -d frontend

# Wait for frontend to be ready
sleep 10

# Check frontend
curl http://localhost:3000
```

### 6.6 Verify Deployment
```bash
# Check all services
docker-compose ps

# Check logs
docker-compose logs backend
docker-compose logs frontend

# Run smoke tests
curl http://localhost:8000/api/v1/health
curl http://localhost:3000
```

### 6.7 Monitor for Issues
```bash
# Monitor logs in real-time
docker-compose logs -f backend
docker-compose logs -f frontend

# Check error rates
# Monitor database performance
# Check API response times
```

### 6.8 Rollback Plan (if needed)
ถ้ามีปัญหา:

```bash
# Stop services
docker-compose down

# Restore database
docker-compose exec -T db psql -U sro_user sro_app_v2 < backup-YYYYMMDD.sql

# Revert code
git checkout previous-commit

# Restart services
docker-compose up -d
```

### 6.9 Post-Deployment Checklist
- [ ] All services running
- [ ] Database migrations successful
- [ ] API endpoints responding
- [ ] Frontend loading correctly
- [ ] User login working
- [ ] RBAC working correctly
- [ ] Encryption working correctly
- [ ] Curriculum import working
- [ ] Analytics displaying correctly
- [ ] No errors in logs
- [ ] Performance acceptable
- [ ] Security scans pass

### 6.10 Notify Users of Completion
ส่ง email/announcement:
```
Subject: Maintenance Complete - SRO App V2

Dear Users,

Maintenance has been completed successfully.
The system is now available with new features:

- Enhanced security with student data encryption
- RBAC system for better access control
- Curriculum standards import
- Improved analytics dashboard

If you encounter any issues, please contact support.

Best regards,
SRO Team
```

---

## Verification Checklist

### E2E Testing
- [ ] Full workflow test passes
- [ ] RBAC tests pass
- [ ] Encryption tests pass
- [ ] Curriculum tests pass
- [ ] All user journeys work correctly

### Performance Testing
- [ ] Load test passes (100 concurrent users)
- [ ] Query performance acceptable (< 0.5s)
- [ ] Analytics query acceptable (< 1s)
- [ ] No memory leaks
- [ ] CPU usage acceptable

### Security Testing
- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities
- [ ] Role escalation prevented
- [ ] Cross-school access blocked
- [ ] Dependency vulnerabilities fixed
- [ ] HTTPS enabled

### Documentation
- [ ] API documentation updated
- [ ] User manual created
- [ ] Troubleshooting guide created
- [ ] Deployment guide created
- [ ] Admin manual updated

### Deployment
- [ ] Migrations tested on staging
- [ ] Database backed up
- [ ] Environment variables configured
- [ ] Docker images built
- [ ] Services deployed successfully
- [ ] Health checks passing
- [ ] No errors in logs
- [ ] Rollback plan ready

---

## Post-Deployment Monitoring

### First 24 Hours
- Monitor logs closely
- Check error rates
- Monitor performance metrics
- Watch for user complaints

### First Week
- Daily health checks
- Monitor database performance
- Check API response times
- Review user feedback

### Ongoing
- Weekly health checks
- Monthly security scans
- Quarterly performance reviews
- Regular backups

---

## Success Criteria

- [ ] All E2E tests pass
- [ ] Performance benchmarks met
- [ ] Security scans pass
- [ ] Documentation complete
- [ ] Deployment successful
- [ ] No critical bugs in first 24 hours
- [ ] User feedback positive
- [ ] System stable for 1 week

---

## Project Completion

เมื่อ Phase 5 เสร็จสมบูรณ์:
- ทุก feature พร้อมใช้งาน
- ระบบ stable และ secure
- Documentation ครบถ้วน
- Deployment สำเร็จ
- พร้อมสำหรับการใช้งานจริง

🎉 **Project Complete!**
