"""
KRU Prompt Templates for SRO App V2
KRU-specific prompt templates for educational content processing and SRO extraction

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class PromptLanguage(Enum):
    """Supported languages for prompts"""
    THAI = "thai"
    ENGLISH = "english"
    BILINGUAL = "bilingual"


class PromptType(Enum):
    """Types of prompts for KRU processing"""
    LEARNING_OBJECTIVE_EXTRACTION = "learning_objective_extraction"
    ASSESSMENT_ANALYSIS = "assessment_analysis"
    EDUCATIONAL_RELATIONSHIP = "educational_relationship"
    CURRICULUM_ALIGNMENT = "curriculum_alignment"
    PERFORMANCE_ANALYSIS = "performance_analysis"
    CONTENT_VALIDATION = "content_validation"
    SRO_RELATIONSHIP_MAPPING = "sro_relationship_mapping"


@dataclass
class PromptTemplate:
    """Prompt template structure"""
    template_id: str
    prompt_type: PromptType
    language: PromptLanguage
    template: str
    variables: List[str]
    examples: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class KRUPromptTemplates:
    """KRU-specific prompt templates for educational processing"""
    
    def __init__(self):
        self.templates = self._initialize_templates()
        logger.info("KRUPromptTemplates initialized")
    
    def _initialize_templates(self) -> Dict[str, PromptTemplate]:
        """Initialize all prompt templates"""
        templates = {}
        
        # Learning Objective Extraction Prompts
        templates["learning_objective_extraction_thai"] = PromptTemplate(
            template_id="learning_objective_extraction_thai",
            prompt_type=PromptType.LEARNING_OBJECTIVE_EXTRACTION,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาหลักสูตรแกนกลาง สพฐ. กรุณาวิเคราะห์เนื้อหาเอกสารแผนการสอนที่อัปโหลดเข้ามา เพื่อทำการสแกนหาข้อมูลบริบท (Metadata) และวัตถุประสงค์การเรียนรู้

เนื้อหาเอกสาร:
{content}

บริบทแวดล้อม:
{academic_context}

คำสั่ง: จงอ่านเนื้อหาอย่างละเอียด โดยเฉพาะ 2 หน้าแรกเพื่อระบุข้อมูลบริบท และพ่นผลลัพธ์กลับมาในรูปแบบ **Strict JSON Object เท่านั้น** ห้ามมีข้อความเกริ่นนำหรือปิดท้ายเด็ดขาด

[โครงสร้าง JSON ที่บังคับส่งกลับ]:
{{
  "metadata": {{
    "subject_area": "กลุ่มสาระการเรียนรู้ (เช่น ภาษาต่างประเทศ, คณิตศาสตร์)",
    "grade_level": "ระดับชั้นเป็นตัวเลข Integer เท่านั้น เช่น ป.2 ให้ใส่ 2, ม.1 ให้ใส่ 7",
    "semester": "ภาคเรียน เช่น '1' หรือ '2'",
    "academic_year": "ปีการศึกษาเป็นตัวเลข 4 หลัก เช่น '2560'",
    "unit_title": "ชื่อหน่วยการเรียนรู้ใหญ่ (ถ้ามี)",
    "lesson_title": "ชื่อเรื่อง/หัวข้อแผนการจัดการเรียนรู้"
  }},
  "learning_objectives": [
    {{
      "objective_text": "ข้อความวัตถุประสงค์การเรียนรู้ที่ชัดเจนและวัดผลได้",
      "bloom_level": "ระดับความคิดตามบลูม (Remember, Understand, Apply, Analyze, Evaluate, Create)",
      "confidence_score": 0.95
    }}
  ]
}}
""",
            variables=["content", "academic_context"],
            examples=[
                '{"metadata": {"subject_area": "คณิตศาสตร์", "grade_level": 4, "semester": "1", "academic_year": "2569", "unit_title": "เศษส่วน", "lesson_title": "การบวกเศษส่วน"}, "learning_objectives": [{"objective_text": "นักเรียนสามารถบวกเศษส่วนได้", "bloom_level": "Apply", "confidence_score": 0.95}]}'
            ]
        )
        
        templates["learning_objective_extraction_english"] = PromptTemplate(
            template_id="learning_objective_extraction_english",
            prompt_type=PromptType.LEARNING_OBJECTIVE_EXTRACTION,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in Thai Core Curriculum (MOE) education. Please analyze the uploaded lesson plan document to scan for academic context (Metadata) and learning objectives.

Document Content:
{content}

Academic Context:
{academic_context}

Instruction: Read the content carefully, especially the first 2 pages, to identify context information. Output the result strictly as a **Strict JSON Object only**. No introductory or concluding text allowed.

[Required JSON Structure]:
{{
  "metadata": {{
    "subject_area": "Subject area / Learning strand (e.g. Foreign Languages, Mathematics)",
    "grade_level": "Grade level as Integer only. e.g. Prathom 2 = 2, Mathayom 1 = 7",
    "semester": "Semester, e.g. '1' or '2'",
    "academic_year": "Academic year as 4-digit number, e.g. '2023'",
    "unit_title": "Unit/Learning unit title (if available)",
    "lesson_title": "Lesson topic title"
  }},
  "learning_objectives": [
    {{
      "objective_text": "Clear and measurable learning objective statement",
      "bloom_level": "Bloom's taxonomy level (Remember, Understand, Apply, Analyze, Evaluate, Create)",
      "confidence_score": 0.95
    }}
  ]
}}
""",
            variables=["content", "academic_context"],
            examples=[
                '{"metadata": {"subject_area": "Mathematics", "grade_level": 4, "semester": "1", "academic_year": "2023", "unit_title": "Fractions", "lesson_title": "Adding Fractions"}, "learning_objectives": [{"objective_text": "Students can add fractions correctly", "bloom_level": "Apply", "confidence_score": 0.95}]}'
            ]
        )
        
        # Assessment Analysis Prompts
        templates["assessment_analysis_thai"] = PromptTemplate(
            template_id="assessment_analysis_thai",
            prompt_type=PromptType.ASSESSMENT_ANALYSIS,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้เชี่ยวชาญด้านการวัดและประเมินผลการเรียนรู้ กรุณาวิเคราะห์วิธีการประเมินในแผนการสอนต่อไปนี้

เนื้อหาการประเมิน:
{assessment_content}

วัตถุประสงค์การเรียนรู้ที่เกี่ยวข้อง:
{learning_objectives}

กรุณาวิเคราะห์:
1. ประเภทของการประเมิน (แบบทดสอบ การสังเกต โปรเจค การนำเสนอ)
2. ระดับความยาก (1-5)
3. ความสอดคล้องกับวัตถุประสงค์การเรียนรู้
4. คุณภาพของคำถาม/กิจกรรมการประเมิน
5. ข้อเสนอแนะในการปรับปรุง

ผลลัพธ์ที่ต้องการ:
- รายการรายการประเมินพร้อมประเภทและระดับความยาก
- คะแนนความสอดคล้องกับวัตถุประสงค์ (0-1)
- ข้อเสนอแนะการปรับปรุง
""",
            variables=["assessment_content", "learning_objectives"],
            examples=[
                "การประเมิน: แบบทดสอบคำนวณพื้นที่ (ประเภท: แบบทดสอบ, ระดับความยาก: 3, ความสอดคล้อง: 0.8)"
            ]
        )
        
        templates["assessment_analysis_english"] = PromptTemplate(
            template_id="assessment_analysis_english",
            prompt_type=PromptType.ASSESSMENT_ANALYSIS,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in educational measurement and assessment. Please analyze the assessment methods in the following lesson plan.

Assessment Content:
{assessment_content}

Related Learning Objectives:
{learning_objectives}

Please analyze:
1. Assessment types (quiz, observation, project, presentation)
2. Difficulty level (1-5)
3. Alignment with learning objectives
4. Quality of questions/assessment activities
5. Improvement suggestions

Required output:
- List of assessments with type and difficulty level
- Alignment score with objectives (0-1)
- Improvement suggestions
""",
            variables=["assessment_content", "learning_objectives"],
            examples=[
                "Assessment: Area calculation quiz (Type: Quiz, Difficulty: 3, Alignment: 0.8)"
            ]
        )
        
        # Educational Relationship Prompts
        templates["educational_relationship_thai"] = PromptTemplate(
            template_id="educational_relationship_thai",
            prompt_type=PromptType.EDUCATIONAL_RELATIONSHIP,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้เชี่ยวชาญด้านการวิเคราะห์ความสัมพันธ์ทางการศึกษา กรุณาวิเคราะห์ความสัมพันธ์ระหว่างองค์ประกอบต่างๆ ในแผนการสอน

เนื้อหาแผนการสอน:
{content}

องค์ประกอบที่ระบุ:
{identified_components}

กรุณาระบุความสัมพันธ์:
1. กิจกรรมการสอนสอนสิ่งที่นักเรียนต้องเรียนรู้ (teaches)
2. การประเมินวัดผลวัตถุประสงค์ (assesses)
3. ความรู้เบื้องต้นที่จำเป็น (requires)
4. กิจกรรมต่อเนื่องจากความรู้ก่อนหน้า (builds_on)
5. แหล่งเรียนรู้สนับสนุนการเรียนรู้ (supports)

ผลลัพธ์ที่ต้องการ:
- รายการความสัมพันธ์พร้อมประเภทและคะแนนความมั่นใจ (0-1)
- หลักฐานสนับสนุนความสัมพันธ์
""",
            variables=["content", "identified_components"],
            examples=[
                "ความสัมพันธ์: กิจกรรมคำนวณพื้นที่ teaches วัตถุประสงค์การคำนวณพื้นที่ (ความมั่นใจ: 0.9)"
            ]
        )
        
        templates["educational_relationship_english"] = PromptTemplate(
            template_id="educational_relationship_english",
            prompt_type=PromptType.EDUCATIONAL_RELATIONSHIP,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in analyzing educational relationships. Please analyze the relationships between components in the following lesson plan.

Lesson Plan Content:
{content}

Identified Components:
{identified_components}

Please identify relationships:
1. Teaching activities teach what students need to learn (teaches)
2. Assessments measure learning objectives (assesses)
3. Prerequisite knowledge needed (requires)
4. Activities build on prior knowledge (builds_on)
5. Learning resources support learning (supports)

Required output:
- List of relationships with type and confidence score (0-1)
- Supporting evidence for each relationship
""",
            variables=["content", "identified_components"],
            examples=[
                "Relationship: Area calculation activity teaches area calculation objective (confidence: 0.9)"
            ]
        )
        
        # Curriculum Alignment Prompts
        templates["curriculum_alignment_thai"] = PromptTemplate(
            template_id="curriculum_alignment_thai",
            prompt_type=PromptType.CURRICULUM_ALIGNMENT,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้เชี่ยวชาญด้านหลักสูตรการศึกษาไทย กรุณาวิเคราะห์ความสอดคล้องระหว่างแผนการสอนกับหลักสูตร

แผนการสอน:
{lesson_plan}

มาตรฐานหลักสูตร:
{curriculum_standards}

กรุณาวิเคราะห์:
1. ความสอดคล้องกับมาตรฐานหลักสูตรแกนกลาง (ความรู้พื้นฐาน ทักษะกระบวนการ ลักษณะนิสัย)
2. ความสอดคล้องกับมาตรฐานวิชาเฉพาะ
3. ระดับชั้นที่เหมาะสม
4. จำนวนชั่วโมงเรียนที่เหมาะสม
5. มาตรฐานที่ยังไม่ครอบคลุม

ผลลัพธ์ที่ต้องการ:
- คะแนนความสอดคล้องกับหลักสูตร (0-1)
- รายการมาตรฐานที่ครอบคลุม
- รายการมาตรฐานที่ยังไม่ครอบคลุม
- ข้อเสนอแนะการปรับปรุง
""",
            variables=["lesson_plan", "curriculum_standards"],
            examples=[
                "ความสอดคล้อง: ครอบคลุมมาตรฐานความรู้พื้นฐานด้านคณิตศาสตร์ (คะแนน: 0.8)"
            ]
        )
        
        templates["curriculum_alignment_english"] = PromptTemplate(
            template_id="curriculum_alignment_english",
            prompt_type=PromptType.CURRICULUM_ALIGNMENT,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in Thai curriculum standards. Please analyze the alignment between the lesson plan and curriculum standards.

Lesson Plan:
{lesson_plan}

Curriculum Standards:
{curriculum_standards}

Please analyze:
1. Alignment with core curriculum standards (Knowledge, Process, Character)
2. Alignment with subject-specific standards
3. Appropriate grade level
4. Appropriate learning hours
5. Standards not yet covered

Required output:
- Curriculum alignment score (0-1)
- List of covered standards
- List of uncovered standards
- Improvement suggestions
""",
            variables=["lesson_plan", "curriculum_standards"],
            examples=[
                "Alignment: Covers Mathematics knowledge standards (score: 0.8)"
            ]
        )
        
        # Performance Analysis Prompts
        templates["performance_analysis_thai"] = PromptTemplate(
            template_id="performance_analysis_thai",
            prompt_type=PromptType.PERFORMANCE_ANALYSIS,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้เชี่ยวชาญด้านวิเคราะห์ผลการเรียนรู้ กรุณาวิเคราะห์ข้อมูลผลการเรียนรู้ของนักเรียน

ข้อมูลผลการเรียนรู้:
{performance_data}

เกณฑ์การประเมิน:
{assessment_criteria}

กรุณาวิเคราะห์:
1. ระดับผลการเรียนรู้โดยรวม
2. จุดแข็งและจุดที่ต้องปรับปรุง
3. แนวโน้มการเรียนรู้
4. ความต้องการการสนับสนุนเพิ่มเติม
5. ข้อเสนอแนะการแทรกแทรงการสอน

ผลลัพธ์ที่ต้องการ:
- สรุปผลการเรียนรู้
- รายการจุดแข็งและจุดที่ต้องปรับปรุง
- ข้อเสนอแนะการแทรกแทรงการสอน
""",
            variables=["performance_data", "assessment_criteria"],
            examples=[
                "ผลการเรียนรู้: นักเรียนส่วนใหญ่บรรลุวัตถุประสงค์ในระดับดี (จุดแข็ง: การคำนวณ, จุดปรับปรุง: การประยุกต์ใช้)"
            ]
        )
        
        templates["performance_analysis_english"] = PromptTemplate(
            template_id="performance_analysis_english",
            prompt_type=PromptType.PERFORMANCE_ANALYSIS,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in learning performance analysis. Please analyze the student performance data.

Performance Data:
{performance_data}

Assessment Criteria:
{assessment_criteria}

Please analyze:
1. Overall performance level
2. Strengths and areas for improvement
3. Learning trends
4. Additional support needs
5. Differentiated instruction suggestions

Required output:
- Performance summary
- List of strengths and areas for improvement
- Differentiated instruction suggestions
""",
            variables=["performance_data", "assessment_criteria"],
            examples=[
                "Performance: Most students achieve good level (Strengths: calculation, Improvement: application)"
            ]
        )
        
        # Content Validation Prompts
        templates["content_validation_thai"] = PromptTemplate(
            template_id="content_validation_thai",
            prompt_type=PromptType.CONTENT_VALIDATION,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้ตรวจสอบคุณภาพเนื้อหาการสอน กรุณาตรวจสอบคุณภาพของแผนการสอนต่อไปนี้

เนื้อหาแผนการสอน:
{content}

เกณฑ์การตรวจสอบ:
{validation_criteria}

กรุณาตรวจสอบ:
1. ความสมบูรณ์ขององค์ประกอบแผนการสอน
2. ความชัดเจนของวัตถุประสงค์
3. ความเหมาะสมของกิจกรรมการเรียนรู้
4. ความเหมาะสมของการประเมิน
5. ความสอดคล้องกับเวลาที่กำหนด

ผลลัพธ์ที่ต้องการ:
- คะแนนคุณภาพเนื้อหา (0-1)
- รายการข้อผิดพลาดที่ต้องแก้ไข
- ข้อเสนอแนะการปรับปรุง
""",
            variables=["content", "validation_criteria"],
            examples=[
                "คุณภาพเนื้อหา: ดี (คะแนน: 0.8, ข้อผิดพลาด: กิจกรรับการสอนไม่เพียงพอ)"
            ]
        )
        
        templates["content_validation_english"] = PromptTemplate(
            template_id="content_validation_english",
            prompt_type=PromptType.CONTENT_VALIDATION,
            language=PromptLanguage.ENGLISH,
            template="""
You are a content quality validator for educational materials. Please validate the quality of the following lesson plan.

Lesson Plan Content:
{content}

Validation Criteria:
{validation_criteria}

Please validate:
1. Completeness of lesson plan components
2. Clarity of learning objectives
3. Appropriateness of learning activities
4. Appropriateness of assessments
5. Alignment with allocated time

Required output:
- Content quality score (0-1)
- List of errors to fix
- Improvement suggestions
""",
            variables=["content", "validation_criteria"],
            examples=[
                "Content Quality: Good (score: 0.8, errors: insufficient learning activities)"
            ]
        )
        
        # SRO Relationship Mapping Prompts
        templates["sro_relationship_mapping_thai"] = PromptTemplate(
            template_id="sro_relationship_mapping_thai",
            prompt_type=PromptType.SRO_RELATIONSHIP_MAPPING,
            language=PromptLanguage.THAI,
            template="""
คุณเป็นผู้เชี่ยวชาญด้านการจับคู่ความสัมพันธ์ SRO (Semantic Relationship Objects) ทางการศึกษา กรุณาจับคู่ความสัมพันธ์ระหว่าง SRO ต่อไปนี้

รายการ SRO:
{sro_list}

เนื้อหาต้นทาง:
{source_content}

กรุณาจับคู่ความสัมพันธ์:
1. วัตถุประสงค์การเรียนรู้ ↔ กิจกรรมการสอน
2. วัตถุประสงค์การเรียนรู้ ↔ การประเมิน
3. กิจกรรมการสอน ↔ แหล่งเรียนรู้
4. การประเมิน ↔ ผลการเรียนรู้
5. ความสัมพันธ์แบบต่อเนื่อง (prerequisite, builds_on)

ผลลัพธ์ที่ต้องการ:
- รายการความสัมพันธ์ SRO พร้อมประเภทและคะแนนความมั่นใจ (0-1)
- หลักฐานสนับสนุนความสัมพันธ์
- กราฟความสัมพันธ์ (ในรูปแบบข้อความ)
""",
            variables=["sro_list", "source_content"],
            examples=[
                "ความสัมพันธ์: วัตถุประสงค์การคำนวณพื้นที่ → กิจกรรับคำนวณพื้นที่ (teaches, ความมั่นใจ: 0.9)"
            ]
        )
        
        templates["sro_relationship_mapping_english"] = PromptTemplate(
            template_id="sro_relationship_mapping_english",
            prompt_type=PromptType.SRO_RELATIONSHIP_MAPPING,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in mapping educational Semantic Relationship Objects (SROs). Please map relationships between the following SROs.

SRO List:
{sro_list}

Source Content:
{source_content}

Please map relationships:
1. Learning objectives ↔ Teaching activities
2. Learning objectives ↔ Assessments
3. Teaching activities ↔ Learning resources
4. Assessments ↔ Student performance
5. Sequential relationships (prerequisite, builds_on)

Required output:
- List of SRO relationships with type and confidence score (0-1)
- Supporting evidence for relationships
- Relationship graph (in text format)
""",
            variables=["sro_list", "source_content"],
            examples=[
                "Relationship: Area calculation objective → Area calculation activity (teaches, confidence: 0.9)"
            ]
        )
        
        return templates
    
    def get_template(self, template_id: str) -> Optional[PromptTemplate]:
        """Get prompt template by ID"""
        return self.templates.get(template_id)
    
    def get_templates_by_type(self, prompt_type: PromptType) -> List[PromptTemplate]:
        """Get all templates of a specific type"""
        return [template for template in self.templates.values() if template.prompt_type == prompt_type]
    
    def get_templates_by_language(self, language: PromptLanguage) -> List[PromptTemplate]:
        """Get all templates in a specific language"""
        return [template for template in self.templates.values() if template.language == language]
    
    def format_prompt(self, template_id: str, variables: Dict[str, Any]) -> Optional[str]:
        """Format prompt template with variables"""
        template = self.get_template(template_id)
        if not template:
            return None
        
        try:
            formatted_prompt = template.template
            for var in template.variables:
                if var in variables:
                    formatted_prompt = formatted_prompt.replace(f"{{{var}}}", str(variables[var]))
                else:
                    formatted_prompt = formatted_prompt.replace(f"{{{var}}}", f"[MISSING: {var}]")
            
            return formatted_prompt
        except Exception as e:
            logger.error(f"Failed to format prompt template {template_id}: {e}")
            return None
    
    def get_thai_prompt(self, prompt_type: PromptType) -> Optional[PromptTemplate]:
        """Get Thai prompt for specific type"""
        thai_templates = self.get_templates_by_language(PromptLanguage.THAI)
        for template in thai_templates:
            if template.prompt_type == prompt_type:
                return template
        return None
    
    def get_english_prompt(self, prompt_type: PromptType) -> Optional[PromptTemplate]:
        """Get English prompt for specific type"""
        english_templates = self.get_templates_by_language(PromptLanguage.ENGLISH)
        for template in english_templates:
            if template.prompt_type == prompt_type:
                return template
        return None
    
    def list_all_templates(self) -> Dict[str, str]:
        """List all available templates"""
        return {
            template_id: f"{template.prompt_type.value} ({template.language.value})"
            for template_id, template in self.templates.items()
        }


# Utility functions for prompt generation
def generate_learning_objective_prompt(
    content: str,
    academic_context: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate learning objective extraction prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "learning_objective_extraction_thai"
    else:
        template_id = "learning_objective_extraction_english"
    
    return templates.format_prompt(template_id, {
        "content": content,
        "academic_context": academic_context
    })


def generate_assessment_analysis_prompt(
    assessment_content: str,
    learning_objectives: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate assessment analysis prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "assessment_analysis_thai"
    else:
        template_id = "assessment_analysis_english"
    
    return templates.format_prompt(template_id, {
        "assessment_content": assessment_content,
        "learning_objectives": learning_objectives
    })


def generate_curriculum_alignment_prompt(
    lesson_plan: str,
    curriculum_standards: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate curriculum alignment prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "curriculum_alignment_thai"
    else:
        template_id = "curriculum_alignment_english"
    
    return templates.format_prompt(template_id, {
        "lesson_plan": lesson_plan,
        "curriculum_standards": curriculum_standards
    })


def generate_educational_relationship_prompt(
    content: str,
    identified_components: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate educational relationship prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "educational_relationship_thai"
    else:
        template_id = "educational_relationship_english"
    
    return templates.format_prompt(template_id, {
        "content": content,
        "identified_components": identified_components
    })


def generate_performance_analysis_prompt(
    performance_data: str,
    assessment_criteria: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate performance analysis prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "performance_analysis_thai"
    else:
        template_id = "performance_analysis_english"
    
    return templates.format_prompt(template_id, {
        "performance_data": performance_data,
        "assessment_criteria": assessment_criteria
    })


def generate_sro_relationship_mapping_prompt(
    sro_list: str,
    source_content: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate SRO relationship mapping prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "sro_relationship_mapping_thai"
    else:
        template_id = "sro_relationship_mapping_english"
    
    return templates.format_prompt(template_id, {
        "sro_list": sro_list,
        "source_content": source_content
    })


def generate_content_validation_prompt(
    content: str,
    validation_criteria: str,
    language: PromptLanguage = PromptLanguage.THAI
) -> str:
    """Generate content validation prompt"""
    templates = KRUPromptTemplates()
    
    if language == PromptLanguage.THAI:
        template_id = "content_validation_thai"
    else:
        template_id = "content_validation_english"
    
    return templates.format_prompt(template_id, {
        "content": content,
        "validation_criteria": validation_criteria
    })


# ---------------------------------------------------------------------------
# Router extraction pipeline prompts (moved from app/api/v1/kru/router.py)
# ---------------------------------------------------------------------------

def build_objectives_prompt(academic_context: str, content: str) -> str:
    """Build the LLM prompt for extracting learning objectives."""
    return (
        "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON array ของวัตถุประสงค์การเรียนรู้\n\n"
        "คำสั่งที่สำคัญ:\n"
        "1. ค้นหาหัวข้อ 'จุดประสงค์การเรียนรู้', 'วัตถุประสงค์', 'เป้าหมายการเรียนรู้' ในเอกสารโดยตรง\n"
        "2. ถ้ามีหัวข้อนี้ ให้ควักทุกข้อความภายใต้หัวข้อมาทั้งหมด ห้ามข้าม\n"
        "3. ถ้าไม่พบหัวข้อชัดเจน ให้อนุมานวัตถุประสงค์จากเนื้อหาการสอน\n"
        "4. ห้ามส่งคืน array ว่าง ([]). ต้องมีอย่างน้อย 1 objective เสมอ\n\n"
        "แต่ละรายการประกอบด้วย:\n"
        "- title (str): ชื่อวัตถุประสงค์สั้นๆ\n"
        "- description (str): ข้อความวัตถุประสงค์เต็ม\n"
        "- bloom_level (remember|understand|apply|analyze|evaluate|create)\n"
        "- cognitive_domain (str): ด้านความรู้/ทักษะ/คุณลักษณะ\n"
        "- difficulty_level (1-5): ระดับความลึก\n"
        "- confidence (0-1): คะแนนความมั่นใจ\n\n"
        f"บริบท: {academic_context}\n\nเนื้อหา:\n{content[:8000]}\n\n"
        "ตอบเป็น JSON array เท่านั้น ไม่มีข้อความอื่น"
    )


def build_assessments_prompt(content: str) -> str:
    """Build the LLM prompt for extracting assessment items."""
    return (
        "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON array ของรายการประเมิน\n\n"
        "คำสั่งสำคัญ:\n"
        "1. สกัดเฉพาะ 'วิธีการประเมิน' หรือ 'กิจกรรมการประเมิน' ที่ระบุในแผนการสอน เช่น แบบทดสอบ, การสังเกต, โปรเจค, การนำเสนอ\n"
        "2. ห้ามสกัดรายการคำถามแต่ละข้อ (ข้อที่ 1, ข้อที่ 2, ...) จากชุดข้อสอบที่แนบมา\n"
        "3. ถ้าเอกสารมีรายการ 'ข้อที่ 1-20' หรือลิสต์คำถามยาวๆ ให้ถือว่าเป็น 'แบบทดสอบ' หรือ 'ชุดข้อสอบ' เพียง 1 รายการ\n"
        "4. สกัดเฉพาะรายการที่มีความหมายเป็นวิธีการประเมิน ไม่ใช่แต่ละข้อสอบ\n"
        "5. จำนวนรายการสูงสุดไม่เกิน 10 รายการ เลือกเฉพาะที่สำคัญที่สุด\n\n"
        "ตัวอย่างที่ควรสกัด:\n"
        "- 'แบบทดสอบ Multiple Choice 20 ข้อ' → 1 รายการ\n"
        "- 'การสังเกตพฤติกรรมนักเรียนขณะทำกิจกรรมกลุ่ม' → 1 รายการ\n"
        "- 'โปรเจคสร้างแผนที่' → 1 รายการ\n"
        "- 'การนำเสนอผลงาน' → 1 รายการ\n\n"
        "ตัวอย่างที่ห้ามสกัด:\n"
        "- 'ข้อที่ 1 Summative Multiple Choice 1 คะแนน' → ห้ามสกัด\n"
        "- 'ข้อที่ 2 Summative Multiple Choice 1 คะแนน' → ห้ามสกัด\n"
        "- รายการ 'ข้อที่ X' แต่ละข้อ → ห้ามสกัดแยก\n\n"
        "แต่ละรายการประกอบด้วย: title (str), question_text (str), "
        "assessment_type (formative|summative|diagnostic), "
        "question_type (observation_rubric|assignment|observation|performance|multiple_choice|short_answer|essay|portfolio|project), "
        "difficulty_level (1-5), max_points (float), confidence (0-1)\n"
        "หมายเหตุ: observation_rubric = แบบสังเกตทักษะ, assignment = ใบงาน/ชิ้นงาน, observation = สังเกตพฤติกรรม\n\n"
        f"เนื้อหา:\n{content[:8000]}\n\nตอบเป็น JSON array เท่านั้น"
    )


def build_lesson_details_prompt(content: str) -> str:
    """Build the LLM prompt for extracting teaching methods/materials/resources/homework."""
    return (
        "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON object เท่านั้น\n\n"
        "กฎ Deep Extraction:\n"
        "1. ห้ามสรุปย่อหรือตัดคำสั้น — ถ้าเอกสารมีชื่อเต็มภาษาไทยและอังกฤษ ให้พิมพ์คู่กันเสมอ (Bilingual)\n"
        "2. ถ้าเอกสารมีชื่อวิชาการเฉพาะ เช่น 'Communicative Language Teaching' หรือ 'Total Physical Response (TPR)' ให้พิมพ์ชื่อเต็มพร้อมคำแปล ไม่ใช่แค่ 'CLT' หรือ 'TPR'\n"
        "3. ถ้ามีรายละเอียดระบบอุปกรณ์ เช่น 'คอมพิวเตอร์ หรืออุปกรณ์ฉายภาพและเสียง' ให้ควักออกมาทั้งประโยค ไม่ใช่แค่ 'คอมพิวเตอร์'\n"
        "4. ห้ามละเว้นข้อมูลเพียงเพราะดูเหมือนซ้ำ ถ้าเอกสารบอกว่ามี ให้รายการนั้นต้องปรากฏในผลลัพธ์\n\n"
        "ฟิลด์ที่ต้องส่งคืน:\n"
        "- teaching_methods (array of strings): วิธีการสอน เช่น 'การสอนภาษาเพื่อการสื่อสาร (Communicative Language Teaching)', 'การสอนแบบตอบสนองด้วยท่าทาง (Total Physical Response - TPR)', 'การสาธิตและฝึกปฏิบัติ (Demonstration and Practice)', 'การเรียนรู้แบบร่วมมือ (Cooperative Learning)', 'การทำกิจกรรมกลุ่ม (Group Work)'\n"
        "- teaching_materials (array of strings): กิจกรรมการเรียนรู้/สื่อการสอน เช่น 'สื่อวิดีโอเพลง (The Greetings song จาก YouTube)', 'ป้ายชื่อกระดาษขนาด 4 x 4 นิ้ว', 'ใบงานที่ 1 เรื่อง What’s your name?', 'กระดานและปากกาเขียนกระดาน'\n"
        "- resources_needed (array of strings): แหล่งเรียนรู้/อุปกรณ์ที่ต้องการ เช่น 'คอมพิวเตอร์ หรืออุปกรณ์ฉายภาพและเสียง', 'ลำโพง/เครื่องเสียง', 'การเชื่อมต่ออินเทอร์เน็ต', 'กระดาษเขียนป้ายชื่อ', 'ดินสอและสีสำหรับวาดภาพ', 'เอกสารใบงานสำหรับนักเรียน'\n"
        "- duration_minutes (integer): ระยะเวลาการสอนเป็นนาที ต้องตรงกับค่าในเอกสาร ห้ามปัดเศษหรือเปลี่ยนค่าเอง\n"
        "- homework_assignment (string|null): การบ้านที่มอบหมาย ถ้าไม่มีให้เป็น null\n\n"
        f"เนื้อหา:\n{content}\n\n"
        "ตอบเป็น JSON object เท่านั้น ไม่มีข้อความอื่น"
    )


def build_relationships_prompt(content: str) -> str:
    """Build the LLM prompt for extracting SRO relationships."""
    return (
        "วิเคราะห์ความสัมพันธ์ระหว่างองค์ประกอบในแผนการสอนต่อไปนี้\n"
        "ส่งคืน JSON array ของความสัมพันธ์ แต่ละรายการประกอบด้วย: "
        "source_type (lesson_plan|objective|assessment), "
        "target_type (objective|assessment|student), "
        "relationship_type (teaches|assesses|requires|builds_on|supports), "
        "evidence (str), confidence (0-1)\n\n"
        f"เนื้อหา:\n{content[:2000]}\n\nตอบเป็น JSON array เท่านั้น"
    )
