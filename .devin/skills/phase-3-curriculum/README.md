---
name: phase-3-curriculum
description: Phase 3: Curriculum Standards Import - สร้างท่อเชื่อม import มาตรฐานหลักสูตรจากหน่วยงานภายนอก
---

# Phase 3: Curriculum Standards Import Implementation

## Overview
สร้างท่อเชื่อม import มาตรฐานหลักสูตรจากหน่วยงานภายนอก (OBEC/MOE/Common Core) พร้อม sync อัตโนมัติ

## Prerequisites
- Phase 1 (RBAC) เสร็จสมบูรณ์
- Database migration สำเร็จ
- Admin access available

---

## Step 1: Database Schema (Day 25-26)

### 1.1 สร้าง Alembic Migration

> **⚠️ Migration Order Critical:** `school_curriculum_standards` มี FK ไปยัง `curriculum_standards.id`  
> ต้องสร้าง `curriculum_standards` table **ก่อน** สร้าง junction table  
> สร้าง 2 migration แยก: `add_curriculum_standards_table` → `add_school_curriculum_junction`

```bash
cd backend
# Migration 1: ตาราง curriculum_standards (parent)
alembic revision -m "add_curriculum_standards_table"
# Migration 2: junction table + columns ที่มี FK ไปยัง curriculum_standards
alembic revision -m "add_curriculum_standards_schema"
```

**Migration 1** — สร้าง `curriculum_standards` table (`xxx_add_curriculum_standards_table.py`):

```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    op.create_table(
        'curriculum_standards',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('standard_code', sa.String(50), nullable=False),
        sa.Column('standard_name', sa.String(500), nullable=False),
        sa.Column('standard_body', sa.String(50), nullable=False),
        sa.Column('subject_area', sa.String(100)),
        sa.Column('grade_level', sa.Integer()),
        sa.Column('strand', sa.String(200)),
        sa.Column('substrand', sa.String(200)),
        sa.Column('description', sa.Text()),
        sa.Column('learning_expectations', postgresql.JSON(), server_default='[]'),
        sa.Column('performance_indicators', postgresql.JSON(), server_default='[]'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.UniqueConstraint('standard_code', 'standard_body', name='uq_curriculum_standard')
    )
    op.create_index('idx_curriculum_standards_body', 'curriculum_standards', ['standard_body'])
    op.create_index('idx_curriculum_standards_subject', 'curriculum_standards', ['subject_area', 'grade_level'])

def downgrade():
    op.drop_index('idx_curriculum_standards_subject', 'curriculum_standards')
    op.drop_index('idx_curriculum_standards_body', 'curriculum_standards')
    op.drop_table('curriculum_standards')
```

**Migration 2** — Junction table และ columns (`xxx_add_curriculum_standards_schema.py`):

```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # สร้าง school_curriculum_standards junction table
    op.create_table(
        'school_curriculum_standards',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('standard_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('effective_date', sa.Date(), nullable=False, server_default=sa.text('CURRENT_DATE')),
        sa.Column('expiry_date', sa.Date()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['standard_id'], ['curriculum_standards.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('school_id', 'standard_id')
    )
    
    op.create_index('idx_school_curriculum_standards_school', 'school_curriculum_standards', ['school_id'])
    op.create_index('idx_school_curriculum_standards_standard', 'school_curriculum_standards', ['standard_id'])
    
    # เพิ่ม preferred_standards column ใน teachers
    op.add_column('teachers', sa.Column('preferred_standards', postgresql.JSON(), nullable=False, server_default='[]'))
    
    # เพิ่ม default_standards column ใน schools
    op.add_column('schools', sa.Column('default_standards', postgresql.JSON(), nullable=False, server_default='["OBEC", "MOE"]'))

def downgrade():
    op.drop_column('schools', 'default_standards')
    op.drop_column('teachers', 'preferred_standards')
    
    op.drop_index('idx_school_curriculum_standards_standard', 'school_curriculum_standards')
    op.drop_index('idx_school_curriculum_standards_school', 'school_curriculum_standards')
    op.drop_table('school_curriculum_standards')
```

### 1.2 Update Models
แก้ไข `backend/plugins/kru/models.py`:

