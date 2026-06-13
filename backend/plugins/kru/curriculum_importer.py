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
