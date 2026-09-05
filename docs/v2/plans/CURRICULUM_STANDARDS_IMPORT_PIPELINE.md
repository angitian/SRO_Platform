# Curriculum Standards Import Pipeline — แผนการสร้างท่อเชื่อมมาตรฐานหลักสูตร

> **Purpose:** สร้างท่อเชื่อมจากหน่วยงานภายนอก (OBEC/MOE/Common Core) → Database → KRU Analysis → Dashboard  
> **Created:** 2026-05-24  
> **Status:** Planning

---

## 1. ปัญหาปัจจุบัน

| ส่วน | สถานะ | ปัญหา |
|---|---|---|
| `curriculum_standards` table | ✅ มีอยู่แล้ว | ไม่มีข้อมูลจริง — ยังไม่มีท่อเชื่อม import |
| Admin UI สำหรับ upload | ❌ ไม่มี | Admin ไม่สามารถ import มาตรฐานได้ |
| Import pipeline | ❌ ไม่มี | ไม่มี script สำหรับ parse CSV/JSON จากหน่วยงาน |
| School/Teacher preferences | ❌ ไม่มี | ไม่สามารถเลือกมาตรฐานต่อโรงเรียน/ครูได้ |
| Sync อัตโนมัติ | ❌ ไม่มี | ไม่มี cron job สำหรับ sync จาก API หน่วยงาน |

---

## 2. สถาปัตยกรรมท่อเชื่อมที่ต้องสร้าง

```
┌─────────────────────────────────────────────────────────────────┐
│  ADMIN PANEL (ใหม่)                                              │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ 📥 Import Curriculum Standards                              │ │
│  │                                                             │ │
│  │ [OBEC]  [Upload CSV/JSON]  [Sync API]  [Last Sync: 2d ago]  │ │
│  │ [MOE]   [Upload CSV/JSON]  [Sync API]  [Last Sync: 7d ago]  │ │
│  │ [Common Core] [Upload CSV/JSON]                             │ │
│  │                                                             │ │
│  │ 📊 Status: OBEC 1,250 items ✓ | MOE 890 items ⏳           │ │
│  │                                                             │ │
│  │ 🏫 School Preferences:                                      │ │
│  │   [Select School] → ☑ OBEC ☑ MOE ☐ Common Core           │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  IMPORT PIPELINE (ใหม่)                                          │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ backend/plugins/kru/curriculum_importer.py                  │ │
│  │   - parse_obec_csv(file_path) → List[CurriculumStandard]   │ │
│  │   - parse_moe_json(file_path) → List[CurriculumStandard]    │ │
│  │   - sync_obec_api() → List[CurriculumStandard]              │ │
│  │   - validate_duplicate(standards) → remove duplicates       │ │
│  │   - update_effective_dates(standards)                       │ │
│  │   - bulk_insert_to_db(standards)                             │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  DATABASE (มีอยู่แล้ว + เพิ่มใหม่)                               │
│  curriculum_standards (มีอยู่)                                    │
│  school_curriculum_standards (ใหม่) ← junction table            │
│  teachers (เพิ่ม preferred_standards)                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  KRU EXTRACTION (มีอยู่แล้ว)                                    │
│  lesson plan → LLM → curriculum_alignment check                 │
│  (เทียบกับ curriculum_standards ที่ import มาแล้ว)            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  ANALYTICS DASHBOARD (มีอยู่แล้ว)                              │
│  Tab 1 Section 3: Curriculum Standards Alignment table         │
│  (ดึงจาก curriculum_standards + lesson_plans)                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Database Schema เพิ่มเติม

### 3.1 เพิ่ม Junction Table: `school_curriculum_standards`

```sql
CREATE TABLE school_curriculum_standards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    school_id UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
    standard_id UUID NOT NULL REFERENCES curriculum_standards(id) ON DELETE CASCADE,
    is_active BOOLEAN DEFAULT true,
    effective_date DATE NOT NULL DEFAULT CURRENT_DATE,
    expiry_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(school_id, standard_id)
);

