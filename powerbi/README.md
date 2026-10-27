# Power BI Data Extraction — ศูนย์ ICT สป.ศธ.

ข้อมูลสถิติสถานศึกษาทั้งประเทศที่ดึงจากรายงาน Power BI สาธารณะของ
ศูนย์เทคโนโลยีสารสนเทศ สำนักงานปลัดกระทรวงศึกษาธิการ
ใช้เป็นข้อมูลอ้างอิง (reference data) สำหรับ SRO Platform V2 — อัปเดตปีละครั้ง

## แหล่งข้อมูล (2 รายงาน ใน workspace เดียวกัน)

| Report | URL (public embed) | เนื้อหาเด่น |
|---|---|---|
| `5542bdf6-9363-4c36-b816-c58dc7e99825` | `https://app.powerbi.com/view?r=eyJrIjoiNTU0MmJkZjYtOTM2My00YzM2LWI4MTYtYzU4ZGM3ZTk5ODI1IiwidCI6IjNlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ==` | Dashboard 3 หน้า: KPI, ภาค/ระดับ/สังกัด, ตารางโรงเรียน, pivot, แผนที่ 77 จังหวัด |
| `4d9a44e8-b3d9-4b67-a62e-80c69247683d` | `https://app.powerbi.com/view?r=eyJrIjoiNGQ5YTQ0ZTgtYjNkOS00YjY3LWE2MmUtODBjNjkyNDc2ODNkIiwidCI6IjNlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ==` | ตาราง นักเรียน+บุคลากรแยกเพศรายโรงเรียน, KPI 12 ใบ, ขนาด รร.<40 คน, แผนที่ |

โมเดลข้อมูลมี **5 ปีการศึกษา (2565–2569)** · entities หลัก:
`WarehouseSchoolViewsTotalSizeProvince` (รร.×ปี×เทอม — 22 cols),
`WarehouseSchoolViewsTotal` (รร.×ชั้น×อายุ×เพศ×สัญชาติ),
`WarehouseSchoolTeacherViewsTotalTeacher` (รร.×วุฒิ×ตำแหน่ง×วิชา),
`WarehouseViewSchoolStatusSizeProvince` (สถานะ ปกติ/ยุบเลิก/ถ่ายโอน) +
master geo tables

## โครงสร้างโฟลเดอร์

```
powerbi/
  powerbi_edu.db        # SQLite reference DB เต็ม ~817 MB (สร้างจาก loader)
  master_edu.db         # normalized star schema ~50 MB (สร้างจาก optimize_master_db.py)
  visual_data_backup.db # archive ของ visual_data/visuals/extract_runs
  output/
    reports/
      <report_id>/
        models.json     # report definition ทั้งฉบับ
        schema.json     # conceptual schema (entities/fields)
        meta.json       # summary per-visual + errors
        dump_*.csv      # ตารางดิบที่ดึงด้วย `dump` (paged)
        pages/<page>/   # CSV ราย visual + raw JSON (--debug)
```

## คำสั่ง (รันจาก repo root)

```bash
# 1) ดึงทุก visual ของรายงาน → CSV (default = report 1)
python backend/scripts/powerbi_extract.py extract
python backend/scripts/powerbi_extract.py extract --url "<report2 embed url>"

# 2) ดึงตารางใหญ่แบบ paged (กัน cap 30,000 แถวของ server)
python backend/scripts/powerbi_extract.py dump \
  --url "<embed url>" --entity WarehouseSchoolViewsTotalSizeProvince \
  --dim "WarehouseSchoolViewsTotalSizeProvince:AcademicYear:academic_year" \
  ... (ดูรายชื่อ --dim ทั้งหมดในคำสั่งที่ใช้จริงใน docs/history) \
  --page-by "WarehouseSchoolViewsTotalSizeProvince:AcademicYear" \
  --page-by "WarehouseSchoolViewsTotalSizeProvince:ProvinceNameThai"

# 3) โหลด CSV ทั้งหมดลง SQLite
python backend/scripts/powerbi_load_db.py

# 4) สร้าง master DB แบบ normalize + แยก backup ของ visual_data
python backend/scripts/optimize_master_db.py
```