เพิ่ม `CurriculumStandard` model (**ต้องเพิ่มก่อน** `SchoolCurriculumStandard`):
```python
class CurriculumStandard(Base):
    __tablename__ = "curriculum_standards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    standard_code = Column(String(50), nullable=False)
    standard_name = Column(String(500), nullable=False)
    standard_body = Column(String(50), nullable=False)  # 'OBEC', 'MOE', 'Common Core'
    subject_area = Column(String(100))
    grade_level = Column(Integer)
    strand = Column(String(200))
    substrand = Column(String(200))
    description = Column(Text)
    learning_expectations = Column(JSON, default=list)
    performance_indicators = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    schools = relationship("SchoolCurriculumStandard", back_populates="standard",
                           cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint('standard_code', 'standard_body', name='uq_curriculum_standard'),
    )
```

เพิ่ม `SchoolCurriculumStandard` model:
```python
class SchoolCurriculumStandard(Base):
    __tablename__ = "school_curriculum_standards"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    standard_id = Column(UUID(as_uuid=True), ForeignKey("curriculum_standards.id", ondelete="CASCADE"), nullable=False)
    is_active = Column(Boolean, default=True)
    effective_date = Column(Date, default=func.current_date())
    expiry_date = Column(Date)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    school = relationship("School", back_populates="curriculum_standards")
    standard = relationship("CurriculumStandard", back_populates="schools")
    
    __table_args__ = (UniqueConstraint('school_id', 'standard_id'),)
```

เพิ่ม columns และ relationships ใน existing models (`backend/plugins/kru/models.py`):

```python
class School(Base):
    # ... existing fields (ยังมีอยู่ ไม่ต้องลบ) ...
    # เพิ่มบรรทัดนี้ (migration เพิ่มใน DB แล้ว ต้องตรงกับ model)
    default_standards = Column(JSON, default=lambda: ["OBEC", "MOE"])
    # เพิ่ม relationship
    curriculum_standards = relationship("SchoolCurriculumStandard", back_populates="school",
                                        cascade="all, delete-orphan")


class Teacher(Base):
    # ... existing fields (ยังมีอยู่ ไม่ต้องลบ) ...
    # เพิ่มบรรทัดนี้ (migration เพิ่มใน DB แล้ว ต้องตรงกับ model)
    preferred_standards = Column(JSON, default=list)


class CurriculumStandard(Base):
    # ... existing fields ...
    schools = relationship("SchoolCurriculumStandard", back_populates="standard",
                           cascade="all, delete-orphan")
```

> **⚠️ ตรวจสอบ:** ยืนยันแล้วว่า `School` model ใน `plugins/kru/models.py` ไม่มี `default_standards` และ `Teacher` ไม่มี `preferred_standards` — ต้องเพิ่มทั้งสองก่อนใช้ API endpoints

### 1.3 Update Schemas
แก้ไข `backend/plugins/kru/schemas.py`:

```python
class SchoolCurriculumStandardBase(BaseModel):
    school_id: UUID
    standard_id: UUID
    is_active: bool = True
    effective_date: date
    expiry_date: Optional[date] = None

class SchoolCurriculumStandardCreate(SchoolCurriculumStandardBase):
    pass

class SchoolCurriculumStandardResponse(SchoolCurriculumStandardBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}  # Pydantic v2


class CurriculumStandardResponse(BaseModel):
    id: UUID
    standard_code: str
    standard_name: str
    standard_body: str
    subject_area: Optional[str] = None
    grade_level: Optional[int] = None
    is_active: bool = True

    model_config = {"from_attributes": True}
```

### 1.4 Run Migrations
```bash
cd backend
# ต้อง run ทั้ง  2 migration ตามลำดับ (Alembic จะ run อัตโนมัติตาม depends_on)
alembic upgrade head
```

ตรวจสอบลำดับ:
```bash
alembic history --verbose
# ต้องเห็น add_curriculum_standards_table ก่อน add_curriculum_standards_schema
```

---

## Step 2: Import Pipeline (Day 27-28)

### 2.1 Install Dependencies
```bash
cd backend
pip install pandas openpyxl requests
```

