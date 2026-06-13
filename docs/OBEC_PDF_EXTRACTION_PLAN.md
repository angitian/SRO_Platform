# แผนการสกัดข้อมูลจาก PDF OBEC (OBEC PDF Extraction Plan)

## สรุปภาพรวม (Overview)

เอกสารนี้อธิบายแผนการสกัดข้อมูลจาก PDF มาตรฐาน OBEC 10 ไฟล์ เพื่อนำเข้าข้อมูลตัวชี้วัดและมาตรฐานการเรียนรู้เข้าสู่ฐานข้อมูลระบบ SRO

---

## 1. ไฟล์ PDF ที่มีอยู่ (Existing PDF Files)

| ไฟล์ | ขนาด | ประเภท | หัวข้อที่ต้องสกัด |
|------|-------|--------|-------------------|
| หลักสูตรแกนกลางการศึกษาขั้นพื้นฐาน 2551 | 5.9 MB | หลักสูตรหลัก | 1, 2, 3, 5 |
| ตัวชี้วัด กลุ่มสาระคณิตศาสตร์ (2560) | 605 KB | ตัวชี้วัดวิชา | 4 |
| ตัวชี้วัด กลุ่มสาระวิทยาศาสตร์ (2560) | 3.1 MB | ตัวชี้วัดวิชา | 4 |
| ตัวชี้วัด สาระภูมิศาสตร์ (2560) | 8.7 MB | ตัวชี้วัดวิชา | 4 |
| สาระแกนกลาง ภาษาต่างประเทศ | 801 KB | สาระแกนกลาง | 2 |
| สาระแกนกลาง กลุ่มการงานอาชีพและเทคโนโลยี | 638 KB | สาระแกนกลาง | 2 |
| สาระแกนกลาง ภาษาไทย | 790 KB | สาระแกนกลาง | 2 |
| สาระแกนกลาง ศิลปะ | 614 KB | สาระแกนกลาง | 2 |
| สาระแกนกลาง สังคมศึกษา ศาสนาและวัฒนธรรม | 1.6 MB | สาระแกนกลาง | 2 |
| สาระแกนกลาง สุขศึกษาพลศึกษา | 706 KB | สาระแกนกลาง | 2 |

---

## 2. 5 หัวข้อหลักที่ต้องสกัด (5 Main Extraction Sections)

### 2.1 ส่วนนำ (วิสัยทัศน์ & สมรรถนะ)

**ตำแหน่งใน PDF:** ช่วงหน้าแรก ๆ ถัดจากคำนำ

**รูปแบบข้อความ:** ความเรียง (Paragraph) ยาว ๆ

**ข้อมูลที่ต้องสกัด:**
- นิยามความสำคัญของวิชา
- สมรรถนะสำคัญ 5 ประการของผู้เรียน (การสื่อสาร, การคิด, การแก้ปัญหา, ฯลฯ)
- วิสัยทัศน์และเป้าหมายหลักสูตร

**ตารางปลายทาง:** `moe_guidelines`

**การใช้งาน:** Context ตั้งต้นให้ AI ทราบปรัชญาและเป้าหมายสูงสุดของวิชา เพื่อคุมโทนการเจนคำแนะนำในรายงานผู้เรียน

---

### 2.2 สาระและมาตรฐานการเรียนรู้

**ตำแหน่งใน PDF:** บทแรกสุดของกลุ่มสาระวิชา

**รูปแบบข้อความ:** ตารางสรุปภาพรวมสาระ (ไม่มีตัวชี้วัด)

**ข้อมูลที่ต้องสกัด:**
- รายชื่อสาระทั้งหมด (สาระที่ 1, สาระที่ 2, ฯลฯ)
- รหัสมาตรฐาน (เช่น ค 1.1, วท 2.3)
- คำอธิบายฉบับเต็ม 100% ไม่ตัดทอน

**ตารางปลายทาง:** `obec_indicators` (แถวประธาน - parent rows)

**core_area:** `knowledge`

**การใช้งาน:** Foreign Key ระดับบนสุดสำหรับจัดกลุ่มวิชาในระบบ

---

### 2.3 คุณภาพผู้เรียน (ป.3, ป.6, ม.3, ม.6)

**ตำแหน่งใน PDF:** ท้ายบทของสรุปภาพรวมสาระ

**รูปแบบข้อความ:** รายการบรรยายสรุปองค์รวม (Bullet Points)

**ข้อมูลที่ต้องสกัด:**
- บล็อกข้อความที่บอกว่า "เมื่อเด็กจบชั้น ป.3 ต้องทำอะไรได้บ้าง"
- AI สับแยก Bullet Point ออกมาเป็นข้อ ๆ

