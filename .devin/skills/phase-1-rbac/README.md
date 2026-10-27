---
name: phase-1-rbac
description: Phase 1: RBAC + School Mode - สร้างระบบสิทธิ์และโหมดโรงเรียนเป็นพื้นฐาน (v2 - fixed)
---

# Phase 1: RBAC + School Mode Implementation

## Overview
สร้างระบบ Role-Based Access Control (RBAC) และ School Mode เป็นพื้นฐานสำหรับทุก feature

## Prerequisites
- **Phase 0 (Prerequisites) เสร็จสมบูรณ์แล้ว** — `user_id` อยู่ใน Teacher model แล้ว
- PostgreSQL database running
- Backend server running (`app.config.database` — AsyncSession)
- Admin access to database

---

## Step 1: Database Schema (Day 1-2)

### 1.1 สร้าง Alembic Migration
สร้าง migration file ใหม่:

```bash
cd backend
alembic revision -m "add_rbac_school_mode"
```

แก้ไข migration file ที่สร้างขึ้น (`backend/alembic/versions/xxx_add_rbac_school_mode.py`):

```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # เพิ่ม role column ใน users
    op.add_column('users', sa.Column('role', sa.String(20), nullable=False, server_default='teacher'))
    op.create_check_constraint(
        'chk_role',
        'users',
        "role IN ('admin', 'school_admin', 'teacher', 'viewer')"
    )
    
    # Update existing superusers to admin role
    op.execute("UPDATE users SET role = 'admin' WHERE is_superuser = TRUE")
    
    # สร้าง teacher_classroom_assignments table
    op.create_table(
        'teacher_classroom_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('classroom', sa.String(20), nullable=False),
        sa.Column('grade_level', sa.Integer(), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('semester', sa.String(10)),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('teacher_id', 'classroom', 'academic_year', 'semester')
    )
    
    # สร้าง indexes
    op.create_index('idx_teacher_classroom_teacher', 'teacher_classroom_assignments', ['teacher_id'])
    op.create_index('idx_teacher_classroom_classroom', 'teacher_classroom_assignments', ['classroom'])
    op.create_index('idx_teacher_classroom_school', 'teacher_classroom_assignments', ['teacher_id', 'classroom'])
    
    # เพิ่ม school_mode_enabled column ใน schools
    op.add_column('schools', sa.Column('school_mode_enabled', sa.Boolean(), nullable=False, server_default='false'))
    
    # สร้าง access_audit_logs table
    op.create_table(
        'access_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(20)),
        sa.Column('action', sa.String(50)),
        sa.Column('resource_type', sa.String(50)),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True)),
        sa.Column('school_id', postgresql.UUID(as_uuid=True)),
        sa.Column('classroom', sa.String(20)),
        sa.Column('ip_address', sa.String(45)),
        sa.Column('user_agent', sa.Text()),
        sa.Column('access_granted', sa.Boolean()),
        sa.Column('denial_reason', sa.Text()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id'])
    )
    
    op.create_index('idx_access_audit_user', 'access_audit_logs', ['user_id'])
    op.create_index('idx_access_audit_school', 'access_audit_logs', ['school_id'])
    op.create_index('idx_access_audit_created', 'access_audit_logs', ['created_at'])

def downgrade():
    op.drop_index('idx_access_audit_created', 'access_audit_logs')
    op.drop_index('idx_access_audit_school', 'access_audit_logs')
    op.drop_index('idx_access_audit_user', 'access_audit_logs')
    op.drop_table('access_audit_logs')
    
    op.drop_column('schools', 'school_mode_enabled')
    
    op.drop_index('idx_teacher_classroom_school', 'teacher_classroom_assignments')
    op.drop_index('idx_teacher_classroom_classroom', 'teacher_classroom_assignments')
    op.drop_index('idx_teacher_classroom_teacher', 'teacher_classroom_assignments')
    op.drop_table('teacher_classroom_assignments')
    
    op.drop_constraint('chk_role', 'users')
    op.drop_column('users', 'role')
```

### 1.2 Update Models
แก้ไข `backend/plugins/kru/models.py` เพิ่ม TeacherClassroomAssignment model:

```python
class TeacherClassroomAssignment(Base):
    __tablename__ = "teacher_classroom_assignments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    classroom = Column(String(20), nullable=False)
    grade_level = Column(Integer, nullable=False)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10))
    is_primary = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    teacher = relationship("Teacher", back_populates="classroom_assignments")
    
    __table_args__ = (
        UniqueConstraint('teacher_id', 'classroom', 'academic_year', 'semester'),
    )
```