CREATE INDEX idx_school_curriculum_standards_school ON school_curriculum_standards(school_id);
CREATE INDEX idx_school_curriculum_standards_standard ON school_curriculum_standards(standard_id);
```

### 3.2 เพิ่ม Column ใน `teachers` table

```sql
ALTER TABLE teachers ADD COLUMN preferred_standards JSON DEFAULT '[]';
-- เช่น: ["OBEC", "MOE"]
```

### 3.3 เพิ่ม Column ใน `schools` table

```sql
ALTER TABLE schools ADD COLUMN default_standards JSON DEFAULT '["OBEC", "MOE"]';
```

---

## 4. Import Pipeline Design

### 4.1 ไฟล์ใหม่: `backend/plugins/kru/curriculum_importer.py`

```python
"""
Curriculum Standards Import Pipeline
รองรับ: OBEC (CSV/JSON), MOE (JSON), Common Core (CSV/JSON)
"""

from typing import List, Dict, Optional
from datetime import datetime
import csv
import json
from pathlib import Path

class CurriculumImporter:
    def __init__(self, db_session):
        self.db = db_session
    
    def parse_obec_csv(self, file_path: str) -> List[Dict]:
        """Parse OBEC CSV format"""
        standards = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                standards.append({
                    'standard_code': row['code'],
                    'standard_name': row['name'],
                    'standard_body': 'OBEC',
                    'subject_area': self._map_subject(row['subject']),
                    'grade_level': int(row['grade']),
                    'strand': row.get('strand'),
                    'substrand': row.get('substrand'),
                    'description': row.get('description'),
                    'learning_expectations': json.loads(row.get('expectations', '[]')),
                    'performance_indicators': json.loads(row.get('indicators', '[]')),
                })
        return standards
    
    def parse_moe_json(self, file_path: str) -> List[Dict]:
        """Parse MOE JSON format"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return [
            {
                'standard_code': item['code'],
                'standard_name': item['name'],
                'standard_body': 'MOE',
                'subject_area': self._map_subject(item['subject']),
                'grade_level': int(item['grade']),
                'strand': item.get('strand'),
                'description': item.get('description'),
                'learning_expectations': item.get('expectations', []),
                'performance_indicators': item.get('indicators', []),
            }
            for item in data
        ]
    
    def sync_obec_api(self) -> List[Dict]:
        """Sync from OBEC API (placeholder)"""
        # TODO: Implement when OBEC API is available
        return []
    
    def validate_duplicate(self, standards: List[Dict]) -> List[Dict]:
        """Remove duplicates based on standard_code + standard_body"""
        seen = set()
        unique = []
        for s in standards:
            key = (s['standard_code'], s['standard_body'])
            if key not in seen:
                seen.add(key)
                unique.append(s)
        return unique
    
    def bulk_insert_to_db(self, standards: List[Dict]) -> int:
        """Bulk insert to curriculum_standards table"""
        inserted = 0
        for s in standards:
            existing = self.db.query(CurriculumStandard).filter_by(
                standard_code=s['standard_code'],
                standard_body=s['standard_body']
            ).first()
            
            if not existing:
                standard = CurriculumStandard(**s)
                self.db.add(standard)
                inserted += 1
            else:
                # Update if exists
                for k, v in s.items():
                    setattr(existing, k, v)
        
        self.db.commit()
        return inserted
    
    def _map_subject(self, subject: str) -> str:
        """Map Thai subject to Enum"""
        mapping = {
            'คณิตศาสตร์': 'mathematics',
            'วิทยาศาสตร์': 'science',
            'ภาษาไทย': 'language_arts',
            'สังคมศึกษา': 'social_studies',
            'พลศึกษา': 'physical_education',
            'ศิลปะ': 'arts',
            'ดนตรี': 'music',
            'เทคโนโลยี': 'technology',
            'ภาษาต่างประเทศ': 'foreign_language',
        }
        return mapping.get(subject, 'other')
```

### 4.2 API Endpoints: `backend/app/api/v1/curriculum/`

```python
# backend/app/api/v1/curriculum/__init__.py
from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session
from backend.plugins.kru.curriculum_importer import CurriculumImporter

router = APIRouter(prefix="/curriculum", tags=["curriculum"])

@router.post("/import/obec")
async def import_obec(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Import OBEC standards from CSV/JSON"""
    importer = CurriculumImporter(db)
    
    # Save uploaded file
    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())
    
    # Parse
    if file.filename.endswith('.csv'):
        standards = importer.parse_obec_csv(file_path)
    else:
        standards = importer.parse_obec_json(file_path)
    
    # Validate and insert
    standards = importer.validate_duplicate(standards)
    inserted = importer.bulk_insert_to_db(standards)
    
    return {"status": "success", "inserted": inserted}

