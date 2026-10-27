---
name: phase-0-prerequisites
description: Phase 0: Prerequisites & Foundation Fix - แก้โครงสร้างพื้นฐานก่อนเริ่ม Phase 1-5
---

# Phase 0: Prerequisites & Foundation Fix

## Overview
แก้ไขปัญหาพื้นฐานที่จะทำให้ Phase 1-5 พัง:
- เพิ่ม `user_id` FK ใน `Teacher` model
- ยืนยัน Async DB pattern ที่ถูกต้อง
- แก้ Import path convention
- ตั้งค่า PostgreSQL session variable แทน `current_user_id()`

## Prerequisites
- Database PostgreSQL running (`docker-compose up -d db`)
- Backend dependencies installed (`pip install -r requirements.txt`)
- Alembic initialized

---

## Step 1: เพิ่ม `user_id` ใน Teacher Model

### 1.1 แก้ไข `backend/plugins/kru/models.py`
เพิ่ม column `user_id` ใน `Teacher` class ต่อจาก `school_id`:

```python
import uuid  # ✅ มีอยู่แล้วในโครงสร้างเดิม

class Teacher(Base):
    __tablename__ = "teachers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, unique=True)  # เพิ่มบรรทัดนี้
    first_name = Column(String(100), nullable=False)
    # ... ที่เหลือเหมือนเดิม
```

### 1.2 สร้าง Alembic Migration
```bash
cd backend
alembic revision -m "add_user_id_to_teachers"
```

แก้ไข migration file (`backend/alembic/versions/xxx_add_user_id_to_teachers.py`):

```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    op.add_column(
        'teachers',
        sa.Column('user_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id', ondelete='SET NULL'),
                  nullable=True, unique=True)
    )
    op.create_index('idx_teachers_user_id', 'teachers', ['user_id'])

def downgrade():
    op.drop_index('idx_teachers_user_id', 'teachers')
    op.drop_column('teachers', 'user_id')
```

### 1.3 Run Migration
```bash
cd backend
alembic upgrade head
```

### 1.4 ตรวจสอบผล
```bash
cd backend
alembic current
```

---

## Step 2: ยืนยัน Import Pattern ที่ถูกต้อง

โปรเจกต์นี้ใช้ **relative import จาก `app`** ไม่ใช่ `backend.app`:

### ✅ Pattern ที่ถูกต้อง (ใช้ใน Phase 1-5 ทั้งหมด)

```python
# Database session (FastAPI dependency)
from app.config.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

# Current user dependency
from app.api.deps import get_current_user, get_current_active_user

# User model (auth model)
from app.models.user import User

# KRU plugin models
from plugins.kru.models import Teacher, School, LessonPlan, Student, StudentPerformance

# Pydantic schemas
from plugins.kru.schemas import TeacherCreate, SchoolResponse
```

### ❌ Pattern ที่ผิด (อย่าใช้)
```python
from backend.database import get_db              # ❌
from backend.app.auth.dependencies import ...    # ❌
from backend.plugins.kru.models import User      # ❌ User ไม่อยู่ที่นี่
from sqlalchemy.orm import Session               # ❌ ใช้ async แทน
```

---

## Step 3: ยืนยัน Async DB Pattern

โปรเจกต์ใช้ **AsyncSession เท่านั้น** ทุก endpoint ต้อง `async def` และใช้ `await`:

### ✅ Pattern ที่ถูกต้อง

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config.database import get_db
from app.models.user import User

router = APIRouter()