### 2.2 สร้าง Curriculum Importer
สร้าง `backend/plugins/kru/curriculum_importer.py`:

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
from plugins.kru.models import CurriculumStandard
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class CurriculumImporter:
    def __init__(self, db_session: AsyncSession):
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
    
    def parse_obec_json(self, file_path: str) -> List[Dict]:
        """Parse OBEC JSON format"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return [
            {
                'standard_code': item['code'],
                'standard_name': item['name'],
                'standard_body': 'OBEC',
                'subject_area': self._map_subject(item['subject']),
                'grade_level': int(item['grade']),
                'strand': item.get('strand'),
                'substrand': item.get('substrand'),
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
    
    async def bulk_insert_to_db(self, standards: List[Dict]) -> int:
        """Bulk insert to curriculum_standards table (async)"""
        inserted = 0
        for s in standards:
            result = await self.db.execute(
                select(CurriculumStandard).where(
                    CurriculumStandard.standard_code == s['standard_code'],
                    CurriculumStandard.standard_body == s['standard_body']
                )
            )
            existing = result.scalar_one_or_none()

            if not existing:
                standard = CurriculumStandard(**s)
                self.db.add(standard)
                inserted += 1
            else:
                for k, v in s.items():
                    setattr(existing, k, v)

        await self.db.commit()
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

### 2.3 Write Unit Tests
สร้าง `backend/tests/test_curriculum_importer.py`:

```python
import pytest
from plugins.kru.curriculum_importer import CurriculumImporter

def test_parse_obec_csv():
    # Test CSV parsing
    pass

def test_parse_moe_json():
    # Test JSON parsing
    pass

def test_validate_duplicate():
    # Test duplicate removal
    pass

def test_map_subject():
    # Test subject mapping
    pass
```

### 2.4 Run Tests
```bash
cd backend
pytest tests/test_curriculum_importer.py -v
```

---

## Step 3: API Endpoints (Day 29-30)

### 3.1 สร้าง Curriculum API
สร้าง `backend/app/api/v1/curriculum/__init__.py`:

```python
from typing import List
import tempfile
import os
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.config.database import get_db
from app.api.dependencies.rbac import require_role
from app.models.user import User
from plugins.kru.models import CurriculumStandard, School
from plugins.kru.curriculum_importer import CurriculumImporter

router = APIRouter(tags=["curriculum"])


@router.post("/import/obec")
async def import_obec(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Import OBEC standards from CSV/JSON"""
    importer = CurriculumImporter(db)
    suffix = ".csv" if (file.filename or '').endswith('.csv') else ".json"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        if (file.filename or '').endswith('.csv'):
            standards = importer.parse_obec_csv(tmp_path)
        else:
            standards = importer.parse_obec_json(tmp_path)
        standards = importer.validate_duplicate(standards)
        inserted = await importer.bulk_insert_to_db(standards)
        return {"status": "success", "inserted": inserted}
    finally:
        os.unlink(tmp_path)