**ตารางปลายทาง:** `obec_indicators` (สับข้อละเอียด - child rows)

**core_area:** `process` (ทักษะกระบวนการ)

**การใช้งาน:** คลังข้อมูลหลักฝั่ง process เมื่อครูส่งผลการเรียน ระบบจะ Query ชุดข้อความนี้เพื่อให้ AI เปรียบเทียบคะแนนและปั้นสรุปทักษะการคิดวิเคราะห์

---

### 2.4 ตารางตัวชี้วัดและสาระแกนกลาง

**ตำแหน่งใน PDF:** ตัวเล่มหลัก (เนื้อหาเยอะที่สุดในเล่ม)

**รูปแบบข้อความ:** ตาราง 3 คอลัมน์ (ชั้น / ตัวชี้วัด / สาระย่อย)

**ข้อมูลที่ต้องสกัด:**
- ดาต้าที่ละเอียดที่สุด
- แยกส่วนรายวิชา
- รันลอจิก "แตกแถวยาว (Exploded Rows)"
- จับคู่รหัสตัวชี้วัด (เช่น ค 1.1 ป.1/1) ประกบเข้ากับสาระเรียนรู้แกนกลางย่อยเดี่ยว ๆ บรรทัดต่อบรรทัด

**ตารางปลายทาง:** `obec_indicators` (สับละเอียดตารางยาว - child rows)

**core_area:** `knowledge` (ด้านเนื้อหาความรู้)

**การใช้งาน:** ฐานอ้างอิงหลักฝั่ง knowledge สำหรับตรวจเช็กความครอบคลุม (Coverage) ของแผนการสอนและตัวข้อสอบ

---

### 2.5 คุณลักษณะอันพึงประสงค์

**ตำแหน่งใน PDF:** บทท้ายเล่ม หรือเอกสารแนบแยกเล่ม

**รูปแบบข้อความ:** รายการคุณธรรม/ค่านิยม 8 ประการ + ตัวบ่งชี้

**ข้อมูลที่ต้องสกัด:**
- ตัวชี้วัดและพฤติกรรมบ่งชี้รายข้อ
- คุณลักษณะ 8 ประการ (รักชาติ ศักดิ์กษัตริย์, ซื่อสัตย์สุจริต, มีวินัย, ใฝ่เรียนรู้, ฯลฯ)

**ตารางปลายทาง:** `obec_indicators` (สับข้อละเอียด - child rows)

**core_area:** `character` (ด้านเจตคติ/นิสัย)

**การใช้งาน:** คลังข้อมูลฝั่ง character สำหรับแมปปิ้งกับเกณฑ์การตัดเกรดพฤติกรรมและบันทึกความดีของนักเรียนใน `student_obec_progress`

---

## 3. สถาปัตยกรรม Pipeline (Pipeline Architecture)

### 3.1 โครงสร้างโดยรวม

