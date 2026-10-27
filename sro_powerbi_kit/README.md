# SRO Power BI Extraction Kit

ชุดเครื่องมือสำหรับดึงข้อมูลจากรายงาน Power BI สาธารณะของ
**ศูนย์เทคโนโลยีสารสนเทศ สำนักงานปลัดกระทรวงศึกษาธิการ (สป.ศธ.)** —
พร้อมฐานข้อมูล `master_edu.db` ที่ normalize แล้ว สำหรับนำไปต่อยอด
บนเครื่องอื่น (เพิ่มข้อมูลเสริม / สร้างระบบวิเคราะห์ในแอป)

> ข้อมูล: สถิติสถานศึกษาทั้งประเทศ 5 ปีการศึกษา (2565–2569) — โรงเรียน
> 58,223 แห่ง · นักเรียน/ครู แยกเพศรายโรงเรียน·ปี·เทอม

---

## 1. องค์ประกอบแพคเกจ

```
sro_powerbi_kit/
  README.md                 # ← เอกสารนี้
  requirements.txt          # dependencies (requests, pandas)
  backend/
    scripts/
      powerbi_extract.py    # API client + extractor (ตัวหลัก)
      powerbi_load_db.py    # โหลด CSV → powerbi_edu.db
      optimize_master_db.py # normalize → master_edu.db
  powerbi/
    master_edu.db           # ★ DB วิเคราะห์พร้อมใช้ (star schema ~48MB)
    README.md               # เอกสารละเอียด pipeline (schema, caveats)
    output/                 # (สร้างเองเมื่อรัน extract/dump)
```

สคริปต์ทั้งหมดค้นหาโฟลเดอร์ `powerbi/` โดยอิงจาก path ของตัวเอง
(`parents[2]` จาก `backend/scripts/`) — จึงต้องคงโครงสร้างนี้ไว้เสมอ

## 2. ติดตั้ง

```bash
# ต้องการ Python 3.11+
pip install -r requirements.txt

# บน Windows (console cp1252 อ่านไทยใน help/log ไม่ได้) ให้ตั้งก่อนรัน:
set PYTHONIOENCODING=utf-8        # cmd
$env:PYTHONIOENCODING="utf-8"     # PowerShell
```

## 3. การเชื่อมต่อ API

### 3.1 แหล่งข้อมูล (2 รายงาน)

| Report | Resource Key | เนื้อหา |
|---|---|---|
| `5542bdf6-9363-4c36-b816-c58dc7e99825` | `5542bdf6` | Dashboard 3 หน้า: KPI, ภาค/ระดับ/สังกัด, ตารางโรงเรียน, pivot, แผนที่ 77 จังหวัด |
| `4d9a44e8-b3d9-4b67-a62e-80c69247683d` | `4d9a44e8` | ตาราง นักเรียน+บุคลากรแยกเพศรายโรงเรียน, KPI 12 ใบ, ขนาด รร., แผนที่ |

Embed URLs (public, ไม่ต้อง login):

```
https://app.powerbi.com/view?r=eyJrIjoiNTU0MmJkZjYtOTM2My00YzM2LWI4MTYtYzU4ZGM3ZTk5ODI1IiwidCI6IjNlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ%3D%3D
https://app.powerbi.com/view?r=eyJrIjoiNGQ5YTQ0ZTgtYjNkOS00YjY3LWE2MmUtODBjNjkyNDc2ODNkIiwidCI6IjNlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ%3D%3D
```

### 3.2 หลักการเชื่อมต่อ (ไม่ใช้ token — public embed)

1. **ดึง `resourceKey`** จาก embed URL — token `?r=...` เป็น base64-urlsafe ของ JSON `{"k": "<resourceKey>", "t": "<tenantId>", "c": ...}` (ฟังก์ชัน `decode_resource_key`)
2. **ดึง `api` base** จากหน้า embed (regex ใน HTML) — เช่น `https://wabi-east-asia-a-primary-api.analysis.windows.net`
3. **API endpoints ที่ใช้** (ทุกคำสั่ง):
   - `GET {api}/public/reports/{resourceKey}/modelsAndExploration?preferReadOnlySession=true` — report definition (pages, visuals, query/filter configs)
   - `GET {api}/public/reports/{resourceKey}/conceptualschema` — schema ของ semantic model (entities/fields/measures)
   - `POST {api}/public/reports/querydata?synchronous=true` — ส่ง SemanticQuery (protodash) เพื่อดึง data rows
