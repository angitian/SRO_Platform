# RBAC + School Mode — แผนการออกแบบระบบสิทธิ์และโหมดโรงเรียน

> **Purpose:** ออกแบบ Role-Based Access Control (RBAC) และ School Mode ให้ครูในโรงเรียนเดียวกันสามารถแชร์ข้อมูลนักเรียนได้ พร้อม Admin อนุญาตการเข้าถึง  
> **Created:** 2026-05-24  
> **Status:** Planning

---

## 1. ปัญหาปัจจุบัน

| สิ่งที่ถาม | สถานะ | ปัญหา |
|---|---|---|
| **School mode** (ครูในโรงเรียนเดียวกันแชร์ข้อมูล) | ❌ ไม่รองรับ | ไม่มี logic เชื่อมครู → นักเรียนในโรงเรียนเดียวกัน |
| **Teacher → Student access control** | ❌ ไม่รองรับ | ไม่มี Row-Level Security (RLS) สำหรับ `student_performances` |
| **Admin อนุญาตการเข้าถึง** | ❌ ไม่รองรับ | ไม่มี RBAC (Role-Based Access Control) |
| **school_id FK** | ✅ มีอยู่แล้ว | `teachers.school_id`, `students.school_id` มี FK แต่ไม่มีใช้ใน access control |
| **Teacher-classroom mapping** | ❌ ไม่มี | ไม่มี table ระบุว่าครูสอนห้องไหน |
| **Role system** | ❌ ไม่มี | ไม่มี role enum หรือ column |

---

## 2. ท่อเชื่อมที่มีอยู่แล้ว (แต่ยังไม่ใช้)

จาก `KRU_PLUGIN_DATA_STORAGE.md`:

| Table | FK/Column | สถานะการใช้งาน |
|---|---|---|
| `teachers` | `school_id` FK → `schools` | ✅ มี FK ❌ ไม่ใช้ใน access control |
| `students` | `school_id` FK → `schools` | ✅ มี FK ❌ ไม่ใช้ใน access control |
| `teachers` | `subjects` (JSON) | ✅ มี ❌ ไม่ใช้ |
| `teachers` | `academic_levels` (JSON) | ✅ มี ❌ ไม่ใช้ |
| `users` | `is_superuser` (Boolean) | ✅ มี ❌ ไม่เพียงพอ (มีแค่ superuser ไม่มี role อื่น) |

---

## 3. สถาปัตยกรรมที่ต้องสร้าง

```
┌─────────────────────────────────────────────────────────────────┐
│  AUTHENTICATION (มีอยู่แล้ว)                                     │
│  - JWT Token                                                     │
│  - get_current_user() dependency                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  RBAC LAYER (ใหม่)                                               │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Role Definitions:                                          │ │
│  │ - admin: เข้าถึงทุกอย่างในทุกโรงเรียน                 │ │
│  │ - school_admin: เข้าถึงทุกอย่างในโรงเรียนตัวเอง         │ │
│  │ - teacher: เข้าถึงนักเรียนในห้องที่รับผิดชอบ             │ │
│  │ - viewer: เข้าถึงแบบ read-only                              │ │
│  └─────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Permission Checker Middleware:                              │ │
│  │ - check_role(['admin', 'school_admin'])                    │ │
│  │ - check_school_access(school_id)                            │ │
│  │ - check_classroom_access(classroom)                        │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  DATABASE (มีอยู่แล้ว + เพิ่มใหม่)                               │
│  users (เพิ่ม role column)                                      │
│  teacher_classroom_assignments (ใหม่) ← junction table          │
│  Row-Level Security (RLS) policies (ใหม่)                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  SCHOOL MODE LOGIC (ใหม่)                                        │
│  - ครูในโรงเรียนเดียวกัน → เห็นนักเรียนทุกคนในโรงเรียน (ถ้าเปิด) │
│  - ครู → เห็นนักเรียนในห้องที่รับผิดชอบ (default)              │
│  - School Admin → เห็นทุกอย่างในโรงเรียนตัวเอง                 │
│  - Admin → เห็นทุกอย่างในทุกโรงเรียน                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  ADMIN UI (ใหม่)                                                 │
│  - จัดการ users (เพิ่ม/ลบ/แก้ role)                             │
│  - จัดการ teacher-classroom assignments                       │
│  - ตั้งค่า school mode (เปิด/ปิด โหมดแชร์ข้อมูล)                │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Database Schema เพิ่มเติม

### 4.1 เพิ่ม Role Column ใน `users` table

```sql
ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'teacher';
ALTER TABLE users ADD CONSTRAINT chk_role 
    CHECK (role IN ('admin', 'school_admin', 'teacher', 'viewer'));