```
┌─────────────────────────────────────────────────────────────┐
│                    1. PDF Input Stage                         │
│              (เลือกไฟล์ PDF ที่ต้องการสกัด)              │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              2. PDF Text Extraction (Python)                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • ใช้ PyPDF2 / pdfplumber แปลง PDF → Text          │  │
│  │ • แยกหน้าตาม section markers                      │  │
│  │ • เก็บ metadata (page numbers, sections)            │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              3. Section Classification (Rule-based)           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • ตรวจจับ keywords เพื่อจัดหมวดหมู่ section          │  │
│  │ • ส่วนนำ: "วิสัยทัศน์", "สมรรถนะ", "เป้าหมาย"         │  │
│  │ • สาระ: "สาระที่", "มาตรฐานการเรียนรู้"            │  │
│  │ • คุณภาพผู้เรียน: "คุณภาพผู้เรียน", "ป.3", "ป.6"      │  │
│  │ • ตารางตัวชี้วัด: "ตัวชี้วัด", "ชั้น", "สาระ"       │  │
│  │ • คุณลักษณะ: "คุณลักษณะอันพึงประสงค์", "คุณธรรม"   │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              4. AI Structured Extraction (LLM)               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • ส่ง text แต่ละ section เข้า AI ด้วย prompt เฉพาะ   │  │
│  │ • แยก prompt ตามประเภท section                     │  │
│  │ • รับ JSON output ที่ structured                    │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              5. Data Validation & Cleaning                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • Validate JSON schema                               │  │
│  │ • ตรวจสอบความสมบูรณ์ของข้อมูล                      │  │
│  │ • แก้ไขข้อผิดพลาดที่พบ                             │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              6. Database Insertion (Async)                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • Insert ลง `moe_guidelines`                          │  │
│  │ • Insert ลง `obec_indicators` (parent + child)        │  │
│  │ • สร้าง relationships ระหว่าง parent-child           │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              7. Verification & Reporting                    │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • สร้างรายงานสรุปการสกัด                           │  │
│  │ • แสดงจำนวนรายการที่สกัดได้                      │  │
│  │ • แสดงรายการที่มีปัญหา                            │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 การจัดการแต่ละเล่ม (Per-Book Processing)

**กลยุทธ์:** แยก Python script และ AI prompt ตามประเภทของเล่ม

**เหตุผล:**
- โครงสร้างแต่ละเล่มไม่เหมือนกัน
- หลักสูตรแกนกลาง (1 เล่ม) มีโครงสร้างพิเศษ
- ตัวชี้วัดวิชา (3 เล่ม) มีตารางหลักเดียวกัน
- สาระแกนกลาง (6 เล่ม) มีโครงสร้างคล้ายกัน

---

## 4. การออกแบบ Python Script (Python Script Design)

### 4.1 โครงสร้างโฟลเดอร์

```
backend/
├── scripts/
│   └── obec_extraction/
│       ├── __init__.py
│       ├── base_extractor.py          # Base class สำหรับทุก extractor
│       ├── core_curriculum_extractor.py   # สำหรับหลักสูตรแกนกลาง
│       ├── indicator_extractor.py     # สำหรับตัวชี้วัดวิชา
│       ├── strand_extractor.py       # สำหรับสาระแกนกลาง
│       ├── prompts/
│       │   ├── __init__.py
│       │   ├── core_curriculum_prompts.py
│       │   ├── indicator_prompts.py
│       │   └── strand_prompts.py
│       ├── validators.py
│       └── main.py                    # Entry point
```

### 4.2 Base Extractor Class (พร้อม Context Injection)

```python
# scripts/obec_extraction/base_extractor.py
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Any, Optional
import pdfplumber
from openai import AsyncOpenAI

class BaseOBECExtractor(ABC):
    """Base class for OBEC PDF extractors with Context Injection"""
    
    def __init__(self, pdf_path: Path, openai_client: AsyncOpenAI):
        self.pdf_path = pdf_path
        self.client = openai_client
        self.sections = {}
        self.metadata = {}
        self.current_standard_code: Optional[str] = None  # Context Injection
    
    @abstractmethod
    def extract_text(self) -> Dict[str, str]:
        """Extract text from PDF and classify into sections"""
        pass
    
    @abstractmethod
    def classify_sections(self, text: str) -> Dict[str, str]:
        """Classify text into 5 main sections"""
        pass
    
    @abstractmethod
    async def extract_with_ai(self, section: str, text: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Use AI to extract structured data from section with context injection"""
        pass
    
    @abstractmethod
    def validate_output(self, data: Dict[str, Any]) -> bool:
        """Validate extracted data"""
        pass
    
    def detect_standard_code(self, text: str) -> Optional[str]:
        """Detect standard code from text (Context Injection)"""
        # ตรวจหารูปแบบรหัสมาตรฐาน เช่น "ค 1.1", "วท 2.3", "ส 3.1"
        import re
        pattern = r'[ก-ฮ]\s*\d+\.\d+'
        matches = re.findall(pattern, text)
        if matches:
            return matches[0].replace(' ', '')  # เอา space ออก
        return None
    
    async def process(self) -> Dict[str, Any]:
        """Main processing pipeline with Context Injection"""
        # 1. Extract text
        full_text = self.extract_text()
        
        # 2. Classify sections
        self.sections = self.classify_sections(full_text)
        
        # 3. AI extraction per section with Context Injection
        results = {}
        for section_name, section_text in self.sections.items():
            # Context Injection: ตรวจหา standard_code จาก text
            self.current_standard_code = self.detect_standard_code(section_text)
            
            context = {
                "standard_code": self.current_standard_code or "",
                "section_name": section_name
            }
            
            results[section_name] = await self.extract_with_ai(section_name, section_text, context)
        
        # 4. Validate
        for section_name, data in results.items():
            if not self.validate_output(data):
                raise ValueError(f"Validation failed for section: {section_name}")
        
        return results
```

### 4.3 Core Curriculum Extractor (สำหรับหลักสูตรแกนกลาง)

```python
# scripts/obec_extraction/core_curriculum_extractor.py
from typing import Dict, Any
from .base_extractor import BaseOBECExtractor
from .prompts.core_curriculum_prompts import INTRODUCTION_PROMPT, STRANDS_PROMPT, LEARNER_QUALITY_PROMPT, CHARACTER_PROMPT

class CoreCurriculumExtractor(BaseOBECExtractor):
    """Extractor for Core Curriculum PDF (หลักสูตรแกนกลาง 2551)"""
    
    def extract_text(self) -> Dict[str, str]:
        """Extract text from PDF"""
        # ใช้ pdfplumber แปลง PDF → text
        # แยกหน้าตาม section markers
        pass
    
    def classify_sections(self, text: str) -> Dict[str, str]:
        """Classify into 4 sections (หลักสูตรแกนกลางไม่มีตารางตัวชี้วัด)"""
        sections = {
            "introduction": "",  # ส่วนนำ
            "strands": "",       # สาระและมาตรฐาน
            "learner_quality": "",  # คุณภาพผู้เรียน
            "character": ""     # คุณลักษณะอันพึงประสงค์
        }
        
        # Rule-based classification
        # ตรวจหา keywords และแบ่ง section
        return sections
    
    async def extract_with_ai(self, section: str, text: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Use AI to extract structured data with Context Injection"""
        prompts = {
            "introduction": INTRODUCTION_PROMPT,
            "strands": STRANDS_PROMPT,
            "learner_quality": LEARNER_QUALITY_PROMPT,
            "character": CHARACTER_PROMPT
        }
        
        prompt = prompts.get(section)
        if not prompt:
            raise ValueError(f"No prompt for section: {section}")
        
        # Context Injection: ฝัง standard_code เข้าไปใน prompt
        if context and context.get("standard_code"):
            prompt = prompt.replace("{standard_code}", context["standard_code"])
        else:
            prompt = prompt.replace("{standard_code}", "")
        
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text}
            ],
            response_format={"type": "json_object"}
        )
        
        import json
        return json.loads(response.choices[0].message.content)
    
    def validate_output(self, data: Dict[str, Any]) -> bool:
        """Validate extracted data"""
        # Validate JSON schema
        pass