4. **ข้อจำกัด server**: ส่งได้สูงสุด ~30,000 แถว/query → `dump` แบ่งหน้าด้วย `--page-by` (เช่น ปี × จังหวัด) อัตโนมัติ

### 3.3 Entities สำคัญของโมเดล

| Entity | เนื้อหา | ฟิลด์เด่น |
|---|---|---|
| `WarehouseSchoolViewsTotalSizeProvince` | รร.×ปี×เทอม (แหล่งหลัก) | `SchoolID`, `SchoolName`, `AcademicYear`, `Semester`, geo ทั้งหมด, `ขนาดสถานศึกษา`, `Sum.จำนวนนักเรียน` |
| `WarehouseSchoolViewsTotal` | รร.×ชั้น×อายุ×เพศ×สัญชาติ | `SchoolID`, `SchoolName`, `gander` ('1'=ชาย/'2'=หญิง), `CountStudent` |
| `WarehouseSchoolTeacherViewsTotalTeacher` | รร.×วุฒิ×ตำแหน่ง | `SchoolID`, `countBoy`/`countGirl` (เพศ**ครู**), `CountTeacher` |
| `WarehouseViewSchoolStatusSizeProvince` | สถานะ (ปกติ/ยุบเลิก/ถ่ายโอน) | status fields |
| `mas_สังกัด` | ตารางสังกัด (join กับ school view) | `สังกัด`, `หน่วยงาน` |

## 4. การเรียกใช้ (รันจาก root ของ kit)

```bash
# ─── 1) ดึงทุก visual ของรายงาน → CSV (ใส่ --url ของ report 2 ก็ได้) ───
python backend/scripts/powerbi_extract.py extract
python backend/scripts/powerbi_extract.py extract --url "<embed url report 2>"

# ─── 2) dump ตารางใหญ่แบบ paged (กัน cap 30k) ───
#    dump หลักของโรงเรียน (canonical coverage — dims น้อยที่สุด)
python backend/scripts/powerbi_extract.py dump \
  --url "<embed url report 2>" \
  --entity WarehouseSchoolViewsTotalSizeProvince \
  --dim "...:AcademicYear:academic_year" \
  --dim "...:Semester:semester" \
  --dim "...:SchoolID:school_code" \
  --dim "...:SchoolName:school_name" \
  --measure "...:Sum.จำนวนนักเรียน:0:student_count" \
  --page-by "...:AcademicYear" --page-by "...:ProvinceNameThai"

#    dump เพศนักเรียน (ที่ทำ master ตัวนี้ — ตรง KPI เป๊ะ)
python backend/scripts/powerbi_extract.py dump \
  --url "<embed url report 2>" \
  --entity WarehouseSchoolViewsTotal \
  --dim "WarehouseSchoolViewsTotal:AcademicYear:academic_year" \
  --dim "WarehouseSchoolViewsTotal:Semester:semester" \
  --dim "WarehouseSchoolViewsTotal:SchoolID:school_code" \
  --dim "WarehouseSchoolViewsTotal:SchoolName:school_name" \
  --dim "WarehouseSchoolViewsTotal:gander:gander" \
  --measure "WarehouseSchoolViewsTotal:CountStudent:0:student_count" \
  --page-by "WarehouseSchoolViewsTotal:AcademicYear" \
  --page-by "WarehouseSchoolViewsTotal:ProvinceNameThai"
#    → powerbi/output/reports/4d9a44e8.../dump_WarehouseSchoolViewsTotal.csv
#    (rename เป็น dump_student_gender.csv แล้วใช้กับ optimize ได้)

# ─── 3) โหลด CSV ทั้งหมดลง SQLite (rebuild powerbi_edu.db จากศูนย์) ───
python backend/scripts/powerbi_load_db.py

# ─── 4) normalize → master_edu.db + visual_data_backup.db ───
python backend/scripts/optimize_master_db.py
#    ⚠️ จะลบ/เขียนทับ master_edu.db ที่ default path — สำรองก่อน
#    หรือใช้ --master <path ใหม่> --src <db ต้นทาง> --gender-csv <csv>
```