-- Update existing superusers to admin role
UPDATE users SET role = 'admin' WHERE is_superuser = TRUE;
```

### 4.2 เพิ่ม Junction Table: `teacher_classroom_assignments`

```sql
CREATE TABLE teacher_classroom_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id UUID NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
    classroom VARCHAR(20) NOT NULL,  -- เช่น 'ม.1/1'
    grade_level INTEGER NOT NULL,   -- เช่น 1, 2, 3
    academic_year VARCHAR(10) NOT NULL,  -- เช่น '2567'
    semester VARCHAR(10),           -- เช่น '1', '2'
    is_primary BOOLEAN DEFAULT FALSE,  -- ครูประจำห้องหรือไม่
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(teacher_id, classroom, academic_year, semester)
);

CREATE INDEX idx_teacher_classroom_teacher ON teacher_classroom_assignments(teacher_id);
CREATE INDEX idx_teacher_classroom_classroom ON teacher_classroom_assignments(classroom);
CREATE INDEX idx_teacher_classroom_school ON teacher_classroom_assignments(teacher_id, classroom);
```

### 4.3 เพิ่ม School Mode Setting ใน `schools` table

```sql
ALTER TABLE schools ADD COLUMN school_mode_enabled BOOLEAN DEFAULT FALSE;
-- FALSE = ครูเห็นเฉพาะห้องที่รับผิดชอบ
-- TRUE = ครูในโรงเรียนเดียวกันเห็นนักเรียนทุกคนในโรงเรียน
```

### 4.4 เพิ่ม Audit Log Table (optional แต่แนะนำ)

```sql
CREATE TABLE access_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    role VARCHAR(20),
    action VARCHAR(50),  -- 'read', 'write', 'delete'
    resource_type VARCHAR(50),  -- 'student', 'lesson_plan', 'assessment'
    resource_id UUID,
    school_id UUID REFERENCES schools(id),
    classroom VARCHAR(20),
    ip_address VARCHAR(45),
    user_agent TEXT,
    access_granted BOOLEAN,
    denial_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_access_audit_user ON access_audit_logs(user_id);
CREATE INDEX idx_access_audit_school ON access_audit_logs(school_id);
CREATE INDEX idx_access_audit_created ON access_audit_logs(created_at);
```

---

## 5. Row-Level Security (RLS) Policies

### 5.1 Enable RLS บน `student_performances`

```sql
ALTER TABLE student_performances ENABLE ROW LEVEL SECURITY;

-- Policy 1: Admin เข้าถึงได้ทั้งหมด
CREATE POLICY admin_full_access ON student_performances
    FOR ALL TO authenticated_users
    USING (
        EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = current_user_id() AND u.role = 'admin'
        )
    );

-- Policy 2: School Admin เข้าถึงได้ทั้งหมดในโรงเรียนตัวเอง
CREATE POLICY school_admin_full_access ON student_performances
    FOR ALL TO authenticated_users
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN students s ON s.school_id = t.school_id
            WHERE u.id = current_user_id() 
              AND u.role = 'school_admin'
              AND s.id = student_performances.student_id
        )
    );