@router.post("/import/moe")
async def import_moe(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Import MOE standards from JSON"""
    # Similar to OBEC
    pass

@router.get("/status")
async def get_import_status(db: Session = Depends(get_db)):
    """Get import status by standard_body"""
    obec_count = db.query(CurriculumStandard).filter_by(standard_body='OBEC').count()
    moe_count = db.query(CurriculumStandard).filter_by(standard_body='MOE').count()
    cc_count = db.query(CurriculumStandard).filter_by(standard_body='Common Core').count()
    
    return {
        "OBEC": {"count": obec_count, "last_sync": None},
        "MOE": {"count": moe_count, "last_sync": None},
        "Common Core": {"count": cc_count, "last_sync": None},
    }
```

---

## 5. Admin UI Design

### 5.1 ไฟล์ใหม่: `frontend/app/admin/curriculum-import.tsx`

```tsx
// โครงสร้าง UI
export default function CurriculumImportPage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">📥 Import Curriculum Standards</h1>
      
      {/* Import Cards */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <ImportCard 
          title="OBEC" 
          status="success" 
          count={1250} 
          lastSync="2 วันที่แล้ว"
        />
        <ImportCard 
          title="MOE" 
          status="pending" 
          count={890} 
          lastSync="7 วันที่แล้ว"
        />
        <ImportCard 
          title="Common Core" 
          status="none" 
          count={0} 
          lastSync="ยังไม่ import"
        />
      </div>
      
      {/* Upload Form */}
      <div className="bg-white rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">อัปโหลดไฟล์มาตรฐาน</h2>
        <select className="border rounded-lg px-4 py-2 mb-4">
          <option>OBEC (CSV)</option>
          <option>OBEC (JSON)</option>
          <option>MOE (JSON)</option>
          <option>Common Core (CSV)</option>
        </select>
        <input type="file" className="border rounded-lg px-4 py-2 mb-4" />
        <button className="bg-indigo-600 text-white px-6 py-2 rounded-lg">
          Import
        </button>
      </div>
      
      {/* School Preferences */}
      <div className="bg-white rounded-xl p-6 shadow-sm mt-6">
        <h2 className="text-lg font-semibold mb-4">🏫 ตั้งค่ามาตรฐานต่อโรงเรียน</h2>
        <SchoolPreferenceSelector />
      </div>
    </div>
  );
}
```

---

## 6. Cron Job สำหรับ Sync อัตโนมัติ

### 6.1 ไฟล์ใหม่: `backend/scripts/sync_curriculum_standards.py`

```python
"""
Cron job สำหรับ sync มาตรฐานจาก API หน่วยงาน
รันทุกวันอาทิตย์ เวลา 02:00
"""

from backend.plugins.kru.curriculum_importer import CurriculumImporter
from backend.database import get_db

def main():
    db = next(get_db())
    importer = CurriculumImporter(db)
    
    # Sync OBEC
    print("Syncing OBEC...")
    obec_standards = importer.sync_obec_api()
    if obec_standards:
        obec_standards = importer.validate_duplicate(obec_standards)
        inserted = importer.bulk_insert_to_db(obec_standards)
        print(f"OBEC: Inserted {inserted} standards")
    
    # Sync MOE (เมื่อมี API)
    # print("Syncing MOE...")
    
    db.close()

if __name__ == "__main__":
    main()
```

### 6.2 Cron Configuration

```bash
# /etc/cron.d/sro_curriculum_sync
0 2 * * 0 root /usr/bin/python3 /app/backend/scripts/sync_curriculum_standards.py
```

---

## 7. ขั้นตอนการ Implement

### Phase 1: Database Schema (1-2 วัน)
- [ ] เพิ่ม `school_curriculum_standards` table
- [ ] เพิ่ม `preferred_standards` column ใน `teachers`
- [ ] เพิ่ม `default_standards` column ใน `schools`
- [ ] สร้าง Alembic migration
- [ ] Run migration

### Phase 2: Import Pipeline (3-4 วัน)
- [ ] สร้าง `curriculum_importer.py`
- [ ] Implement `parse_obec_csv()`
- [ ] Implement `parse_moe_json()`
- [ ] Implement `validate_duplicate()`
- [ ] Implement `bulk_insert_to_db()`
- [ ] เขียน unit tests

### Phase 3: API Endpoints (2-3 วัน)
- [ ] สร้าง `/api/v1/curriculum/import/obec`
- [ ] สร้าง `/api/v1/curriculum/import/moe`
- [ ] สร้าง `/api/v1/curriculum/status`
- [ ] เพิ่ม authentication/authorization (admin only)
- [ ] เขียน integration tests

### Phase 4: Admin UI (3-4 วัน)
- [ ] สร้าง `curriculum-import.tsx`
- [ ] Implement `ImportCard` component
- [ ] Implement upload form
- [ ] Implement `SchoolPreferenceSelector`
- [ ] เชื่อมกับ API endpoints
- [ ] เพิ่ม error handling

### Phase 5: Cron Job (1 วัน)
- [ ] สร้าง `sync_curriculum_standards.py`
- [ ] ตั้งค่า cron
- [ ] Test sync

### Phase 6: Integration (2-3 วัน)
- [ ] เชื่อมกับ KRU extraction pipeline
- [ ] Test curriculum alignment check
- [ ] Test dashboard display
- [ ] Documentation

---

## 8. ไฟล์ที่ต้องสร้าง/แก้ไข

| ไฟล์ | สถานะ | หมายเหตุ |
|---|---|---|
| `backend/alembic/versions/xxx_add_curriculum_standards.py` | ใหม่ | Migration |
| `backend/plugins/kru/curriculum_importer.py` | ใหม่ | Import pipeline |
| `backend/app/api/v1/curriculum/__init__.py` | ใหม่ | API endpoints |
| `backend/scripts/sync_curriculum_standards.py` | ใหม่ | Cron job |
| `frontend/app/admin/curriculum-import.tsx` | ใหม่ | Admin UI |
| `backend/plugins/kru/models.py` | แก้ | เพิ่ม SchoolCurriculumStandard model |
| `backend/plugins/kru/schemas.py` | แก้ | เพิ่ม schemas ใหม่ |

---

## 9. Dependencies ที่ต้องเพิ่ม

```txt
# requirements.txt
pandas>=2.0.0  # สำหรับ parse CSV/JSON ขั้นสูง
openpyxl>=3.0.0  # ถ้าต้องรองรับ Excel
requests>=2.28.0  # สำหรับ sync API
```

---

## 10. Risk Assessment

| Risk | ความเสี่ยง | วิธีลดความเสี่ยง |
|---|---|---|
| ไม่มี API จาก OBEC/MOE | สูง | ใช้ CSV/JSON upload แทน |
| รูปแบบไฟล์เปลี่ยน | กลาง | เขียน parser ที่ flexible |
| Duplicate data | กลาง | Validate ก่อน insert |
| Performance (bulk insert) | ต่ำ | ใช้ bulk insert + batch |

---

## 11. Success Criteria

- [ ] Admin สามารถ import มาตรฐานจาก CSV/JSON ได้
- [ ] ระบบ validate duplicate และ update ข้อมูลเดิมได้
- [ ] โรงเรียนสามารถเลือกมาตรฐานที่ใช้ได้
- [ ] KRU extraction เทียบกับมาตรฐานที่ import มาได้
- [ ] Dashboard แสดง curriculum alignment ได้ถูกต้อง
- [ ] Cron job sync อัตโนมัติได้ (ถ้ามี API)

---

## 12. Next Steps

1. **เริ่มจาก Phase 1:** สร้าง migration เพิ่ม table/ columns
2. **Phase 2:** Implement import pipeline พื้นฐาน
3. **Phase 3:** เชื่อม API endpoints
4. **Phase 4:** สร้าง Admin UI
5. **Phase 5:** ตั้งค่า cron job
6. **Phase 6:** Integration test กับ KRU + Dashboard