### ตัวเลือกของ `dump` ที่มีประโยชน์

- `--dim entity:prop[:name]` — เพิ่ม dimension (repeatable)
- `--measure entity:prop:func[:name]` — Sum/Average/Count ของคอลัมน์
- `--raw-measure entity:prop[:name]` — เลือก **Measure** ที่สร้างไว้ในโมเดลโดยตรง
  (อย่าง `จำนวนนักเรียนเพศชาย` — แต่ระวัง: measure คำนวณต่างจาก `gander`!)
- `--where` / `--page-by entity:prop` — filter / แบ่งหน้า recursive
- `--max-pages N` — จำกัดจำนวน query (ใช้ทดสอบก่อน run เต็ม)
- `--debug` — เซฟ raw JSON ของ query/response ไปดูโครงสร้าง

## 5. โครงสร้างข้อมูลใน `master_edu.db` (star schema — ใช้ตัวนี้วิเคราะห์)

| ตาราง | แถว | เนื้อหา |
|---|---|---|
| `dim_subdistricts` | 7,420 | `subdistrict_id` PK → ตำบล/อำเภอ/จังหวัด/ภาค |
| `dim_agencies` | 2,409 | `agency_id` PK → สังกัด/org/dept/เขตพื้นที่ |
| `dim_schools` | 58,223 | `school_code`(INT) PK + ชื่อ + refs 2 dim |
| `fact_school_stats` | 504,829 | รร.×ปี×เทอม — นักเรียนรวม/ชาย/หญิง, ครูรวม/ชาย/หญิง, `school_size` + `school_size_raw` |

- PK ของ fact: `(school_code, academic_year, semester)` + index `idx_fact_year_sem`
- `school_size_raw` = ค่าดิบเฉพาะแถวที่ไม่ standard (NULL = เป็น 4 หมวดไทยอยู่แล้ว)
- `student_male/female` มาจาก `gander` '1'/'2' (ตรง KPI เป๊ะ) — **ห้ามใช้
  measures `จำนวนนักเรียนเพศชาย/หญิง`** (คำนวณต่างจาก gander)
- 6,602 แถวมี student_count แต่ไม่มีเพศ (รร.ไม่มีแถวใน view รายละเอียด)
- `school_size` ถูก derive จาก student_count (เกณฑ์ OBEC): ≤119 เล็ก / 120–719 กลาง / 720–1679 ใหญ่ / ≥1680 ใหญ่พิเศษ

ตัวอย่าง star join (รร. พญาไท 2569/1):

```sql
SELECT s.school_code, s.school_name, sd.subdistrict_name, sd.district_name,
       sd.province_name, a.agency_name, f.student_count, f.student_male,
       f.student_female, f.teacher_count, f.school_size
FROM fact_school_stats f
JOIN dim_schools s USING(school_code)
LEFT JOIN dim_subdistricts sd USING(subdistrict_id)
LEFT JOIN dim_agencies a USING(agency_id)
WHERE s.school_code = 1010720001 AND f.academic_year = 2569 AND f.semester = 1;
```

## 6. การเพิ่มข้อมูลเสริม (เช่น พิกัด GPS / ข้อมูลอุดมศึกษา)

หลักการ: `master_edu.db` เป็น reference **read-mostly** — เพิ่มข้อมูลเป็น
"ตารางข้างเคียง" keyed โดย `school_code` (10 หลักตัวเลข) ไม่แก้ fact เดิม

### 6.1 พิกัด GPS ของโรงเรียน