```

### 4.4 Indicator Extractor (สำหรับตัวชี้วัดวิชา)

```python
# scripts/obec_extraction/indicator_extractor.py
from typing import Dict, Any
from .base_extractor import BaseOBECExtractor
from .prompts.indicator_prompts import INDICATOR_TABLE_PROMPT

class IndicatorExtractor(BaseOBECExtractor):
    """Extractor for Subject Indicator PDFs (คณิตศาสตร์, วิทยาศาสตร์, ภูมิศาสตร์)"""
    
    def extract_text(self) -> Dict[str, str]:
        """Extract text from PDF"""
        # เน้นการสกัดตารางตัวชี้วัด
        pass
    
    def classify_sections(self, text: str) -> Dict[str, str]:
        """Classify into 1 main section (ตารางตัวชี้วัด)"""
        return {
            "indicator_table": text  # ตารางตัวชี้วัดเป็นหัวข้อหลัก
        }
    
    async def extract_with_ai(self, section: str, text: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Use AI to extract indicator table data with Context Injection"""
        # Context Injection: ฝัง standard_code เข้าไปใน prompt
        prompt = INDICATOR_TABLE_PROMPT
        if context and context.get("standard_code"):
            prompt = prompt.replace("{standard_code}", context["standard_code"])
        else:
            prompt = prompt.replace("{standard_code}", "")
        
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text}
            ],
            response_format={"type": "json_object"}
        )
        
        import json
        return json.loads(response.choices[0].message.content)
    
    def validate_output(self, data: Dict[str, Any]) -> bool:
        """Validate indicator data"""
        # ตรวจสอบว่ามี indicator_code, grade_level, substrand
        pass
```

### 4.5 Strand Extractor (สำหรับสาระแกนกลาง)

```python
# scripts/obec_extraction/strand_extractor.py
from typing import Dict, Any
from .base_extractor import BaseOBECExtractor
from .prompts.strand_prompts import STRAND_SUMMARY_PROMPT

class StrandExtractor(BaseOBECExtractor):
    """Extractor for Strand Core Curriculum PDFs (6 เล่ม)"""
    
    def extract_text(self) -> Dict[str, str]:
        """Extract text from PDF"""
        # เน้นการสกัดสาระและมาตรฐาน
        pass
    
    def classify_sections(self, text: str) -> Dict[str, str]:
        """Classify into 1 main section (สาระและมาตรฐาน)"""
        return {
            "strands": text
        }
    
    async def extract_with_ai(self, section: str, text: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Use AI to extract strand data with Context Injection"""
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": STRAND_SUMMARY_PROMPT},
                {"role": "user", "content": text}
            ],
            response_format={"type": "json_object"}
        )
        
        import json
        return json.loads(response.choices[0].message.content)
    
    def validate_output(self, data: Dict[str, Any]) -> bool:
        """Validate strand data"""
        # ตรวจสอบว่ามี strand_code, strand_name, standards
        pass