-- Policy 3: Teacher เข้าถึงได้ตาม classroom assignment (default mode)
CREATE POLICY teacher_classroom_access ON student_performances
    FOR ALL TO authenticated_users
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN teacher_classroom_assignments tca ON t.id = tca.teacher_id
            JOIN students s ON s.classroom = tca.classroom
            WHERE u.id = current_user_id()
              AND u.role = 'teacher'
              AND s.id = student_performances.student_id
              AND tca.academic_year = (SELECT MAX(academic_year) FROM teacher_classroom_assignments WHERE teacher_id = t.id)
        )
    );

-- Policy 4: Teacher เข้าถึงได้ทั้งหมดในโรงเรียน (school mode enabled)
CREATE POLICY teacher_school_mode_access ON student_performances
    FOR ALL TO authenticated_users
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN schools sch ON t.school_id = sch.id
            JOIN students s ON s.school_id = sch.id
            WHERE u.id = current_user_id()
              AND u.role = 'teacher'
              AND sch.school_mode_enabled = TRUE
              AND s.id = student_performances.student_id
        )
    );

-- Policy 5: Viewer เข้าถึงได้ read-only
CREATE POLICY viewer_read_access ON student_performances
    FOR SELECT TO authenticated_users
    USING (
        EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = current_user_id() AND u.role = 'viewer'
        )
    );
```

### 5.2 Enable RLS บน `lesson_plans`

```sql
ALTER TABLE lesson_plans ENABLE ROW LEVEL SECURITY;

-- Teacher เห็น lesson plans ของตัวเอง
CREATE POLICY teacher_own_lessons ON lesson_plans
    FOR ALL TO authenticated_users
    USING (teacher_id = (SELECT id FROM teachers WHERE user_id = current_user_id()));

-- School Admin เห็นทุก lesson plans ในโรงเรียน
CREATE POLICY school_admin_lessons ON lesson_plans
    FOR ALL TO authenticated_users
    USING (
        EXISTS (
            SELECT 1 FROM users u
            JOIN teachers t ON u.id = t.user_id
            JOIN schools sch ON t.school_id = sch.id
            WHERE u.id = current_user_id()
              AND u.role = 'school_admin'
              AND sch.id = lesson_plans.school_id
        )
    );

-- Admin เห็นทุกอย่าง
CREATE POLICY admin_lessons ON lesson_plans
    FOR ALL TO authenticated_users
    USING (
        EXISTS (SELECT 1 FROM users WHERE id = current_user_id() AND role = 'admin')
    );
```

---

## 6. API Middleware Design

### 6.1 ไฟล์ใหม่: `backend/app/api/dependencies/rbac.py`

```python
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.app.auth.dependencies import get_current_user
from backend.plugins.kru.models import User, Teacher, School

def require_role(allowed_roles: list[str]):
    """Dependency ตรวจสอบ role"""
    async def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' not allowed. Required: {allowed_roles}"
            )
        return current_user
    return role_checker

def require_school_access(school_id: str):
    """Dependency ตรวจสอบสิทธิ์เข้าถึงโรงเรียน"""
    async def school_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ):
        # Admin เข้าถึงได้ทุกโรงเรียน
        if current_user.role == 'admin':
            return current_user
        
        # School Admin เข้าถึงได้เฉพาะโรงเรียนตัวเอง
        if current_user.role == 'school_admin':
            teacher = db.query(Teacher).filter_by(user_id=current_user.id).first()
            if not teacher or str(teacher.school_id) != school_id:
                raise HTTPException(403, "Not authorized for this school")
            return current_user
        
        # Teacher เข้าถึงได้เฉพาะโรงเรียนตัวเอง
        if current_user.role == 'teacher':
            teacher = db.query(Teacher).filter_by(user_id=current_user.id).first()
            if not teacher or str(teacher.school_id) != school_id:
                raise HTTPException(403, "Not authorized for this school")
            return current_user
        
        raise HTTPException(403, "Not authorized")
    return school_checker