```sql
CREATE TABLE school_geo (
  school_code INTEGER PRIMARY KEY REFERENCES dim_schools(school_code),
  lat         REAL,
  lng         REAL,
  source      TEXT,          -- เช่น 'OBEC GIS' / 'Google' / 'manual'
  updated_at  TEXT
);
CREATE INDEX idx_geo_bbox ON school_geo(lat, lng);
```

```python
import pandas as pd, sqlite3
geo = pd.read_csv("school_coords.csv")      # ต้องมีคอลัมน์ school_code,lat,lng
con = sqlite3.connect("powerbi/master_edu.db")
geo.to_sql("school_geo", con, if_exists="replace", index=False)
# query ใช้: SELECT * FROM fact_school_stats f
#            JOIN school_geo g USING(school_code) WHERE ...
```

### 6.2 ข้อมูลระดับอุดมศึกษา (มหาวิทยาลัย/ปริญญา/ภาควิชา)

ถ้ามีแหล่งข้อมูลใหม่เป็น CSV/Excel/ฐานอื่น:

```python
higher = pd.read_csv("university_programs.csv")
# สร้างตารางแยก — key อาจเป็นรหัสสถาบันอุดมศึกษาเอง (ไม่ใช่ school_code 10 หลัก)
higher.to_sql("higher_ed_programs", con, if_exists="replace", index=False)
```

- ถ้าข้อมูลผูกกับโรงเรียน → join ด้วย `school_code`
- ถ้าเป็นระดับสถาบันอื่น → สร้าง `dim_<entity>` ของตัวเอง + fact ใหม่
  (ลอก pattern `dim_schools`/`fact_school_stats` ใน optimize_master_db.py)
- ถ้าต้องการดึงจากรายงาน Power BI ใหม่ → ใช้ `dump --entity <ใหม่>` เหมือนเดิม

### 6.3 การ rebuild master ใหม่ทั้งก้อน

```
สำคัญ: optimize_master_db.py อ่านต้นทางจาก powerbi_edu.db (ใน kit นี้ไม่มี —
ส่ง master มาให้พร้อมใช้) + gender CSV (dump ใหม่เอง) → ถ้ารันโดยไม่มี
source จะสร้าง master ใหม่จากของที่มีในเครื่องเท่านั้น (เพศจะเป็น NULL!)
→ สำรอง master เดิมก่อน หรือใช้ --master <path อื่น>
```

## 7. Checklist ตรวจความถูกต้อง (เทียบหน้าเว็บ)

| KPI (2569/1) | ต้องได้ | query |
|---|---|---|
| โรงเรียน | 55,341 | `COUNT(*)` WHERE y=2569,s=1 |
| นักเรียน | 11,508,493 | `SUM(student_count)` |
| เพศชาย | 5,946,475 | `SUM(student_male)` |
| เพศหญิง | 5,562,018 | `SUM(student_female)` |
| ครู | 647,542 (ช 185,204/ญ 462,338) | `SUM(teacher_*)` |
| gender ตรง | 0 rows | `WHERE student_male+student_female != student_count` |

## 8. หมายเหตุ / ข้อจำกัด

- API เป็น **undocumented public endpoint** ของ Power BI — อาจเปลี่ยนได้
  (โครงสร้างยืนยันใน source ของหน้า embed; ยิงได้จริงจนถึงปัจจุบัน)
- server cap ~30,000 แถว/query → `dump` แบ่งด้วย `--page-by` อัตโนมัติ
- **คำเตือน group-by**: view โรงเรียนมีแถวที่ dim ว่าง — group ด้วย dims เยอะ
  จะทิ้งแถวเหล่านั้น (SUM ต่ำกว่าจริง ~0.5%) → dump canonical ใช้ dims น้อย
  (ปี,เทอม,รหัส,ชื่อ) + merge dims ทีหลัง (ดู powerbi/README.md)
- ข้อมูลเป็นสถิติสาธารณะ — ระวัง PDPA เมื่อเผยแพร่ต่อ
- สคริปต์ทั้งหมด idempotent — rebuild ใหม่ได้เสมอจาก source เดิม