```

---

## 5. AI Prompts สำหรับแต่ละ Section (AI Prompts)

### 5.1 Prompt สำหรับส่วนนำ (Introduction)

```python
# scripts/obec_extraction/prompts/core_curriculum_prompts.py

INTRODUCTION_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์เอกสารหลักสูตร

จากข้อความต่อไปนี้ ให้สกัดข้อมูลเกี่ยวกับวิสัยทัศน์และสมรรถนะของหลักสูตร:

{text}

สกัดข้อมูลดังนี้:
1. vision: วิสัยทัศน์ของหลักสูตร (ข้อความยาว ๆ)
2. subject_importance: นิยามความสำคัญของวิชา/กลุ่มสาระ
3. key_competencies: สมรรถนะสำคัญของผู้เรียน (array ของ object แต่ละ competency)
   - name: ชื่อสมรรถนะ (เช่น "การสื่อสาร", "การคิด")
   - description: คำอธิบาย
4. curriculum_goals: เป้าหมายหลักของหลักสูตร (array)

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "vision": "...",
  "subject_importance": "...",
  "key_competencies": [
    {"name": "...", "description": "..."}
  ],
  "curriculum_goals": ["..."]
}
"""
```

### 5.2 Prompt สำหรับสาระและมาตรฐาน (Strands & Standards)

```python
STRANDS_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์เอกสารหลักสูตร

จากข้อความต่อไปนี้ ให้สกัดข้อมูลเกี่ยวกับสาระและมาตรฐานการเรียนรู้:

{text}

สกัดข้อมูลดังนี้:
1. strands: array ของสาระแต่ละอัน
   - strand_code: รหัสสาระ (เช่น "สาระที่ 1", "สาระที่ 2")
   - strand_name: ชื่อสาระ
   - standards: array ของมาตรฐานในสาระนั้น
     - standard_code: รหัสมาตรฐาน (เช่น "ค 1.1", "วท 2.3")
     - standard_name: ชื่อมาตรฐาน
     - description: คำอธิบายฉบับเต็ม 100% ไม่ตัดทอน

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "strands": [
    {
      "strand_code": "...",
      "strand_name": "...",
      "standards": [
        {
          "standard_code": "...",
          "standard_name": "...",
          "description": "..."
        }
      ]
    }
  ]
}
"""
```

### 5.3 Prompt สำหรับคุณภาพผู้เรียน (Learner Quality)

```python
LEARNER_QUALITY_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์เอกสารหลักสูตร

จากข้อความต่อไปนี้ ให้สกัดข้อมูลเกี่ยวกับคุณภาพผู้เรียนตามระดับชั้น:

{text}

สกัดข้อมูลดังนี้:
1. learner_qualities: array ของคุณภาพผู้เรียนตามระดับชั้น
   - grade_level: ระดับชั้น (เช่น "ป.3", "ป.6", "ม.3", "ม.6")
   - description: คำอธิบายโดยรวม
   - indicators: array ของตัวบ่งชี้รายข้อ (bullet points ที่สับแยกออกมา)
     - indicator: ตัวบ่งชี้แต่ละข้อ

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "learner_qualities": [
    {
      "grade_level": "...",
      "description": "...",
      "indicators": [
        {"indicator": "..."}
      ]
    }
  ]
}
"""
```

### 5.4 Prompt สำหรับตารางตัวชี้วัด (Indicator Table)

```python
# scripts/obec_extraction/prompts/indicator_prompts.py

INDICATOR_TABLE_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์ตารางตัวชี้วัด

จากข้อความต่อไปนี้ (ซึ่งเป็นตารางตัวชี้วัด 3 คอลัมน์: ชั้น / ตัวชี้วัด / สาระย่อย):

{text}

**Context:** ตัวชี้วัดในส่วนนี้อยู่ภายใต้มาตรฐาน: {standard_code}

สกัดข้อมูลดังนี้:
1. indicators: array ของตัวชี้วัด (ใช้ลอจิก "แตกแถวยาว")
   - indicator_code: รหัสตัวชี้วัด (เช่น "ค 1.1 ป.1/1")
   - grade_level_specific: ระดับชั้นตามต้นฉบับ (เช่น "ป.1", "ม.4-6") - เก็บข้อความดั้งเดิม
   - grade_level_min: ระดับชั้นต่ำสุดเป็นตัวเลข (ป.1=1, ป.6=6, ม.1=7, ม.6=12)
   - grade_level_max: ระดับชั้นสูงสุดเป็นตัวเลข
   - indicator_name: ชื่อตัวชี้วัด
   - core_content_sub_item: สาระแกนกลางย่อย 1 ข้อต่อ 1 แถว (บรรทัดต่อบรรทัด)
   - description: คำอธิบายตัวชี้วัด

**กฎการแปลงระดับชั้น:**
- ถ้าเจอ "ป.1" ถึง "ป.6" ➡️ grade_level_min = 1-6, grade_level_max = 1-6
- ถ้าเจอ "ม.1" ถึง "ม.6" ➡️ grade_level_min = 7-12, grade_level_max = 7-12
- ถ้าเจอ "ม.4-6" หรือ "ม.4-6/1" ➡️ grade_level_min = 10, grade_level_max = 12
- ถ้าเจอช่วงชั้นอื่น ๆ ให้คำนวณตามลำดับเดียวกัน

**สำคัญ:** ใช้ลอจิก "แตกแถวยาว" คือถ้าตัวชี้วัดเดียวเชื่อมโยงกับหลายสาระย่อย ให้สร้าง row แยกกันทุกสาระย่อย

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "indicators": [
    {
      "indicator_code": "...",
      "grade_level_specific": "...",
      "grade_level_min": 1,
      "grade_level_max": 1,
      "indicator_name": "...",
      "core_content_sub_item": "...",
      "description": "..."
    }
  ]
}
"""
```

### 5.5 Prompt สำหรับคุณลักษณะอันพึงประสงค์ (Character Traits)

```python
CHARACTER_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์คุณลักษณะอันพึงประสงค์

