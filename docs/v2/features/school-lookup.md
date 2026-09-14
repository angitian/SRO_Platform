# ค้นหา + ตรวจสอบโรงเรียน (School Lookup & Verify) — v2

## สรุป

ครูกรอกชื่อโรงเรียน / รหัสสถานศึกษา 10 หลักตอนตั้งค่าครั้งแรก (first-run wizard และหน้า
`/plugins/kru/profile`) โดยระบบค้นหาและตรวจสอบกับข้อมูลราชการ **MOE 2568**
("สถานศึกษาตามสังกัดของประเทศไทย 2568") ที่ import ไว้ใน table `schools`
แทนการเปิด Power BI ของ สพฐ. ในแท็บใหม่ (ยังเก็บลิงก์ Power BI ไว้เป็นแหล่งอ้างอิงสำรอง)

## แหล่งข้อมูลและลิขสิทธิ์

- **ไฟล์**: `docs/v2/school68.xlsx` (55,628 โรงเรียน, 21 คอลัมน์) จาก
  [catalog.moe.go.th](https://catalog.moe.go.th) — ศูนย์ข้อมูลการศึกษา กระทรวงศึกษาธิการ
- **สัญญาอนุญาต**: Open Data Common (ข้อมูลสาธารณะ) — นำไปใช้ต่อได้โดยอ้างอิงแหล่งที่มา
- **PDPA**: ชื่อโรงเรียน/รหัสสถานศึกษาเป็นข้อมูลของหน่วยงาน (ไม่ใช่ข้อมูลส่วนบุคคล)
  → ไม่ต้องผ่าน encryption path และไม่ติด PDPA
- **รอบอัปเดต**: ข้อมูลราชการออกปีละครั้ง → ต้อง rerun seed script เมื่อได้ไฟล์ใหม่

## หมายเหตุ: Power BI publish-to-web เชื่อม API โดยตรงไม่ได้

ลิงก์ `https://app.powerbi.com/view?r=...` เป็น publish-to-web ของคลังข้อมูลสถิติ สพฐ.
Power BI REST API (Execute Queries / XMLA / Export) ใช้ได้เฉพาะ dataset ใน workspace
ที่เราเป็นเจ้าของ (ต้อง Azure AD app + OAuth + License Pro/PPU/Premium) —
รายงานนี้เป็นของ สพฐ. ไม่ใช่ของเรา จึง **ไม่สามารถ** เรียก API ตรงๆ ได้
(ทางเลือกทางการคือ MOE Data Exchange API `GetSchoolID` — ต้องยื่นขอ API-Key กับ สป.ศธ.)

## Endpoints

| Method | Path | Auth | คำอธิบาย |
|--------|------|------|----------|
| GET | `/api/v1/schools/search?q=<ข้อความ>&limit=10` | ต้อง login | ค้นชื่อโรงเรียน (ILIKE) หรือ prefix รหัส |
| GET | `/api/v1/schools/verify?school_id=<10 หลัก>` | ต้อง login | ตรวจรหัส → `{found, school}`; 422 ถ้ารูปแบบผิด |

Response schema (`SchoolRead`): `code, name, department_code, department_name,
province, district, sub_district, postcode, school_type, latitude, longitude`

## โครงสร้างข้อมูล (table `schools`)

เพิ่มคอลัมน์ (nullable, migration `add_school_master_data`):

| คอลัมน์ | ชนิด | หมายเหตุ |
|--------|------|----------|
| `department_code` | String(2) | รหัสสังกัด (เช่น "10" = สพฐ., "30" = เอกชน) |
| `department_name` | String(255) | ชื่อสังกัด |
| `sub_district` | String(100) | ตำบล |
| `postcode` | String(5) | รหัสไปรษณีย์ |
| `latitude` / `longitude` | Numeric(10,7) | พิกัด GPS |
| `data_source` | String(255) | `MOE catalog school68` |
| `data_year` | String(4) | `2568` |

คอลัมน์ธุรกิจเดิม (`school_mode_enabled`, `default_standards`, `is_active`,
`academic_levels`) จะไม่ถูก seed ทับเด็ดขาด

## Seed ข้อมูล

```bash
# จาก backend/
python scripts/seed_obec_schools.py                  # ใช้ docs/v2/school68.xlsx
python scripts/seed_obec_schools.py path/to/new.xlsx # ไฟล์ปีใหม่
```

- อ่านแบบ stream (openpyxl read_only), batch 1,000 แถว
- **Idempotent upsert** โดย `code` (INSERT ... ON CONFLICT DO UPDATE)
- **ไม่ลบแถว** — แถวที่ครูสร้างไว้ (ผ่าน `_get_or_create_school`) จะถูกอัปเดตเฉพาะ
  คอลัมน์ master เท่านั้น
- นับ inserted ผ่าน trick `xmax = 0` (แยกของใหม่กับที่อัปเดต)

## Frontend

- `frontend/components/kru/school-search.tsx` — autocomplete (debounce 300ms, ≥2 ตัวอักษร,
  ค้น `/schools/search`), เลือกแล้ว fill ชื่อ + รหัส + สังกัด
- `frontend/components/kru/school-verify.tsx` — ตรวจรหัส 10 หลักอัตโนมัติ
  (debounce 400ms) → "ตรงกับข้อมูล MOE 2568" / "ไม่พบรหัสนี้" / error
  - ถ้าเลือกจาก autocomplete (presetSchool) จะไม่เรียก API ซ้ำ
- ใช้งานใน: `first-run-wizard.tsx` (StepProfile) และ `app/plugins/kru/profile/page.tsx`
- **Fallback**: ถ้าไม่พบรหัสในข้อมูล (โรงเรียนเปิดใหม่หลังปี 2568) ครูติ๊ก
  "บันทึกต่อโดยไม่ยืนยัน" ได้ + เก็บลิงก์ Power BI ไว้ให้ค้นหาอ้างอิง

## Tests

- Backend: `backend/tests/test_schools_api.py` — unit (clean_str/parse_float/map_row) +
  API (search/verify/auth/422)
  - หมายเหตุ: async tests เขียนแบบ strict-mode compatible (`@pytest.mark.asyncio`)
    เพราะ pytest-asyncio ≥1.0 ยกเลิก `asyncio_mode=auto`
- Frontend: `frontend/__tests__/kru/school-search.test.tsx` — debounce, suggestion,
  select, verify found/not-found, preset skip

## การอัปเดตข้อมูลประจำปี

1. ดาวน์โหลดไฟล์ใหม่จาก catalog.moe.go.th (เช่น "สถานศึกษาตามสังกัดของประเทศไทย 2569")
   วางที่ `docs/v2/`
2. แก้ `DATA_SOURCE` / `DATA_YEAR` ใน `backend/app/services/school_import.py`
3. รัน seed script อีกครั้ง (upsert — ปลอดภัยกับข้อมูลเดิม)