def require_classroom_access(classroom: str):
    """Dependency ตรวจสอบสิทธิ์เข้าถึงห้องเรียน"""
    async def classroom_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ):
        # Admin และ School Admin เข้าถึงได้ทุกห้อง
        if current_user.role in ['admin', 'school_admin']:
            return current_user
        
        # Teacher เข้าถึงได้เฉพาะห้องที่รับผิดชอบ
        if current_user.role == 'teacher':
            teacher = db.query(Teacher).filter_by(user_id=current_user.id).first()
            if not teacher:
                raise HTTPException(403, "Teacher profile not found")
            
            # Check school mode
            school = db.query(School).filter_by(id=teacher.school_id).first()
            if school and school.school_mode_enabled:
                # School mode enabled → เข้าถึงได้ทุกห้องในโรงเรียน
                return current_user
            
            # Default mode → เข้าถึงได้เฉพาะห้องที่ assign
            assignment = db.query(TeacherClassroomAssignment).filter_by(
                teacher_id=teacher.id,
                classroom=classroom
            ).first()
            if not assignment:
                raise HTTPException(403, f"Not authorized for classroom {classroom}")
            return current_user
        
        raise HTTPException(403, "Not authorized")
    return classroom_checker

def get_current_teacher(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Teacher:
    """Dependency ดึง teacher record ของ user ปัจจุบัน"""
    if current_user.role not in ['teacher', 'school_admin']:
        raise HTTPException(403, "Not a teacher")
    
    teacher = db.query(Teacher).filter_by(user_id=current_user.id).first()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")
    
    return teacher
```

### 6.2 ตัวอย่างการใช้งานใน API

```python
# backend/app/api/v1/students.py
from fastapi import APIRouter, Depends
from backend.app.api.dependencies.rbac import (
    require_role,
    require_school_access,
    require_classroom_access,
    get_current_teacher
)

router = APIRouter(prefix="/students", tags=["students"])

@router.get("/school/{school_id}")
async def get_students_in_school(
    school_id: str,
    classroom: Optional[str] = None,
    current_user: User = Depends(require_school_access(school_id)),
    db: Session = Depends(get_db)
):
    """ดึงนักเรียนในโรงเรียน (ต้องมีสิทธิ์เข้าถึงโรงเรียน)"""
    query = db.query(Student).filter_by(school_id=school_id)
    if classroom:
        query = query.filter_by(classroom=classroom)
    return query.all()

@router.get("/classroom/{classroom}")
async def get_students_in_classroom(
    classroom: str,
    current_user: User = Depends(require_classroom_access(classroom)),
    db: Session = Depends(get_db)
):
    """ดึงนักเรียนในห้องเรียน (ต้องมีสิทธิ์เข้าถึงห้อง)"""
    return db.query(Student).filter_by(classroom=classroom).all()

@router.post("/assign-classroom")
async def assign_classroom(
    assignment: TeacherClassroomAssignmentCreate,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: Session = Depends(get_db)
):
    """Assign ครู → ห้องเรียน (admin/school_admin เท่านั้น)"""
    # ... implementation
```

---

## 7. Admin UI Design

### 7.1 ไฟล์ใหม่: `frontend/app/admin/rbac-management.tsx`

```tsx
export default function RBACManagementPage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">🔐 จัดการสิทธิ์และโหมดโรงเรียน</h1>
      
      {/* User Management */}
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">👥 จัดการผู้ใช้</h2>
        <UserTable />
      </div>
      
      {/* Teacher-Classroom Assignments */}
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">🏫 กำหนดครู → ห้องเรียน</h2>
        <TeacherClassroomAssignmentForm />
      </div>
      
      {/* School Mode Settings */}
      <div className="bg-white rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">⚙️ ตั้งค่า School Mode</h2>
        <SchoolModeSettings />
      </div>
    </div>
  );
}