@router.get("/example")
async def example_endpoint(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Query - ต้อง await + select()
    result = await db.execute(
        select(Teacher).where(Teacher.school_id == school_id)
    )
    teachers = result.scalars().all()

    # Insert
    new_obj = Teacher(**data.model_dump())
    db.add(new_obj)
    await db.commit()
    await db.refresh(new_obj)

    # Filter หลาย condition
    result = await db.execute(
        select(Student)
        .where(Student.school_id == school_id)
        .where(Student.is_active == True)
    )
    students = result.scalars().all()

    return teachers
```

### ❌ Pattern ที่ผิด (sync)
```python
def example(db: Session = Depends(get_db)):     # ❌ sync
    teachers = db.query(Teacher).filter_by(...).all()  # ❌
    db.commit()                                        # ❌ ต้อง await
```

---

## Step 4: ตั้งค่า PostgreSQL Session Variable (แทน `current_user_id()`)

`current_user_id()` ไม่มีใน PostgreSQL — ใช้ `set_config` + `current_setting` แทน

### 4.1 สร้าง Middleware เพื่อตั้งค่า session variable
สร้าง `backend/app/api/middleware/db_context.py`:

```python
"""
Middleware to set PostgreSQL session variables for RLS
"""
from fastapi import Request
from sqlalchemy import text

async def set_db_user_context(request: Request, call_next):
    """Set app.current_user_id in PostgreSQL session for RLS"""
    response = await call_next(request)
    return response


async def inject_user_context(db, user_id: str):
    """
    เรียกใน endpoint หลัง authenticate เพื่อตั้ง session variable
    ให้ RLS policy ใช้งานได้
    """
    await db.execute(
        text("SELECT set_config('app.current_user_id', :uid, true)"),
        {"uid": str(user_id)}
    )
```

### 4.2 แก้ RLS SQL Policy ให้ใช้ `current_setting`

ใน migration SQL (`backend/alembic/versions/xxx_enable_rls_policies.sql`) ใช้:

```sql
-- ✅ ถูกต้อง
CREATE OR REPLACE FUNCTION current_app_user_id() RETURNS UUID AS $$
  SELECT NULLIF(current_setting('app.current_user_id', true), '')::UUID;
$$ LANGUAGE SQL STABLE;

-- ใช้ใน RLS policy
CREATE POLICY students_teacher_policy ON student_performances
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM teachers t
      WHERE t.user_id = current_app_user_id()
      AND t.school_id = student_performances.school_id
    )
  );
```

---

## Step 5: ตรวจสอบ Pydantic Version

ทุก Phase 1-5 ใช้ `.model_dump()` ไม่ใช่ `.dict()`:

```python
# ✅ Pydantic v2
obj = MyModel(**schema.model_dump())
data = schema.model_dump(exclude_unset=True)

# ❌ Pydantic v1 (deprecated)
obj = MyModel(**schema.dict())
```

ตรวจสอบ version:
```bash
cd backend
python -c "import pydantic; print(pydantic.__version__)"
```

---

## Step 6: ตรวจสอบ Router Registration Pattern

Router ใหม่ทุกตัว (Phase 1-4) ต้อง register ใน `backend/app/api/router.py` เท่านั้น ไม่ใช่ใน `main.py`:

```python
# backend/app/api/router.py - เพิ่ม import และ include_router ที่นี่
from app.api.v1.admin import router as admin_router
from app.api.v1.encryption import router as encryption_router
from app.api.v1.curriculum import router as curriculum_router
from app.api.v1.analytics import router as analytics_router

v1_router.include_router(admin_router, prefix="/admin", tags=["admin"])
v1_router.include_router(encryption_router, prefix="/encryption", tags=["encryption"])
v1_router.include_router(curriculum_router, prefix="/curriculum", tags=["curriculum"])
v1_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
```

---

## Step 7: ตรวจสอบ Alembic ทำงานได้

```bash
cd backend
alembic history --verbose
alembic check
```

---

## Step 8: ตรวจสอบ DB Session Dependency ที่ใช้จริง

โปรเจคนี้มี **2 ชื่อ** สำหรับ DB session dependency ที่ใช้อยู่ใน codebase:

| ชื่อ | Import จาก | ใช้ใน |
|------|------------|-------|
| `get_db` | `app.config.database` | Phase 1-5 (workflows ใหม่) |
| `get_database_session` | `app.api.deps` | `kru/router.py` ที่มีอยู่เดิม |

### 8.1 ตรวจสอบว่า `get_db` มีอยู่
```bash
cd backend
python -c "from app.config.database import get_db; print('get_db OK')"
```

ถ้า `ImportError` → เพิ่ม alias ใน `backend/app/config/database.py`:
```python
# เพิ่มที่ท้ายไฟล์ ถ้ายังไม่มี
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