อย่าลืมเพิ่ม relationship ใน Teacher model:
```python
class Teacher(Base):
    # ... existing fields ...
    classroom_assignments = relationship("TeacherClassroomAssignment", back_populates="teacher", cascade="all, delete-orphan")
```

อย่าลืมเพิ่ม `school_mode_enabled` ใน `School` model (`backend/plugins/kru/models.py`):
```python
class School(Base):
    __tablename__ = "schools"
    # ... existing fields ...
    school_mode_enabled = Column(Boolean, default=False, nullable=False)  # เพิ่มบรรทัดนี้
```

> **หมายเหตุ:** migration เพิ่ม column ใน DB แล้ว แต่ SQLAlchemy model ต้องตรงกันด้วย มิฉะนั้น ORM จะ ignore field และ `school.school_mode_enabled` จะ raise `AttributeError`

### 1.3 Update Schemas
แก้ไข `backend/plugins/kru/schemas.py` เพิ่ม schemas:

```python
class TeacherClassroomAssignmentBase(BaseModel):
    classroom: str
    grade_level: int
    academic_year: str
    semester: Optional[str] = None
    is_primary: bool = False

class TeacherClassroomAssignmentCreate(TeacherClassroomAssignmentBase):
    teacher_id: UUID

class TeacherClassroomAssignmentResponse(TeacherClassroomAssignmentBase):
    id: UUID
    teacher_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}  # Pydantic v2 (v1 ใช้ class Config)
```

### 1.4 Run Migration
```bash
cd backend
alembic upgrade head
```

### 1.5 สร้าง Directory สำหรับ RBAC Dependencies
> **โครงสร้างจริง:** `backend/app/api/deps.py` มีอยู่แล้ว (auth deps: `get_current_user`, `get_current_active_user`)  
> Phase นี้สร้าง **directory ใหม่** `app/api/dependencies/` แยกต่างหากสำหรับ RBAC-specific deps

```bash
mkdir backend\app\api\dependencies
echo. > backend\app\api\dependencies\__init__.py
```

> **หมายเหตุ:** RBAC code ใน `rbac.py` import `get_current_active_user` จาก `app.api.deps` (ที่มีอยู่แล้ว)

### 1.6 Seed Initial Data
สร้าง script สำหรับ seed data ถ้าจำเป็น หรือใช้ Admin UI ในภายหลัง

---

## Step 2: Row-Level Security Policies (Day 3-4)

### 2.1 สร้าง SQL Script สำหรับ RLS
สร้าง `backend/alembic/versions/xxx_enable_rls_policies.sql`:

```sql
-- ต้องสร้าง helper function ก่อน (ใช้แทน current_user_id() ที่ไม่มีใน PostgreSQL)
-- ฟังก์ชันนี้อ่านค่า user_id ที่ backend ตั้งไว้ผ่าน set_config()
CREATE OR REPLACE FUNCTION current_app_user_id() RETURNS UUID AS $$
  SELECT NULLIF(current_setting('app.current_user_id', true), '')::UUID;
$$ LANGUAGE SQL STABLE;

-- Enable RLS on student_performances
ALTER TABLE student_performances ENABLE ROW LEVEL SECURITY;

-- Policy 1: Admin full access
CREATE POLICY admin_full_access ON student_performances
    FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = current_app_user_id() AND u.role = 'admin'
        )
    );

-- Policy 2: School Admin full access in their school
CREATE POLICY school_admin_full_access ON student_performances
    FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN students s ON s.school_id = t.school_id
            WHERE u.id = current_app_user_id()
              AND u.role = 'school_admin'
              AND s.id = student_performances.student_id
        )
    );

-- Policy 3: Teacher classroom access (default mode)
CREATE POLICY teacher_classroom_access ON student_performances
    FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN teacher_classroom_assignments tca ON t.id = tca.teacher_id
            JOIN students s ON s.classroom = tca.classroom
            WHERE u.id = current_app_user_id()
              AND u.role = 'teacher'
              AND s.id = student_performances.student_id
        )
    );

-- Policy 4: Teacher school mode access
CREATE POLICY teacher_school_mode_access ON student_performances
    FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN schools sch ON t.school_id = sch.id
            JOIN students s ON s.school_id = sch.id
            WHERE u.id = current_app_user_id()
              AND u.role = 'teacher'
              AND sch.school_mode_enabled = TRUE
              AND s.id = student_performances.student_id
        )
    );

-- Policy 5: Viewer read-only access
CREATE POLICY viewer_read_access ON student_performances
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = current_app_user_id() AND u.role = 'viewer'
        )
    );

-- Enable RLS on lesson_plans
ALTER TABLE lesson_plans ENABLE ROW LEVEL SECURITY;

CREATE POLICY teacher_own_lessons ON lesson_plans
    FOR ALL
    USING (teacher_id = (SELECT id FROM teachers WHERE user_id = current_app_user_id()));

CREATE POLICY school_admin_lessons ON lesson_plans
    FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN schools sch ON t.school_id = sch.id
            WHERE u.id = current_app_user_id()
              AND u.role = 'school_admin'
              AND sch.id = lesson_plans.school_id
        )
    );

CREATE POLICY admin_lessons ON lesson_plans
    FOR ALL
    USING (
        EXISTS (SELECT 1 FROM users WHERE id = current_app_user_id() AND role = 'admin')
    );
```