@router.post("/import/moe")
async def import_moe(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Import MOE standards from JSON"""
    importer = CurriculumImporter(db)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        standards = importer.parse_moe_json(tmp_path)
        standards = importer.validate_duplicate(standards)
        inserted = await importer.bulk_insert_to_db(standards)
        return {"status": "success", "inserted": inserted}
    finally:
        os.unlink(tmp_path)


@router.get("/status")
async def get_import_status(db: AsyncSession = Depends(get_db)):
    """Get import status by standard_body"""
    async def count_by_body(body: str) -> int:
        result = await db.execute(
            select(func.count()).where(CurriculumStandard.standard_body == body)
        )
        return result.scalar_one()

    return {
        "OBEC": {"count": await count_by_body('OBEC'), "last_sync": None},
        "MOE": {"count": await count_by_body('MOE'), "last_sync": None},
        "Common Core": {"count": await count_by_body('Common Core'), "last_sync": None},
    }


class SchoolPreferencesRequest(BaseModel):
    school_id: UUID
    standards: List[str]


@router.post("/school-preferences")
async def set_school_preferences(
    body: SchoolPreferencesRequest,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Set curriculum standards preferences for school"""
    result = await db.execute(select(School).where(School.id == body.school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")
    school.default_standards = body.standards
    await db.commit()
    return {"status": "success", "standards": body.standards}
```

### 3.2 Register Router
เพิ่มใน `backend/app/api/router.py` (ไม่ใช่ `main.py`):

```python
from app.api.v1.curriculum import router as curriculum_router
v1_router.include_router(curriculum_router, prefix="/curriculum", tags=["curriculum"])
```

### 3.3 Write Integration Tests
```bash
cd backend
pytest tests/test_curriculum_api.py -v
```

---

## Step 4: Admin UI - Curriculum Import (Day 31-32)

### 4.1 สร้าง Import Card Component
สร้าง `frontend/components/ImportCard.tsx`:

```tsx
"use client";

interface ImportCardProps {
  title: string;
  status: "success" | "pending" | "none";
  count: number;
  lastSync: string;
}

export function ImportCard({ title, status, count, lastSync }: ImportCardProps) {
  const statusColors = {
    success: "bg-green-100 text-green-800",
    pending: "bg-yellow-100 text-yellow-800",
    none: "bg-gray-100 text-gray-800"
  };

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">{title}</h3>
        <span className={`px-2 py-1 rounded-full text-xs ${statusColors[status]}`}>
          {status}
        </span>
      </div>
      <div className="space-y-2">
        <div className="flex justify-between text-sm">
          <span className="text-gray-600">Standards:</span>
          <span className="font-medium">{count}</span>
        </div>
        <div className="flex justify-between text-sm">
          <span className="text-gray-600">Last Sync:</span>
          <span className="font-medium">{lastSync}</span>
        </div>
      </div>
    </div>
  );
}
```

### 4.2 สร้าง School Preference Selector
สร้าง `frontend/components/SchoolPreferenceSelector.tsx`:

```tsx
"use client";

import { useState } from "react";

export function SchoolPreferenceSelector() {
  const [selectedStandards, setSelectedStandards] = useState<string[]>(["OBEC", "MOE"]);
  const [schoolId, setSchoolId] = useState("");

  const handleToggle = (standard: string) => {
    setSelectedStandards(prev =>
      prev.includes(standard)
        ? prev.filter(s => s !== standard)
        : [...prev, standard]
    );
  };

  const handleSave = async () => {
    await fetch("/api/v1/curriculum/school-preferences", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        school_id: schoolId,
        standards: selectedStandards
      })
    });
  };

  return (
    <div className="space-y-4">
      <input
        type="text"
        value={schoolId}
        onChange={(e) => setSchoolId(e.target.value)}
        placeholder="School ID"
        className="w-full border rounded-lg px-3 py-2"
      />
      <div className="space-y-2">
        {["OBEC", "MOE", "Common Core"].map(standard => (
          <label key={standard} className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={selectedStandards.includes(standard)}
              onChange={() => handleToggle(standard)}
              className="rounded"
            />
            <span>{standard}</span>
          </label>
        ))}
      </div>
      <button
        onClick={handleSave}
        className="bg-blue-600 text-white px-4 py-2 rounded-lg"
      >
        Save Preferences
      </button>
    </div>
  );
}
```

### 4.3 สร้าง Curriculum Import Page
> **หมายเหตุ Next.js App Router:** ต้องชื่อ `page.tsx` ภายใน directory

สร้าง `frontend/app/admin/curriculum-import/page.tsx`:

```tsx
"use client";

import { useState, useEffect } from "react";
import { ImportCard } from "@/components/ImportCard";
import { SchoolPreferenceSelector } from "@/components/SchoolPreferenceSelector";