### 8.2 กฎการใช้งาน
```python
# ✅ Phase 1-5 ทั้งหมดใช้แบบนี้
from app.config.database import get_db
db: AsyncSession = Depends(get_db)

# ✅ kru/router.py เดิม (ห้ามเปลี่ยน — backward compatibility)
from app.api.deps import get_database_session
db: AsyncSession = Depends(get_database_session)
```

> **กฎ:** อย่าเปลี่ยน `kru/router.py` เดิมที่ใช้ `get_database_session` — ใช้ `get_db` เฉพาะ code ใหม่ใน Phase 1-5

---

## Step 9: สร้าง Frontend API Client Layer

Phase 1-4 ทุก component ที่ใช้ `fetch("/api/v1/...")` โดยตรง **ไม่มี Authorization header** — ต้องสร้าง API client ก่อนเริ่ม Phase 1 มิฉะนั้น authenticated endpoints จะ return 401

### 9.1 สร้าง `frontend/lib/api.ts`

```typescript
const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

interface ApiOptions extends RequestInit {
  skipAuth?: boolean;
}

export async function apiRequest<T = any>(
  path: string,
  options: ApiOptions = {}
): Promise<T> {
  const { skipAuth = false, headers: extraHeaders, ...fetchOptions } = options;

  const headers: Record<string, string> = {
    ...(extraHeaders as Record<string, string>),
  };

  if (!(fetchOptions.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  if (!skipAuth) {
    const token = getAuthToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${BASE_URL}${path}`, {
    ...fetchOptions,
    headers,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: response.statusText }));
    throw new Error(error.error || `API Error: ${response.status}`);
  }

  return response.json();
}

export const api = {
  get: <T = any>(path: string, options?: ApiOptions) =>
    apiRequest<T>(path, { ...options, method: "GET" }),

  post: <T = any>(path: string, body?: any, options?: ApiOptions) =>
    apiRequest<T>(path, {
      ...options,
      method: "POST",
      body: body instanceof FormData ? body : JSON.stringify(body),
    }),

  put: <T = any>(path: string, body?: any, options?: ApiOptions) =>
    apiRequest<T>(path, {
      ...options,
      method: "PUT",
      body: JSON.stringify(body),
    }),

  delete: <T = any>(path: string, options?: ApiOptions) =>
    apiRequest<T>(path, { ...options, method: "DELETE" }),
};
```

### 9.2 ตรวจสอบ TypeScript compilation
```bash
cd frontend
npx tsc --noEmit
```

### 9.3 กฎการใช้งานใน Phase 1-4
```typescript
// ❌ อย่าใช้ raw fetch (ไม่มี auth token)
fetch("/api/v1/admin/users").then(r => r.json())

// ✅ ใช้ api client แทน
import { api } from "@/lib/api";
api.get("/api/v1/admin/users")
api.post("/api/v1/admin/users/role", { role: "teacher" })
api.put(`/api/v1/admin/users/${id}/role`, { role: "admin" })
```

> **หมายเหตุ:** Phase 2-3 ที่มี `fetch(...)` ในส่วน frontend components (TeacherKeyGenerator, SchoolKeyGenerator, CurriculumImportPage) ต้องเปลี่ยนเป็น `api.post(...)` ด้วย ก่อน integration testing

---

## Verification Checklist

- [ ] `Teacher` model มี `user_id` column
- [ ] Migration `add_user_id_to_teachers` รันสำเร็จ
- [ ] `alembic current` ตรงกับ `head`
- [ ] `python -c "from app.config.database import get_db; print('OK')"` ไม่ error
- [ ] `python -c "from app.api.deps import get_current_user; print('OK')"` ไม่ error
- [ ] `python -c "from plugins.kru.models import Teacher; print(Teacher.user_id)"` แสดง column
- [ ] Pydantic version ≥ 2.0
- [ ] PostgreSQL function `current_app_user_id()` ถูกสร้าง

---

## Next Steps

เมื่อ Phase 0 เสร็จสมบูรณ์ → ดำเนิน **Phase 1: RBAC & School Mode**