### 2.2 Run RLS Script
```bash
cd backend
psql -U postgres -d sro_app_v2 -f alembic/versions/xxx_enable_rls_policies.sql
```

### 2.3 Test RLS Policies
เขียน test script หรือใช้ psql เพื่อ test:
```sql
-- Test as admin
SET ROLE admin;
SELECT * FROM student_performances; -- Should see all

-- Test as teacher
SET ROLE teacher;
SELECT * FROM student_performances; -- Should see only assigned classroom
```

---

## Step 3: API Middleware (Day 5-6)

### 3.1 สร้าง RBAC Dependencies
สร้าง `backend/app/api/dependencies/rbac.py`:

```python
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from typing import Optional

from app.config.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from plugins.kru.models import Teacher, School, TeacherClassroomAssignment


async def _inject_user_context(db: AsyncSession, user_id: str):
    """ตั้งค่า PostgreSQL session variable สำหรับ RLS"""
    await db.execute(
        text("SELECT set_config('app.current_user_id', :uid, true)"),
        {"uid": str(user_id)}
    )


def require_role(allowed_roles: list[str]):
    """Dependency ตรวจสอบ role"""
    async def role_checker(
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        await _inject_user_context(db, current_user.id)
        if not hasattr(current_user, 'role') or current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{getattr(current_user, 'role', 'none')}' not allowed. Required: {allowed_roles}"
            )
        return current_user
    return role_checker


def require_school_access(school_id_param: str = None):
    """Dependency ตรวจสอบสิทธิ์เข้าถึงโรงเรียน"""
    async def school_checker(
        school_id: str,
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        await _inject_user_context(db, current_user.id)
        role = getattr(current_user, 'role', 'teacher')

        if role == 'admin':
            return current_user

        if role in ['school_admin', 'teacher']:
            result = await db.execute(
                select(Teacher).where(Teacher.user_id == current_user.id)
            )
            teacher = result.scalar_one_or_none()
            if not teacher or str(teacher.school_id) != school_id:
                raise HTTPException(403, "Not authorized for this school")
            return current_user

        raise HTTPException(403, "Not authorized")
    return school_checker


def require_classroom_access(classroom_param: str = None):
    """Dependency ตรวจสอบสิทธิ์เข้าถึงห้องเรียน"""
    async def classroom_checker(
        classroom: str,
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        await _inject_user_context(db, current_user.id)
        role = getattr(current_user, 'role', 'teacher')

        if role in ['admin', 'school_admin']:
            return current_user

        if role == 'teacher':
            result = await db.execute(
                select(Teacher).where(Teacher.user_id == current_user.id)
            )
            teacher = result.scalar_one_or_none()
            if not teacher:
                raise HTTPException(403, "Teacher profile not found")

            school_result = await db.execute(
                select(School).where(School.id == teacher.school_id)
            )
            school = school_result.scalar_one_or_none()
            if school and getattr(school, 'school_mode_enabled', False):
                return current_user

            assign_result = await db.execute(
                select(TeacherClassroomAssignment).where(
                    TeacherClassroomAssignment.teacher_id == teacher.id,
                    TeacherClassroomAssignment.classroom == classroom
                )
            )
            if not assign_result.scalar_one_or_none():
                raise HTTPException(403, f"Not authorized for classroom {classroom}")
            return current_user

        raise HTTPException(403, "Not authorized")
    return classroom_checker


async def get_current_teacher(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Teacher:
    """Dependency ดึง teacher record ของ user ปัจจุบัน"""
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, 'role', 'teacher')
    if role not in ['teacher', 'school_admin']:
        raise HTTPException(403, "Not a teacher")

    result = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")

    return teacher
```

