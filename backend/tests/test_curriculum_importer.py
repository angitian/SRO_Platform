"""
Curriculum Importer Unit Tests
"""
import pytest
import csv
import json
import tempfile
import os
from unittest.mock import AsyncMock, MagicMock

from plugins.kru.curriculum_importer import CurriculumImporter


class TestParseObecCsv:
    def test_parses_valid_csv(self, tmp_path):
        csv_path = tmp_path / "obec.csv"
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "code", "name", "subject", "grade", "strand", "substrand",
                "description", "expectations", "indicators"
            ])
            writer.writeheader()
            writer.writerow({
                "code": "M1.1",
                "name": "จำนวนนับ",
                "subject": "คณิตศาสตร์",
                "grade": "1",
                "strand": "จำนวนและการดำเนินการ",
                "substrand": "จำนวนนับ",
                "description": "นับจำนวน 1-100",
                "expectations": '["นับจำนวนได้"]',  # JSON string for CSV
                "indicators": '["ตัวชี้วัด 1"]',
            })

        importer = CurriculumImporter(db_session=MagicMock())
        standards = importer.parse_obec_csv(str(csv_path))

        assert len(standards) == 1
        assert standards[0]["standard_code"] == "M1.1"
        assert standards[0]["standard_body"] == "OBEC"
        assert standards[0]["subject_area"] == "mathematics"
        assert standards[0]["grade_level"] == 1


class TestParseMoeJson:
    def test_parses_valid_json(self, tmp_path):
        json_path = tmp_path / "moe.json"
        data = [
            {
                "code": "S1.1",
                "name": "สสารและพลังงาน",
                "subject": "วิทยาศาสตร์",
                "grade": 1,
                "strand": "สสาร",
                "description": "รู้จักสถานะสสาร",
                "expectations": ["ระบุสถานะสสารได้"],
                "indicators": ["ตัวชี้วัด A"],
            }
        ]
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f)

        importer = CurriculumImporter(db_session=MagicMock())
        standards = importer.parse_moe_json(str(json_path))

        assert len(standards) == 1
        assert standards[0]["standard_code"] == "S1.1"
        assert standards[0]["standard_body"] == "MOE"
        assert standards[0]["subject_area"] == "science"


class TestValidateDuplicate:
    def test_removes_duplicates(self):
        importer = CurriculumImporter(db_session=MagicMock())
        standards = [
            {"standard_code": "M1.1", "standard_body": "OBEC", "standard_name": "A"},
            {"standard_code": "M1.1", "standard_body": "OBEC", "standard_name": "B"},
            {"standard_code": "M1.2", "standard_body": "OBEC", "standard_name": "C"},
        ]
        result = importer.validate_duplicate(standards)

        assert len(result) == 2
        assert result[0]["standard_name"] == "A"
        assert result[1]["standard_name"] == "C"

    def test_keeps_all_unique(self):
        importer = CurriculumImporter(db_session=MagicMock())
        standards = [
            {"standard_code": "M1.1", "standard_body": "OBEC"},
            {"standard_code": "S1.1", "standard_body": "MOE"},
        ]
        result = importer.validate_duplicate(standards)
        assert len(result) == 2


class TestMapSubject:
    def test_maps_thai_subjects(self):
        importer = CurriculumImporter(db_session=MagicMock())
        assert importer._map_subject("คณิตศาสตร์") == "mathematics"
        assert importer._map_subject("วิทยาศาสตร์") == "science"
        assert importer._map_subject("ภาษาไทย") == "language_arts"
        assert importer._map_subject("สังคมศึกษา") == "social_studies"

    def test_returns_other_for_unknown(self):
        importer = CurriculumImporter(db_session=MagicMock())
        assert importer._map_subject("วิชาอะไรสักอย่าง") == "other"