export default function CurriculumImportPage() {
  const [status, setStatus] = useState<any>(null);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    fetch("/api/v1/curriculum/status")
      .then(res => res.json())
      .then(data => setStatus(data));
  }, []);

  const handleUpload = async (file: File, type: "obec" | "moe") => {
    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);
    
    try {
      await fetch(`/api/v1/curriculum/import/${type}`, {
        method: "POST",
        body: formData
      });
      // Refresh status
      const response = await fetch("/api/v1/curriculum/status");
      setStatus(await response.json());
    } catch (error) {
      console.error("Upload failed:", error);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">📥 Import Curriculum Standards</h1>
      
      {status && (
        <div className="grid grid-cols-3 gap-4 mb-8">
          <ImportCard
            title="OBEC"
            status={status.OBEC.count > 0 ? "success" : "none"}
            count={status.OBEC.count}
            lastSync={status.OBEC.last_sync || "Never"}
          />
          <ImportCard
            title="MOE"
            status={status.MOE.count > 0 ? "success" : "none"}
            count={status.MOE.count}
            lastSync={status.MOE.last_sync || "Never"}
          />
          <ImportCard
            title="Common Core"
            status={status["Common Core"].count > 0 ? "success" : "none"}
            count={status["Common Core"].count}
            lastSync={status["Common Core"].last_sync || "Never"}
          />
        </div>
      )}
      
      <div className="bg-white rounded-xl p-6 shadow-sm mb-6">
        <h2 className="text-lg font-semibold mb-4">อัปโหลดไฟล์มาตรฐาน</h2>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-2">Standard Body</label>
            <select className="border rounded-lg px-4 py-2 w-full">
              <option value="obec">OBEC (CSV)</option>
              <option value="obec-json">OBEC (JSON)</option>
              <option value="moe">MOE (JSON)</option>
              <option value="cc">Common Core (CSV)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-2">File</label>
            <input
              type="file"
              disabled={uploading}
              className="border rounded-lg px-4 py-2 w-full"
            />
          </div>
          <button
            disabled={uploading}
            className="bg-indigo-600 text-white px-6 py-2 rounded-lg disabled:opacity-50"
          >
            {uploading ? "Importing..." : "Import"}
          </button>
        </div>
      </div>
      
      <div className="bg-white rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">🏫 ตั้งค่ามาตรฐานต่อโรงเรียน</h2>
        <SchoolPreferenceSelector />
      </div>
    </div>
  );
}
```

---

## Step 5: Cron Job for Auto-Sync (Day 33)

### 5.1 สร้าง scripts Directory
> **ยืนยันแล้ว:** `backend/scripts/` **ไม่มี** ในโปรเจค — ต้องสร้างก่อน

```bash
mkdir backend\scripts
echo. > backend\scripts\__init__.py
```

### 5.2 สร้าง Sync Script
สร้าง `backend/scripts/sync_curriculum_standards.py`:

```python
"""
Cron job สำหรับ sync มาตรฐานจาก API หน่วยงาน
รันทุกวันอาทิตย์ เวลา 02:00
"""

import asyncio
import logging
from app.config.database import AsyncSessionLocal
from plugins.kru.curriculum_importer import CurriculumImporter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    async with AsyncSessionLocal() as db:
        importer = CurriculumImporter(db)

        logger.info("Syncing curriculum standards...")

        # Sync OBEC
        logger.info("Syncing OBEC...")
        obec_standards = importer.sync_obec_api()
        if obec_standards:
            obec_standards = importer.validate_duplicate(obec_standards)
            inserted = await importer.bulk_insert_to_db(obec_standards)
            logger.info(f"OBEC: Inserted {inserted} standards")
        else:
            logger.info("OBEC: No data or API not available")

        # Sync MOE (เมื่อมี API)
        # obec_standards = importer.sync_moe_api() ...

        logger.info("Sync complete")


if __name__ == "__main__":
    asyncio.run(main())
```

### 5.2 Test Sync Script
```bash
cd backend
python scripts/sync_curriculum_standards.py
```

### 5.3 เพิ่ม APScheduler ใน requirements.txt
```bash
cd backend
echo 'apscheduler>=3.10.0' >> requirements.txt
pip install apscheduler
```

### 5.4 Setup Cron Job
สร้าง cron configuration (สำหรับ Linux ถ้าต้องการ one-off run):

```bash
# /etc/cron.d/sro_curriculum_sync
0 2 * * 0 root /usr/bin/python3 /app/backend/scripts/sync_curriculum_standards.py >> /var/log/sro_curriculum_sync.log 2>&1
```

สำหรับ Docker, **อย่าใช้ `sleep` loop** — ใช้ APScheduler แทน:

```bash
cd backend
pip install apscheduler
```

สร้าง `backend/app/scheduler.py`:

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def run_curriculum_sync():
    from app.config.database import AsyncSessionLocal
    from plugins.kru.curriculum_importer import CurriculumImporter
    async with AsyncSessionLocal() as db:
        importer = CurriculumImporter(db)
        standards = importer.sync_obec_api()
        if standards:
            standards = importer.validate_duplicate(standards)
            inserted = await importer.bulk_insert_to_db(standards)
            logger.info(f"Curriculum sync: inserted {inserted} standards")


def start_scheduler():
    scheduler.add_job(
        run_curriculum_sync,
        CronTrigger(day_of_week='sun', hour=2, minute=0),
        id='curriculum_sync',
        replace_existing=True
    )
    scheduler.start()
    logger.info("Scheduler started")
```

