# ADR-0021: Feature Permission Registry (หน้าจัดการสิทธิ์ฟีเจอร์รายระดับ)

- สถานะ: Accepted
- วันที่: 2026-10-14
- เกี่ยวข้อง: `app/services/permission_service.py`, `app/api/v1/permissions.py`,
  `app/models/feature_permission.py`, frontend
  `components/admin/rbac/FeaturePermissionPanel.tsx` (tab 4 ใน `/admin/rbac-management`)

## บริบท (Context)

- สิทธิ์การเข้าถึงฟีเจอร์ถูก hardcode อยู่ 2 จุด: frontend `APP_ACCESS`
  (`lib/constants/app-directory.ts`) + backend `require_role([...])` ต่อ endpoint
  — การเปลี่ยนสิทธิ์ต้องแก้โค้ด + deploy
- ต้องการให้ admin จัดการ "ครูระดับไหนใช้ฟีเจอร์อะไรได้" ได้เอง และรองรับ
  per-school feature licensing (B2B) โดยที่ backend ยังเป็นตัวบังคับจริง (ADR-0019)

## การตัดสินใจ (Decision)

1. **Registry 2 ชั้น** (ตารางใหม่ — migration `feature_permission_tables`):
   - `feature_permissions` (global): `(feature_key, role, allowed)` unique
   - `school_feature_overrides` (per-school): `(school_id, feature_key, role, allowed)` unique
2. **ลำดับ resolve:** school override → global row → **built-in default matrix**
   (mirror ของ hardcode เดิม = safety floor — registry ว่าง = พฤติกรรมเดิม 100%)
3. **`admin` (superuser) เข้าได้ทุกฟีเจอร์เสมอ** (bypass — mirror resolveAppAccess)
4. **API:** `GET /permissions/matrix` (admin เลือกโรงเรียนได้, school_admin บังคับ
   โรงเรียนตัวเอง — ADR-0009) · `PUT /permissions/global` (**admin เท่านั้น**) ·
   `PUT /permissions/school` (admin หรือ school_admin ของโรงเรียนนั้น) ·
   `GET /permissions/effective` (สิทธิ์ของผู้ใช้ปัจจุบัน — ขับ FE gate)
5. **Dependency `require_feature(feature_key)`** แทน `require_role` ในโมดูล gated —
   V1 ผูกแล้ว: `staff-directory` (ทุก endpoint), `pacing`, `timetable-admin`,
   `govdoc` (view) — เฉพาะที่ default matrix **ตรงเป๊ะ** กับ gate เดิม (zero-regression)
6. **FE gate data-driven:** `permission-store` โหลด `/permissions/effective` →
   `resolveAppAccess(app, {mode, role, effective})` — effective ชนะ `APP_ACCESS`
   hardcode (fallback เมื่อ API ไม่ตอบ)
7. **UI = tab 4 ใน `/admin/rbac-management`** (`FeaturePermissionPanel`):
   โหมด Global (admin แก้ได้) + โหมดรายโรงเรียน (tri-state inherit/allow/deny;
   admin เลือกโรงเรียน, school_admin แก้เฉพาะโรงเรียนตัวเอง)

## เหตุผล (Why)

- ไม่ทำ dynamic RBAC เต็มรูปแบบ (ทุก endpoint อ่านจาก DB): ใหญ่ + เสี่ยง —
  ใช้ default matrix เป็น floor + migrate ทีละโมดูลเฉพาะที่ match เป๊ะ
- 2 ตาราง (ไม่ใช่ JSON บน schools) → audit ได้ (updated_by) + merge ได้
- `allowed: null` (ลบ row) = inherit — UI ส่งเฉพาะเซลล์ที่เปลี่ยน

## ผลที่ตามมา (Consequences)

- ดี: เปลี่ยนสิทธิ์ฟีเจอร์โดยไม่ deploy; school override = B2B licensing;
  FE+BE ใช้แหล่งเดียวกันผ่าน effective
- เสี่ยง: FE/BE default matrix ซ้ำกัน 2 ที่ (ต้อง mirror — FE เป็น fallback เท่านั้น
  ตัวบังคับจริงคือ BE); โมดูลที่ยังไม่ migrate (mission-control manage,
  executive, gradebook/analytics — teacher-scoped PRO) ยังใช้ `require_role`
  hardcode → การแก้ matrix ของฟีเจอร์นั้นมีผลเฉพาะ FE gate จนกว่า Phase 2b
- ต้องจำ: ทุก endpoint ที่ migrate ต้อง default matrix ตรงกับ role gate เดิม
  (ถ้าไม่ ต้องอัปเดต matrix ก่อน); `require_write_access` ยังต้องใช้คู่กับ
  `require_feature` สำหรับ write
- ไฟล์: `app/models/feature_permission.py`, `app/services/permission_service.py`,
  `app/api/v1/permissions.py`, `alembic/versions/feature_permission_tables.py`,
  `frontend/components/admin/rbac/FeaturePermissionPanel.tsx`,
  `frontend/lib/store/permission-store.ts`, `frontend/types/feature-permission.ts`

## ทางเลือกที่ปฏิเสธ (Alternatives)

- Dynamic RBAC เต็ม (ทุก endpoint เช็ค DB): ใหญ่ แตะ 185 endpoints — ย้าย Phase 2b
- JSON `feature_flags` บน schools: audit/merge ยาก — เลือกตารางแยก
- Sentinel UUID แทน NULL ในตารางเดียว: FK ยุ่ง — เลือก 2 ตารางชัดเจน
