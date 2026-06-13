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
คุณเป็นผู้เชี่ยวชาญด้านการศึกษาและการออกแบบการสอน กรุณาวิเคราะห์เนื้อหาแผนการสอนต่อไปนี้และดึงวัตถุประสงค์การเรียนรู้ออกมา

เนื้อหา:
{content}

บริบทการศึกษา:
{academic_context}

กรุณาดึงวัตถุประสงค์การเรียนรู้ทั้งหมดออกมา โดยพิจารณา:
1. วัตถุประสงค์ที่ชัดเจนและวัดผลได้
2. ระดับความคิดตามทฤษฎีบลูม (Remember, Understand, Apply, Analyze, Evaluate, Create)
3. ทักษะที่นักเรียนควรได้รับ (ทักษะความรู้ ทักษะกระบวนการ ทักษะความคิด ทักษะความสัมพันธ์และการสื่อสาร ทักษะการใช้เทคโนโลยี)
4. คำศัพท์สำคัญที่เกี่ยวข้อง

ผลลัพธ์ที่ต้องการ:
- รายการวัตถุประสงค์การเรียนรู้ (ไม่เกิน 10 ข้อ)
- ระดับความคิดตามทฤษฎีบลูมสำหรับแต่ละวัตถุประสงค์
- คะแนนความมั่นใจ (0-1) สำหรับแต่ละวัตถุประสงค์
""",
            variables=["content", "academic_context"],
            examples=[
                "วัตถุประสงค์: นักเรียนสามารถคำนวณพื้นที่สี่เหลี่ยมจัตุรัสได้อย่างถูกต้อง (ระดับ Apply, ความมั่นใจ: 0.9)"
            ]
        )
        
        templates["learning_objective_extraction_english"] = PromptTemplate(
            template_id="learning_objective_extraction_english",
            prompt_type=PromptType.LEARNING_OBJECTIVE_EXTRACTION,
            language=PromptLanguage.ENGLISH,
            template="""
You are an expert in education and instructional design. Please analyze the following lesson plan content and extract learning objectives.

Content:
{content}

Academic Context:
{academic_context}

Please extract all learning objectives, considering:
1. Clear and measurable objectives
2. Bloom's taxonomy levels (Remember, Understand, Apply, Analyze, Evaluate, Create)
3. Skills students should acquire (Knowledge, Process, Thinking, Communication, Technology skills)
4. Key vocabulary related to objectives

Required output:
- List of learning objectives (maximum 10)
- Bloom's taxonomy level for each objective
- Confidence score (0-1) for each objective
""",
            variables=["content", "academic_context"],
            examples=[
                "Objective: Students can calculate the area of a square correctly (Apply level, confidence: 0.9)"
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