### 3.2 Update Existing Endpoints
แก้ไข `backend/app/api/v1/students.py` เพิ่ม RBAC dependencies:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config.database import get_db
from app.api.dependencies.rbac import (
    require_role, require_school_access, require_classroom_access, get_current_teacher
)
from app.models.user import User
from plugins.kru.models import Student

@router.get("/school/{school_id}")
async def get_students_in_school(
    school_id: str,
    classroom: Optional[str] = None,
    current_user: User = Depends(require_school_access()),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Student).where(Student.school_id == school_id)
    if classroom:
        stmt = stmt.where(Student.classroom == classroom)
    result = await db.execute(stmt)
    return result.scalars().all()

@router.get("/classroom/{classroom}")
async def get_students_in_classroom(
    classroom: str,
    current_user: User = Depends(require_classroom_access()),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Student).where(Student.classroom == classroom)
    )
    return result.scalars().all()
```

ทำแบบเดียวกันกับ:
- `backend/app/api/v1/lesson_plans.py`
- `backend/app/api/v1/assessments.py`

### 3.3 Write Unit Tests
สร้าง `backend/tests/test_rbac.py`:

```python
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_admin_access():
    # Test admin can access everything
    pass

def test_teacher_classroom_access():
    # Test teacher can only access assigned classroom
    pass

def test_school_mode_access():
    # Test teacher can access all classrooms in school when school mode enabled
    pass
```

---

## Step 4: Admin UI - RBAC Management (Day 7-8)

### 4.1 สร้าง Admin API Endpoints
สร้าง `backend/app/api/v1/admin/__init__.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.config.database import get_db
from app.api.dependencies.rbac import require_role
from app.models.user import User
from plugins.kru.models import School, TeacherClassroomAssignment
from plugins.kru.schemas import TeacherClassroomAssignmentCreate

router = APIRouter(tags=["admin"])

@router.get("/users")
async def get_all_users(
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User))
    return result.scalars().all()

@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: UUID,
    role: str,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    if role not in ['admin', 'school_admin', 'teacher', 'viewer']:
        raise HTTPException(400, "Invalid role")
    user.role = role
    await db.commit()
    return {"status": "success", "role": role}