เพิ่ม scheduler ใน `backend/app/main.py` lifespan:

```python
from app.scheduler import start_scheduler, scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    scheduler.shutdown()
```

สำหรับ Docker ไม่ต้องเพิ่ม service ใหม่ — scheduler รันใน backend process เดียวกัน

---

## Step 6: Integration with KRU (Day 34)

### 6.1 Update KRU Analysis
แก้ไข KRU extraction pipeline ให้เทียบกับมาตรฐานที่ import มา:

```python
# backend/plugins/kru/analysis.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from plugins.kru.models import School, CurriculumStandard, LessonPlan

async def check_curriculum_alignment(
    lesson_plan: LessonPlan, school_id: str, db: AsyncSession
) -> dict:
    """Check if lesson plan aligns with curriculum standards"""
    school_result = await db.execute(
        select(School).where(School.id == school_id)
    )
    school = school_result.scalar_one_or_none()
    preferred_bodies = school.default_standards if school else ["OBEC", "MOE"]

    std_result = await db.execute(
        select(CurriculumStandard).where(
            CurriculumStandard.standard_body.in_(preferred_bodies),
            CurriculumStandard.subject_area == lesson_plan.academic_context.subject_area,
            CurriculumStandard.grade_level == lesson_plan.academic_context.grade_level
        )
    )
    standards = std_result.scalars().all()

    alignment_score = calculate_alignment(lesson_plan.learning_objectives, standards)

    return {
        "alignment_score": alignment_score,
        "aligned_standards": [s.standard_code for s in standards],
        "misaligned_objectives": []
    }
```

### 6.2 Update Analytics Dashboard
แก้ไข frontend analytics ให้แสดง curriculum alignment:

```tsx
// frontend/components/kru/analytics-dashboard.tsx
const CurriculumAlignmentSection = ({ courseId }: { courseId: string }) => {
  const [alignment, setAlignment] = useState<any>(null);

  useEffect(() => {
    fetch(`/api/v1/analytics/curriculum-alignment/${courseId}`)
      .then(res => res.json())
      .then(data => setAlignment(data));
  }, [courseId]);

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm">
      <h3 className="text-lg font-semibold mb-4">Curriculum Standards Alignment</h3>
      {alignment && (
        <div>
          <div className="text-3xl font-bold text-blue-600 mb-2">
            {alignment.alignment_score}%
          </div>
          <div className="text-sm text-gray-600 mb-4">
            Aligned with {alignment.aligned_standards.length} standards
          </div>
          <div className="space-y-2">
            {alignment.aligned_standards.map((code: string) => (
              <div key={code} className="flex items-center gap-2">
                <span className="text-green-600">✓</span>
                <span className="text-sm">{code}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
```

---

## Verification Checklist

- [ ] Migration สำเร็จ
- [ ] Curriculum importer ทำงานถูกต้อง
- [ ] CSV parsing ทำงานถูกต้อง
- [ ] JSON parsing ทำงานถูกต้อง
- [ ] Duplicate validation ทำงานถูกต้อง
- [ ] Bulk insert ทำงานถูกต้อง
- [ ] API endpoints สำหรับ import ทำงานถูกต้อง
- [ ] Admin UI สามารถ import ได้
- [ ] Admin UI สามารถตั้งค่า school preferences ได้
- [ ] Cron job ทำงานถูกต้อง
- [ ] KRU integration ทำงานถูกต้อง
- [ ] Analytics dashboard แสดง curriculum alignment ได้

---

## Next Steps

เมื่อ Phase 3 เสร็จสมบูรณ์ ให้ดำเนินการต่อไปยัง **Phase 4: KRU Frontend Mockup Adaptation**