function SchoolModeSettings() {
  return (
    <div className="space-y-4">
      {schools.map(school => (
        <div key={school.id} className="flex items-center justify-between p-4 border rounded-lg">
          <div>
            <div className="font-semibold">{school.name}</div>
            <div className="text-sm text-gray-500">
              {school.school_mode_enabled ? '✅ เปิดใช้งาน' : '❌ ปิดใช้งาน'}
            </div>
          </div>
          <Toggle
            checked={school.school_mode_enabled}
            onChange={(checked) => toggleSchoolMode(school.id, checked)}
          />
        </div>
      ))}
    </div>
  );
}
```

---

## 8. ขั้นตอนการ Implement

### Phase 1: Database Schema (1-2 วัน)
- [ ] เพิ่ม `role` column ใน `users`
- [ ] สร้าง `teacher_classroom_assignments` table
- [ ] เพิ่ม `school_mode_enabled` column ใน `schools`
- [ ] สร้าง `access_audit_logs` table (optional)
- [ ] สร้าง Alembic migration
- [ ] Run migration
- [ ] Seed initial data (admin users, test teachers)

### Phase 2: RLS Policies (2-3 วัน)
- [ ] Enable RLS บน `student_performances`
- [ ] Enable RLS บน `lesson_plans`
- [ ] Enable RLS บน `assessment_items`
- [ ] Enable RLS บน `learning_objectives`
- [ ] Create policies สำหรับแต่ละ role
- [ ] Test policies ด้วย SQL queries
- [ ] Document policies

### Phase 3: API Middleware (2-3 วัน)
- [ ] สร้าง `rbac.py` dependencies
- [ ] Implement `require_role()`
- [ ] Implement `require_school_access()`
- [ ] Implement `require_classroom_access()`
- [ ] Implement `get_current_teacher()`
- [ ] เขียน unit tests
- [ ] Update existing endpoints ให้ใช้ dependencies

### Phase 4: Admin UI (3-4 วัน)
- [ ] สร้าง `rbac-management.tsx`
- [ ] Implement `UserTable` component
- [ ] Implement `TeacherClassroomAssignmentForm`
- [ ] Implement `SchoolModeSettings`
- [ ] เชื่อมกับ API endpoints
- [ ] เพิ่ม error handling

### Phase 5: Integration (2-3 วัน)
- [ ] Test teacher access ใน default mode
- [ ] Test teacher access ใน school mode
- [ ] Test school admin access
- [ ] Test admin access
- [ ] Test audit logging
- [ ] Performance testing

### Phase 6: Documentation (1 วัน)
- [ ] Update API documentation
- [ ] Update user manual
- [ ] Update admin manual
- [ ] Create troubleshooting guide

---

## 9. ไฟล์ที่ต้องสร้าง/แก้ไข

| ไฟล์ | สถานะ | หมายเหตุ |
|---|---|---|
| `backend/alembic/versions/xxx_add_rbac_school_mode.py` | ใหม่ | Migration |
| `backend/app/api/dependencies/rbac.py` | ใหม่ | RBAC dependencies |
| `backend/app/api/v1/students.py` | แก้ | เพิ่ม RBAC dependencies |
| `backend/app/api/v1/lesson_plans.py` | แก้ | เพิ่ม RBAC dependencies |
| `backend/app/api/v1/assessments.py` | แก้ | เพิ่ม RBAC dependencies |
| `backend/plugins/kru/models.py` | แก้ | เพิ่ม TeacherClassroomAssignment model |
| `backend/plugins/kru/schemas.py` | แก้ | เพิ่ม schemas ใหม่ |
| `frontend/app/admin/rbac-management.tsx` | ใหม่ | Admin UI |
| `frontend/components/UserTable.tsx` | ใหม่ | User table component |
| `frontend/components/TeacherClassroomAssignmentForm.tsx` | ใหม่ | Assignment form |

---

## 10. Risk Assessment

| Risk | ความเสี่ยง | วิธีลดความเสี่ยง |
|---|---|---|
| RLS policies ซับซ้อนเกินไป | กลาง | เริ่มจาก policies ง่ายๆ ก่อน ทดสอบทีละอัน |
| Performance impact จาก RLS | กลาง | ใช้ indexes ที่เหมาะสม, monitor query performance |
| Bug ทำให้ข้อมูลรั่ว | สูง | Test อย่างละเอียด, ใช้ audit logging, code review |
| School mode สับสน | กลาง | UI ชัดเจน, documentation ละเอียด |
| Migration ล้มเหลว | ต่ำ | Backup DB ก่อน, test บน staging ก่อน |

---

## 11. Success Criteria

- [ ] Admin สามารถเข้าถึงข้อมูลทุกอย่างในทุกโรงเรียนได้
- [ ] School Admin สามารถเข้าถึงข้อมูลทุกอย่างในโรงเรียนตัวเองได้
- [ ] Teacher เข้าถึงได้เฉพาะนักเรียนในห้องที่รับผิดชอบ (default mode)
- [ ] Teacher เข้าถึงได้นักเรียนทุกคนในโรงเรียนเดียวกัน (school mode enabled)
- [ ] Viewer เข้าถึงได้ read-only เท่านั้น
- [ ] Audit logging บันทึกการเข้าถึงทุกครั้ง
- [ ] Admin UI สามารถจัดการ users, assignments, school mode ได้
- [ ] Performance ไม่ลดลงมากกว่า 10% หลังใช้ RLS

---

## 12. Security Considerations

### 12.1 Principle of Least Privilege
- Default role = `teacher` (สิทธิ์น้อยสุด)
- Admin role ต้องได้รับอนุมัติจาก superuser
- School admin ต้องได้รับอนุมัติจาก admin

### 12.2 Audit Trail
- บันทึกทุกการเข้าถึงข้อมูลนักเรียน
- บันทึกทุกการเปลี่ยนแปลง role/permission
- บันทึกทุกการ toggle school mode

### 12.3 Data Encryption
- Sensitive data (special_needs, accommodations) ควร encrypt ที่ rest
- ใช้ TLS สำหรับทุก connection

---

## 13. Testing Strategy

### 13.1 Unit Tests
- Test RBAC dependencies
- Test permission checker functions
- Test RLS policies ด้วย SQL

### 13.2 Integration Tests
- Test teacher access ใน default mode
- Test teacher access ใน school mode
- Test cross-school access (ต้องถูก block)

### 13.3 Security Tests
- Test role escalation attacks
- Test SQL injection ผ่าน RLS
- Test unauthorized access attempts

---

## 14. Rollback Plan

ถ้ามีปัญหาหลัง deploy:

1. **Disable RLS temporarily:**
   ```sql
   ALTER TABLE student_performances DISABLE ROW LEVEL SECURITY;
   ```

2. **Revert migration:**
   ```bash
   alembic downgrade -1
   ```

3. **Restore backup:**
   ```bash
   pg_restore -d sro_app_v2 backup_before_rbac.sql
   ```

---

## 15. Next Steps

1. **เริ่มจาก Phase 1:** สร้าง migration เพิ่ม table/ columns
2. **Phase 2:** Implement RLS policies พื้นฐาน
3. **Phase 3:** Implement API middleware
4. **Phase 4:** สร้าง Admin UI
5. **Phase 5:** Integration test
6. **Phase 6:** Documentation

---

## 16. Dependencies กับ Plan อื่น

| Plan | ความสัมพันธ์ |
|---|---|
| Curriculum Standards Import Pipeline | ไม่เกี่ยวข้อง — สามารถ implement แยกกันได้ |
| Analytics Dashboard | ต้องการ RBAC เพื่อ filter ข้อมูลตามสิทธิ์ |
| KRU Plugin | ต้องการ RBAC เพื่อ control access ต่อ lesson plans |