@router.post("/teacher-classroom-assignments")
async def create_assignment(
    assignment: TeacherClassroomAssignmentCreate,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    db_assignment = TeacherClassroomAssignment(**assignment.model_dump())
    db.add(db_assignment)
    await db.commit()
    await db.refresh(db_assignment)
    return db_assignment

@router.delete("/teacher-classroom-assignments/{assignment_id}")
async def delete_assignment(
    assignment_id: UUID,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(TeacherClassroomAssignment).where(TeacherClassroomAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(404, "Assignment not found")
    await db.delete(assignment)
    await db.commit()
    return {"status": "success"}

@router.put("/schools/{school_id}/mode")
async def toggle_school_mode(
    school_id: UUID,
    enabled: bool,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")
    school.school_mode_enabled = enabled
    await db.commit()
    return {"status": "success", "school_mode_enabled": enabled}
```

> **หมายเหตุ:** หลังสร้างไฟล์แล้ว ต้อง register router ใน `backend/app/api/router.py`:
> ```python
> from app.api.v1.admin import router as admin_router
> v1_router.include_router(admin_router, prefix="/admin", tags=["admin"])
> ```

### 4.2 สร้าง Frontend Components
สร้าง `frontend/components/UserTable.tsx`:

```tsx
"use client";

import { useState } from "react";
import { User } from "@/types";

interface UserTableProps {
  users: User[];
  onRoleChange: (userId: string, newRole: string) => void;
}

export function UserTable({ users, onRoleChange }: UserTableProps) {
  return (
    <table className="w-full">
      <thead>
        <tr>
          <th className="text-left p-2">Email</th>
          <th className="text-left p-2">Role</th>
          <th className="text-left p-2">Actions</th>
        </tr>
      </thead>
      <tbody>
        {users.map((user) => (
          <tr key={user.id} className="border-t">
            <td className="p-2">{user.email}</td>
            <td className="p-2">
              <select
                value={user.role}
                onChange={(e) => onRoleChange(user.id, e.target.value)}
                className="border rounded px-2 py-1"
              >
                <option value="admin">Admin</option>
                <option value="school_admin">School Admin</option>
                <option value="teacher">Teacher</option>
                <option value="viewer">Viewer</option>
              </select>
            </td>
            <td className="p-2">
              <button className="text-blue-600 hover:underline">
                Edit
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

สร้าง `frontend/components/TeacherClassroomAssignmentForm.tsx`:

```tsx
"use client";

export function TeacherClassroomAssignmentForm() {
  return (
    <form className="space-y-4">
      <div>
        <label className="block text-sm font-medium mb-1">Teacher</label>
        <select className="w-full border rounded-lg px-3 py-2">
          {/* Teacher options */}
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Classroom</label>
        <input type="text" className="w-full border rounded-lg px-3 py-2" placeholder="ม.1/1" />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Grade Level</label>
        <input type="number" className="w-full border rounded-lg px-3 py-2" placeholder="1" />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">Academic Year</label>
        <input type="text" className="w-full border rounded-lg px-3 py-2" placeholder="2567" />
      </div>
      <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded-lg">
        Assign
      </button>
    </form>
  );
}
```

### 4.3 สร้าง Admin Page
> **หมายเหตุ Next.js App Router:** ไฟล์ page ต้องชื่อ `page.tsx` ภายใน directory ย่อย

> **`frontend/app/admin/` ยังไม่มีในโปรเจค** — สร้าง directories ก่อน:
> ```bash
> mkdir frontend\app\admin
> mkdir frontend\app\admin\rbac-management
> ```

สร้าง `frontend/app/admin/rbac-management/page.tsx`:

```tsx
"use client";

import { useState, useEffect } from "react";
import { UserTable } from "@/components/UserTable";
import { TeacherClassroomAssignmentForm } from "@/components/TeacherClassroomAssignmentForm";
import { api } from "@/lib/api";

export default function RBACManagementPage() {
  const [users, setUsers] = useState([]);

  useEffect(() => {
    api.get("/api/v1/admin/users").then(data => setUsers(data));
  }, []);

  const handleRoleChange = (userId: string, newRole: string) => {
    api.put(`/api/v1/admin/users/${userId}/role`, { role: newRole }).then(() => {
      // Refresh users
    });
  };

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">🔐 จัดการสิทธิ์และโหมดโรงเรียน</h1>
      
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">👥 จัดการผู้ใช้</h2>
        <UserTable users={users} onRoleChange={handleRoleChange} />
      </div>
      
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">🏫 กำหนดครู → ห้องเรียน</h2>
        <TeacherClassroomAssignmentForm />
      </div>
    </div>
  );
}
```

---

## Step 5: Integration Testing (Day 9-10)

### 5.1 Test Teacher Access (Default Mode)
```bash
# Login as teacher
# Try to access students in assigned classroom - should succeed
# Try to access students in other classroom - should fail
```

### 5.2 Test Teacher Access (School Mode)
```bash
# Enable school mode for school
# Login as teacher
# Try to access students in any classroom in school - should succeed
# Try to access students in other school - should fail
```

### 5.3 Test School Admin Access
```bash
# Login as school admin
# Try to access all data in school - should succeed
# Try to access data in other school - should fail
```

### 5.4 Test Admin Access
```bash
# Login as admin
# Try to access all data - should succeed
```

### 5.5 Performance Testing
```bash
# Run query performance tests
# Compare before/after RLS
# Optimize if necessary
```

---

## Verification Checklist

- [ ] Migration สำเร็จโดยไม่มี error
- [ ] RLS policies ทำงานถูกต้อง
- [ ] RBAC dependencies ทำงานถูกต้อง
- [ ] `frontend/lib/api.ts` สร้างแล้ว (Phase 0 Step 9)
- [ ] Admin UI สามารถจัดการ users ได้
- [ ] Admin UI สามารถ assign ครู → ห้องเรียนได้
- [ ] Admin UI สามารถ toggle school mode ได้
- [ ] Teacher access ใน default mode ถูกต้อง
- [ ] Teacher access ใน school mode ถูกต้อง
- [ ] School admin access ถูกต้อง
- [ ] Admin access ถูกต้อง
- [ ] Performance ไม่ลดลงมากกว่า 10%
- [ ] Audit logging ทำงานถูกต้อง

---

## Next Steps

เมื่อ Phase 1 เสร็จสมบูรณ์ ให้ดำเนินการต่อไปยัง **Phase 2: Student Anonymization & PDPA**