## ตารางใน powerbi_edu.db

| ตาราง | เนื้อหา |
|---|---|
| `extract_runs` | metadata ต่อรายงาน (report_id, model, dataset, เวลาดึง) |
| `visuals` | inventory ราย visual (page, ชนิด, จำนวนแถว, truncated, total, errors) |
| `visual_data` | ข้อมูลทุกแถวของทุก visual (long format) |
| `school_records` | รร.×ปีการศึกษา×เทอม — 19 cols (รหัส, ชื่อ, org, จังหวัด/อำเภอ/ตำบล, เขตพื้นที่, ขนาด, ภาค, สังกัด, นักเรียน) |
| `teacher_records` | ครูต่อ รร.×ปี×เทอม (รวม/ชาย/หญิง) |
| `dump_data` | dump อื่นๆ ในอนาคต (long format) |
| **`schools`** | **1 แถวต่อ school_code (ปีล่าสุด) — ตาราง lookup รหัสโรงเรียนสำหรับแอป** |

## ตารางใน master_edu.db (star schema ~50 MB — ใช้ตัวนี้วิเคราะห์)

| ตาราง | เนื้อหา |
|---|---|
| `dim_subdistricts` | 7,420 ตำบล — `subdistrict_id` PK → ตำบล/อำเภอ/จังหวัด/ภาค |
| `dim_agencies` | 2,409 สังกัด — `agency_id` PK → สังกัด/org/dept/เขตพื้นที่ |
| `dim_schools` | 58,223 โรงเรียน — `school_code`(INT) PK + ชื่อ + refs 2 dim |
| `fact_school_stats` | 504,829 แถว รร.×ปี×เทอม — `student_count/male/female`, `teacher_count/male/female`, `school_size` + `school_size_raw` |

- `school_size_raw` = ค่าดิบเฉพาะแถวที่ไม่ standard (582 แถวเก็บเลขดิบ
  เช่น '129'); `school_size` ถูก derive จาก student_count ตามเกณฑ์ OBEC
  (≤119 เล็ก / 120–719 กลาง / 720–1679 ใหญ่ / ≥1680 ใหญ่พิเศษ)
- `student_male/female` มาจาก `dump_student_gender.csv`
  (group by `gander`: '1'=ชาย '2'=หญิง — **ตรง KPI เป๊ะ**)
- ⚠️ ห้ามใช้ measures `จำนวนนักเรียนเพศชาย/หญิง` ในโมเดล —
  คำนวณต่างจาก `gander` (ชาย 6,002,151 vs KPI 5,946,475 ใน 2569/1)
- ครู: `countBoy/countGirl` = เพศ**ครู** (ไม่ใช่นักเรียน)
- 6,602 แถวมี student_count แต่ไม่มีเพศ (รร.อยู่ใน view หลัก
  แต่ไม่มีแถวใน view รายละเอียดนักเรียน) → gender เป็น NULL
- แถวขยะถูกกรองทิ้ง: 385 แถวจาก teacher_records (เช่น academic_year='38374')

## หมายเหตุ

- API เป็น undocumented public endpoint ของ Power BI — อาจเปลี่ยนได้
  (โครงสร้าง endpoint ยืนยันใน source ของหน้า embed)
- server cap 30,000 แถว/query → `dump` split ตาม `--page-by` อัตโนมัติ
- visuals ที่ error `Could not resolve SourceEntity` = entity ถูก rename
  ในโมเดลจริงแล้ว (บันทึกไว้ใน meta.json/visuals.errors)