จากข้อความต่อไปนี้:

{text}

สกัดข้อมูลดังนี้:
1. character_traits: array ของคุณลักษณะอันพึงประสงค์
   - trait_name: ชื่อคุณลักษณะ (เช่น "รักชาติ ศักดิ์กษัตริย์", "ซื่อสัตย์สุจริต")
   - description: คำอธิบาย
   - indicators: array ของตัวบ่งชี้รายข้อ
     - indicator: ตัวบ่งชี้แต่ละข้อ

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "character_traits": [
    {
      "trait_name": "...",
      "description": "...",
      "indicators": [
        {"indicator": "..."}
      ]
    }
  ]
}
"""
```

### 5.6 Prompt สำหรับสาระแกนกลาง (Strand Core)

```python
# scripts/obec_extraction/prompts/strand_prompts.py

STRAND_SUMMARY_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์สาระการเรียนรู้แกนกลาง

จากข้อความต่อไปนี้ (ซึ่งเป็นสาระการเรียนรู้แกนกลางของกลุ่มสาระวิชา):

{text}

สกัดข้อมูลดังนี้:
1. strands: array ของสาระแกนกลาง
   - strand_code: รหัสสาระ (เช่น "สาระที่ 1")
   - strand_name: ชื่อสาระ
   - description: คำอธิบายฉบับเต็ม
   - learning_standards: array ของมาตรฐานการเรียนรู้
     - standard_code: รหัสมาตรฐาน
     - standard_name: ชื่อมาตรฐาน
     - description: คำอธิบายฉบับเต็ม 100%

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "strands": [
    {
      "strand_code": "...",
      "strand_name": "...",
      "description": "...",
      "learning_standards": [
        {
          "standard_code": "...",
          "standard_name": "...",
          "description": "..."
        }
      ]
    }
  ]
}
"""
```

### 5.7 Prompt สำหรับอภิธานศัพท์ (Glossary Extraction)

```python
# scripts/obec_extraction/prompts/glossary_prompts.py

GLOSSARY_PROMPT = """
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาไทยและการวิเคราะห์อภิธานศัพท์เฉพาะวิชา

จากข้อความต่อไปนี้ (ซึ่งเป็นภาคผนวกอภิธานศัพท์):

{text}

สกัดข้อมูลดังนี้:
1. glossary_terms: array ของคำศัพท์เฉพาะวิชา
   - term: คำศัพท์ (เช่น "แบบรูป", "แถวลำดับ", "พื้นที่ผิว")
   - definition: นิยามความหมาย
   - category: หมวดหมู่ (ถ้ามี)
   - example: ตัวอย่างการใช้ (ถ้ามี)

ตอบเป็น JSON เท่านั้น ตามรูปแบบ:
{
  "glossary_terms": [
    {
      "term": "...",
      "definition": "...",
      "category": "...",
      "example": "..."
    }
  ]
}
"""
```

---

## 6. การออกแบบฐานข้อมูล (Database Schema Design)

### 6.1 ตารางใหม่ที่ต้องเพิ่ม

#### ตาราง `moe_guidelines` (สำหรับส่วนนำ)

```python
class MOEGuideline(Base):
    __tablename__ = "moe_guidelines"
    
    id = Column(UUID, primary_key=True)
    document_name = Column(String(500))  # ชื่อเอกสาร (เช่น "หลักสูตรแกนกลาง 2551")
    
    # วิสัยทัศน์และเป้าหมาย
    vision = Column(Text)
    subject_importance = Column(Text)
    curriculum_goals = Column(JSON)
    
    # สมรรถนะสำคัญ
    key_competencies = Column(JSON)  # array of {name, description}
    
    # อภิธานศัพท์เฉพาะวิชา (Glossary)
    glossary = Column(JSON)  # array of {term, definition, category, example}
    
    # Metadata
    created_at = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True))
