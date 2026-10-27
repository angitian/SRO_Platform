# components/app-directory — App Directory (UX/UI v2)

## วัตถุประสงค์ (Why)

คลังแอปพลิเคชัน `/apps` — เปิดตัว catalog โมดูลทั้งหมดของแพลตฟอร์ม พร้อม tier
(ใช้ฟรี / Pro / School License) และกติกาเข้าถึงตามโหมด (SCHOOL/STANDALONE) + role
— เป็นทั้ง "ทางเข้า" และ "ป้ายโฆษณา" ของระบบนิเวศ

## ไฟล์

| ไฟล์ | บทบาท |
|---|---|
| `AppDirectoryGrid.tsx` | Grid + filter tabs (ทั้งหมด/จัดการเรียนรู้/ตารางและเวลา/งานบริหาร/เอกสาร-ราชการ) + dialog 🔒 เมื่อเจอแอปที่ lock |
| `ModularAppCard.tsx` | การ์ดแอป: icon, ชื่อ, tier badge, คำอธิบาย, ปุ่ม [เปิดใช้งาน] หรือ [🔒 เหตุผล] |

## ข้อมูล catalog

`frontend/lib/constants/app-directory.ts` — `APP_CATALOG` (routes จริงทั้งหมด) +
`APP_ACCESS` (role rules) + `resolveAppAccess(mode, role)` — **UI gate เท่านั้น**
backend RBAC ยังบังคับสิทธิ์จริง (เช่น pacing 403 สำหรับ teacher)

## Tier semantics

- `FREE` — ทุกคน
- `PRO` — teacher+ (gradebook/analytics)
- `SCHOOL_LICENSE` — โหมด SCHOOL + role ที่มีสิทธิ์; ใน STANDALONE → 🔒 สำหรับโรงเรียน
- **Super admin bypass (ADR-0019):** role `admin` (effective role) เข้าถึง
  SCHOOL_LICENSE ได้ทุกโหมด — dev/ทดสอบสะดวก; สลับเป็นบทบาทอื่น (RoleSwitcher)
  → bypass หายอัตโนมัติ (เห็นล็อกตามบทบาทนั้นจริง)

## หมายเหตุ

- Type ใน `frontend/types/app-directory.ts` — ตรงกันกับ catalog constant
- ทดสอบ: `__tests__/components/app-directory/app-access.test.ts` (pure function)