- ค่า card บางใบเป็น "รวมทุกปี" เพราะ slicer state ของรายงานไม่ได้ส่ง
  กลับใน filterConfig — ดีต่อการวิเคราะห์ (ครบทุกปี) แต่ตัวเลขอาจต่างจาก
  ที่เห็นบนหน้าเว็บ (ซึ่ง filter ปี 2569)
- ข้อมูลเป็นข้อมูลสถิติสาธารณะ — ระวังเรื่อง PDPA เมื่อเผยแพร่ต่อ
  (ดู `.devin/skills/pdpa-compliance`)
- `master_edu.db` integrate เข้า backend แล้ว — bind-mount `:ro` เข้า
  container (เหมือน `obec/obec_curriculum.db`) และอ่านผ่าน
  `plugins/kru/school_directory.py` + `GET /admin/school-directory/*`
  (admin only) — ใช้เป็นตาราง lookup ชื่อ/รหัส/ที่ตั้ง/สังกัด สำหรับ
  autofill ฟอร์มเพิ่มโรงเรียน ดู `frontend/app/admin/README.md`

## ข้อควรรู้เรื่อง group-by (สำคัญต่อการ refresh)

view `WarehouseSchoolViewsTotalSizeProvince` มี **แถวซ้ำต่อโรงเรียนที่คอลัมน์
geo บางตัวเป็น NULL** — เมื่อ group by หลาย dim, Power BI จะ**ทิ้ง group ที่
dim เป็น NULL** → dump แบบ full-dims จะ `SUM(student)` ต่ำกว่าจริง ~0.5%
(เช่น 2569 ได้ 11,451,258 แทนที่จะเป็น 11,508,493 = KPI ในรายงาน)

ดังนั้น pipeline นี้จึง dump โรงเรียน 3 ชุดแล้ว merge ตอน load:

| CSV | dims | บทบาท |
|---|---|---|
| `dump_school_minimal.csv` | ปี,เทอม,รหัส,ชื่อ + SUM(นร.) | **canonical** — ครบทุก รร. + นักเรียนถูกต้อง |
| `dump_WarehouseSchoolViewsTotalSizeProvince.csv` | dims ครบ 17 ตัว | เอา geo/org/ขนาด/ภาค |
| `dump_school_agency.csv` | ปี,เทอม,รหัส + `mas_สังกัด` | สังกัด (อยู่ตารางอื่น, join แล้วหาย 1 แถว) |

loader merge ด้วย `LEFT JOIN` บน (ปี,เทอม,รหัส) — แถวที่ full dump
ไม่มีจะได้ dims เป็น NULL แต่ยังอยู่ในฐานครบ

## การอัปเดตรายปี

รัน 3 คำสั่งข้างบนตามลำดับ — extract จะเขียนทับ CSV ใหม่ทั้งหมด และ
loader สร้าง DB ใหม่จากศูนย์ (idempotent)

**Validation checklist** หลัง refresh (เทียบกับหน้าเว็บ):

- [ ] `school_records` ปีล่าสุด = จำนวนสถานศึกษาใน KPI card
- [ ] `SUM(student_count)` ปีล่าสุด = KPI จำนวนนักเรียน (ต้องมาจาก
      dump_school_minimal — ถ้าต่ำกว่าแปลว่า merge หลุด)
- [ ] `teacher_records` ปีล่าสุด = KPI จำนวนบุคลากร
- [ ] `schools` ≥ จำนวน รร.ปีล่าสุด (รวม รร.ที่ยุบข้ามปี)
- [ ] ตัวเลข KPI ทุกใบมีใน `visual_data` (ค้น `value = '11508493'` ฯลฯ)
- [ ] `fact_school_stats` ปีล่าสุดเทอม 1: `SUM(student_male)`=5,946,475 และ
      `SUM(student_female)`=5,562,018 (KPI เพศนักเรียน)
- [ ] `optimize_master_db.py` log ต้องมี `0 rows where male+female != student_count`