```

#### ตาราง `obec_indicators` (อัปเดตจากเอกสารก่อนหน้า)

```python
from sqlalchemy import Column, String, Text, Integer, DateTime, Boolean, ForeignKey, JSON, Index, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid

class ObecIndicator(Base):
    __tablename__ = "obec_indicators"
    __table_args__ = (
        # 🎯 Composite Index เพื่อให้ AI ค้นหารหัสคู่ขนานกับระดับชั้นได้เร็วที่สุด
        Index("idx_obec_lookup", "indicator_code", "grade_level_min", "core_area"),
    )
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    indicator_code = Column(String(50), nullable=False)  # เอา unique=True ออก เพราะกรณีแตกแถวยาว รหัสจะซ้ำกันได้
    indicator_name = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    
    # แกนพฤติกรรมสากล: "knowledge", "process", "character"
    core_area = Column(String(50), nullable=False)  
    subject_area = Column(String(100), nullable=False)  # เช่น "คณิตศาสตร์"
    
    # ระดับชั้นคำนวณเป็นตัวเลขเพื่อความเร็วในคิวรี (ป.1=1, ม.1=7, ม.6=12)
    grade_level_min = Column(Integer, nullable=False)
    grade_level_max = Column(Integer, nullable=False)
    grade_level_specific = Column(String(20))  # "ป.1", "ม.4-6"
    
    strand = Column(String(100))  # สาระที่ 1
    substrand = Column(String(100))  # จำนวนและพีชคณิต
    standard_code = Column(String(50), nullable=False)  # ค 1.1
    
    # 💥 ฟิลด์ไม้ตายประจำท่อ V2.8: เก็บสาระแกนกลางซับย่อย 1 ข้อต่อ 1 แถวเด็ดขาด
    core_content_sub_item = Column(Text, nullable=False)
    
    # การเชื่อมโยงระดับชั้น (Parent-Child)
    # หากแถวนี้เป็น "คุณภาพผู้เรียน" หรือ "ตัวชี้วัดย่อย" ให้ชี้ FK กลับไปที่ ID มาตรฐานแม่
    parent_indicator_id = Column(UUID(as_uuid=True), ForeignKey("obec_indicators.id"), nullable=True)
    
    source_document = Column(String(500))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    parent_indicator = relationship("ObecIndicator", remote_side=[id])
    child_indicators = relationship("ObecIndicator", back_populates="parent_indicator")
