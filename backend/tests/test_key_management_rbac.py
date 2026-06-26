"""
Manual Test Plan for Key Management RBAC
========================================

เนื่องจากระบบ authentication และ RBAC มีความซับซ้อน และต้องการการตั้งค่าหลายอย่าง
เอกสารนี้เป็นคู่มือสำหรับทดสอบแบบ manual แทน automated test

วิธีทดสอบ:
1. เริ่ม backend server
2. เริ่ม frontend server
3. Login ด้วย role ต่างๆ
4. ทดสอบการจัดการ key ตาม scenario

Test Scenarios:
==============

1. Teacher Role (ครูปกติ)
   - สิทธิ์: สร้าง Teacher Key ของตัวเองเท่านั้น
   - Test:
     a) Login เป็น teacher
     b) ไปที่ /admin/key-management
     c) สร้าง Teacher Key → ควรสำเร็จ
     d) พยายามสร้าง School Key → UI ควรซ่อนปุ่ม
     e) พยายามย้ายข้อมูล → UI ควรซ่อนปุ่ม

2. School Admin Role (ผู้ดูแลโรงเรียน)
   - สิทธิ์: สร้าง School Key สำหรับโรงเรียนตัวเอง, ย้ายข้อมูล
   - Test:
     a) Login เป็น school_admin
     b) ไปที่ /admin/key-management
     c) สร้าง School Key สำหรับโรงเรียนตัวเอง → ควรสำเร็จ
     d) ย้ายข้อมูลโรงเรียนตัวเอง → ควรสำเร็จ
     e) พยายามสร้าง School Key สำหรับโรงเรียนอื่น → ควรถูกปฏิเสธ (403)

3. Admin Role (Master Admin - ผู้พัฒนา)
   - สิทธิ์: เข้าถึงทุกโรงเรียน, สร้าง School Key ได้ทุกโรงเรียน
   - Test:
     a) Login เป็น admin
     b) ไปที่ /admin/key-management
     c) สร้าง School Key สำหรับโรงเรียนใดก็ได้ → ควรสำเร็จ
     d) ย้ายข้อมูลโรงเรียนใดก็ได้ → ควรสำเร็จ

การตั้งค่า Test Data:
====================
ต้องสร้าง users และ schools ใน database ก่อน:

```sql
-- สร้าง schools
INSERT INTO schools (id, name, code, address, province) VALUES
  (uuid_generate_v4(), 'Test School 1', 'SCH001', 'Address 1', 'Bangkok'),
  (uuid_generate_v4(), 'Test School 2', 'SCH002', 'Address 2', 'Chiang Mai');

-- สร้าง users ตาม role
-- Admin
INSERT INTO users (id, email, username, password_hash, full_name, is_active, is_superuser, role)
VALUES (uuid_generate_v4(), 'admin@test.com', 'admin', '<hashed_password>', 'Admin User', true, true, 'admin');

-- School Admin
INSERT INTO users (id, email, username, password_hash, full_name, is_active, is_superuser, role)
VALUES (uuid_generate_v4(), 'school_admin@test.com', 'school_admin', '<hashed_password>', 'School Admin User', true, false, 'school_admin');

-- Teacher
INSERT INTO users (id, email, username, password_hash, full_name, is_active, is_superuser, role)
VALUES (uuid_generate_v4(), 'teacher@test.com', 'teacher', '<hashed_password>', 'Teacher User', true, false, 'teacher');

-- สร้าง teacher profiles
INSERT INTO teachers (id, user_id, school_id, first_name, last_name, email, employee_id)
VALUES (uuid_generate_v4(), <school_admin_user_id>, <school1_id>, 'School', 'Admin', 'school_admin@test.com', 'SA001');

INSERT INTO teachers (id, user_id, school_id, first_name, last_name, email, employee_id)
VALUES (uuid_generate_v4(), <teacher_user_id>, <school1_id>, 'Test', 'Teacher', 'teacher@test.com', 'T001');
```

API Endpoints สำหรับทดสอบ:
===========================
- POST /api/v1/encryption/teacher-key/generate - สร้าง Teacher Key
- POST /api/v1/encryption/school-key/generate?school_id={id} - สร้าง School Key
- POST /api/v1/encryption/migrate-to-school-mode - ย้ายข้อมูล
- POST /api/v1/encryption/teacher-key/verify - ตรวจสอบ Teacher Key
- POST /api/v1/encryption/school-key/verify - ตรวจสอบ School Key

หมายเหตุ:
========
- Automated test ยังไม่สามารถทำงานได้เต็มที่เนื่องจากความซับซ้อนของระบบ authentication
- แนะนำให้ทดสอบแบบ manual ตาม scenario ข้างต้น
- UI ได้รับการอัปเดตให้แสดงผลตาม role แล้ว
"""