```

### 6.2 การจัดเก็บข้อมูลตาม core_area

| core_area | ตำแหน่งใน PDF | ตาราง | ประเภทข้อมูล |
|-----------|----------------|--------|--------------|
| `knowledge` (parent) | สาระและมาตรฐาน | `obec_indicators` | แถวประธาน (parent rows) |
| `knowledge` (child) | ตารางตัวชี้วัด | `obec_indicators` | แถวลูก (child rows) - exploded |
| `process` | คุณภาพผู้เรียน | `obec_indicators` | แถวลูก (child rows) |
| `character` | คุณลักษณะอันพึงประสงค์ | `obec_indicators` | แถวลูก (child rows) |

---

## 7. ขั้นตอนการนำไปใช้ (Implementation Steps)

### Phase 1: Setup (สัปดาห์ 1)
- [ ] สร้างโฟลเดอร์ `scripts/obec_extraction/`
- [ ] ติดตั้ง dependencies: `pdfplumber`, `openai`
- [ ] สร้าง base extractor class
- [ ] สร้างตารางฐานข้อมูลใหม่ (`moe_guidelines`, อัปเดต `obec_indicators`)

### Phase 2: Extractor Development (สัปดาห์ 2-3)
- [ ] พัฒนา `CoreCurriculumExtractor` (สำหรับหลักสูตรแกนกลาง)
- [ ] พัฒนา `IndicatorExtractor` (สำหรับตัวชี้วัดวิชา)
- [ ] พัฒนา `StrandExtractor` (สำหรับสาระแกนกลาง)
- [ ] เขียน AI prompts ทั้งหมด
- [ ] เขียน validators

### Phase 3: Testing (สัปดาห์ 3-4)
- [ ] ทดสอบกับ PDF 1 เล่ม (หลักสูตรแกนกลาง)
- [ ] ทดสอบกับ PDF ตัวชี้วัด 1 เล่ม (คณิตศาสตร์)
- [ ] ทดสอบกับ PDF สาระแกนกลาง 1 เล่ม (ภาษาไทย)
- [ ] ปรับปรุง prompts ตามผลการทดสอบ
- [ ] ตรวจสอบความถูกต้องของข้อมูลที่สกัด

### Phase 4: Batch Processing (สัปดาห์ 4-5)
- [ ] สกัดข้อมูลจาก PDF ทั้ง 10 เล่ม
- [ ] Insert ข้อมูลเข้าฐานข้อมูล
- [ ] สร้างรายงานสรุปการสกัด
- [ ] ตรวจสอบข้อมูลที่ insert

### Phase 5: Integration (สัปดาห์ 5-6)
- [ ] เชื่อมต่อกับระบบ KRU หลัก
- [ ] สร้าง API endpoints สำหรับดึงข้อมูล OBEC
- [ ] ทดสอบการใช้งานร่วมกับ AI analysis
- [ ] ทดสอบการใช้งานร่วมกับรายงานผู้เรียน

---

## 8. ตัวอย่างการใช้งาน (Usage Example)

```python
# scripts/obec_extraction/main.py
import asyncio
from pathlib import Path
from openai import AsyncOpenAI
from scripts.obec_extraction.core_curriculum_extractor import CoreCurriculumExtractor
from scripts.obec_extraction.indicator_extractor import IndicatorExtractor
from scripts.obec_extraction.strand_extractor import StrandExtractor

async def main():
    # Setup OpenAI client
    client = AsyncOpenAI(api_key="your-api-key")
    
    # 1. สกัดหลักสูตรแกนกลาง
    core_pdf = Path("obec/หลักสูตรแกนกลางการศึกษาขั้นพื้นฐาน พุทธศักราช 2551_TH Version (Edited 2566).pdf")
    core_extractor = CoreCurriculumExtractor(core_pdf, client)
    core_data = await core_extractor.process()
    
    # 2. สกัดตัวชี้วัดคณิตศาสตร์
    math_pdf = Path("obec/ตัวชี้วัด กลุ่มสาระการเรียนรู้คณิตศาสตร์ (ฉบับปรับปรุง พ.ศ. 2560).pdf")
    math_extractor = IndicatorExtractor(math_pdf, client)
    math_data = await math_extractor.process()
    
    # 3. สกัดสาระแกนกลางภาษาไทย
    thai_pdf = Path("obec/สาระการเรียนรู้แกนกลาง กลุ่มสาระการเรียนภาษาไทย (ฉบับสมบูรณ์).pdf")
    thai_extractor = StrandExtractor(thai_pdf, client)
    thai_data = await thai_extractor.process()
    
    # 4. Insert ลงฐานข้อมูล
    # ... (database insertion logic)
    
    print("Extraction completed!")

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 9. สรุป (Summary)

### 9.1 กลยุทธ์หลัก
- **แยก Python script ตามประเภท PDF** - เพราะโครงสร้างแต่ละเล่มไม่เหมือนกัน
- **แยก AI prompt ตาม section** - แต่ละหัวข้อมีลักษณะข้อมูลต่างกัน
- **ใช้ลอจิก "แตกแถวยาว"** สำหรับตารางตัวชี้วัด
- **เก็บข้อมูลลง DB ตาม core_area** - knowledge, process, character

### 9.2 ไฟล์ที่ต้องสร้าง
1. `scripts/obec_extraction/base_extractor.py`
2. `scripts/obec_extraction/core_curriculum_extractor.py`
3. `scripts/obec_extraction/indicator_extractor.py`
4. `scripts/obec_extraction/strand_extractor.py`
5. `scripts/obec_extraction/prompts/core_curriculum_prompts.py`
6. `scripts/obec_extraction/prompts/indicator_prompts.py`
7. `scripts/obec_extraction/prompts/strand_prompts.py`
8. `scripts/obec_extraction/validators.py`
9. `scripts/obec_extraction/main.py`

### 9.3 ระยะเวลาโดยประมาณ
- 6 สัปดาห์ สำหรับการพัฒนาและทดสอบเต็มรูปแบบ
- แบ่งเป็น 5 phases: Setup → Development → Testing → Batch Processing → Integration

---

**เอกสารนี้สร้างเมื่อ:** 3 มิถุนายน 2026  
**เวอร์ชัน:** 1.0  
**ผู้เขียน:** Cascade AI Assistant
