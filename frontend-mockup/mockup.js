
// ═══ MOCK DATA - Aligned with KRU Database Schema ═══════════════════════════════════════════════════
const SUBJ={mathematics:'คณิตศาสตร์',science:'วิทยาศาสตร์',language_arts:'ภาษาไทย',social_studies:'สังคมศึกษา',physical_education:'พลศึกษา',arts:'ศิลปะ',technology:'เทคโนโลยี',foreign_language:'ภาษาต่างประเทศ'};
const BLOOM_TH={remember:'จำ',understand:'เข้าใจ',apply:'ประยุกต์',analyze:'วิเคราะห์',evaluate:'ประเมิน',create:'สร้างสรรค์'};
const PERFORMANCE_LEVEL={excellent:'ดีเยี่ยม',good:'ดี',satisfactory:'พอใช้',needs_improvement:'ต้องปรับปรุง',unsatisfactory:'ไม่ผ่าน'};

// academic_contexts - บริบทการเรียนการสอน
let academic_contexts=[
  {id:'ac1',school_id:'sch1',name:'คณิตศาสตร์ ม.1',academic_level:'lower_secondary',subject_area:'mathematics',grade_level:1,semester:'1/2567',academic_year:'2567',curriculum_standards:['OBEC-2560'],learning_hours:40,class_size:35,special_needs:[],language_of_instruction:'Thai'},
  {id:'ac2',school_id:'sch1',name:'วิทยาศาสตร์ ม.2',academic_level:'lower_secondary',subject_area:'science',grade_level:2,semester:'1/2567',academic_year:'2567',curriculum_standards:['OBEC-2560'],learning_hours:40,class_size:32,special_needs:[],language_of_instruction:'English'},
  {id:'ac3',school_id:'sch1',name:'ภาษาไทย ม.3',academic_level:'lower_secondary',subject_area:'language_arts',grade_level:3,semester:'2/2566',academic_year:'2566',curriculum_standards:['OBEC-2560'],learning_hours:40,class_size:38,special_needs:[],language_of_instruction:'Thai'},
  {id:'ac4',school_id:'sch1',name:'สังคมศึกษา ม.2',academic_level:'lower_secondary',subject_area:'social_studies',grade_level:2,semester:'1/2567',academic_year:'2567',curriculum_standards:['OBEC-2560'],learning_hours:40,class_size:40,special_needs:[],language_of_instruction:'Thai'},
];

// lesson_plans - แผนการสอน (aligned with database schema)
let lesson_plans=[
  {id:'lp1',school_id:'sch1',teacher_id:'t1',academic_context_id:'ac1',title:'บทที่ 1: จำนวนเต็ม',description:'แผนการสอนเรื่องจำนวนเต็ม สำหรับนักเรียนชั้นม.1',subject_area:'mathematics',academic_level:'lower_secondary',grade_level:1,duration_minutes:60,lesson_date:'2024-05-15',unit_number:1,unit_title:'จำนวนและการดำเนินการ',lesson_number:1,learning_objectives_text:'นักเรียนสามารถคำนวณจำนวนเต็มได้ถูกต้อง',teaching_materials:['กระดาน','ช้อนสอบ','แบบฝึกหัด'],teaching_methods:['บรรยาย','ฝึกหัดกลุ่ม'],assessment_methods:['แบบทดสอบท้ายบท','สังเกตการณ์'],homework_assignment:'แบบฝึกหัดที่ 1-10',differentiation_strategies:['ให้ข้อสอบเพิ่มเติมสำหรับนักเรียนที่เก่ง'],curriculum_standards:['OBEC-MATH-1.1'],prerequisite_knowledge:['การบวกลบเบื้องต้น'],vocabulary_terms:['จำนวนเต็ม','บวก','ลบ','คูณ','หาร'],resources_needed:['เครื่องคิดเลข'],safety_considerations:'',content_hash:'abc123',processing_status:'completed',extraction_confidence:0.95,sro_extracted_at:'2024-05-15T10:00:00Z'},
  {id:'lp2',school_id:'sch1',teacher_id:'t1',academic_context_id:'ac1',title:'บทที่ 2: เศษส่วน',description:'แผนการสอนเรื่องเศษส่วน สำหรับนักเรียนชั้นม.1',subject_area:'mathematics',academic_level:'lower_secondary',grade_level:1,duration_minutes:60,lesson_date:'2024-05-22',unit_number:2,unit_title:'เศษส่วนและทศนิยม',lesson_number:2,learning_objectives_text:'นักเรียนเข้าใจและประยุกต์เศษส่วนได้',teaching_materials:['กระดาน','ช้อนสอบ','แบบฝึกหัด'],teaching_methods:['บรรยาย','ฝึกหัดกลุ่ม'],assessment_methods:['แบบทดสอบท้ายบท'],homework_assignment:'แบบฝึกหัดที่ 11-20',differentiation_strategies:['ใช้ภาพประกอบสำหรับนักเรียนที่ต้องการความช่วยเหลือ'],curriculum_standards:['OBEC-MATH-2.1'],prerequisite_knowledge:['จำนวนเต็ม'],vocabulary_terms:['เศษส่วน','ตัวส่วน','ตัวตั้ง'],resources_needed:['เครื่องคิดเลข'],safety_considerations:'',content_hash:'def456',processing_status:'completed',extraction_confidence:0.92,sro_extracted_at:'2024-05-22T10:00:00Z'},
  {id:'lp3',school_id:'sch1',teacher_id:'t1',academic_context_id:'ac1',title:'บทที่ 3: ทศนิยม',description:'แผนการสอนเรื่องทศนิยม สำหรับนักเรียนชั้นม.1',subject_area:'mathematics',academic_level:'lower_secondary',grade_level:1,duration_minutes:60,lesson_date:'2024-05-29',unit_number:2,unit_title:'เศษส่วนและทศนิยม',lesson_number:3,learning_objectives_text:'นักเรียนเข้าใจและประยุกต์ทศนิยมได้',teaching_materials:['กระดาน','ช้อนสอบ'],teaching_methods:['บรรยาย','ฝึกหัดกลุ่ม'],assessment_methods:['แบบทดสอบท้ายบท'],homework_assignment:'แบบฝึกหัดที่ 21-30',differentiation_strategies:[],curriculum_standards:['OBEC-MATH-2.2'],prerequisite_knowledge:['เศษส่วน'],vocabulary_terms:['ทศนิยม','จุดทศนิยม'],resources_needed:['เครื่องคิดเลข'],safety_considerations:'',content_hash:'ghi789',processing_status:'completed',extraction_confidence:0.88,sro_extracted_at:'2024-05-29T10:00:00Z'},
];

// learning_objectives - วัตถุประสงค์การเรียนรู้ (aligned with database schema)
let learning_objectives=[
  {id:'lo1',lesson_plan_id:'lp1',academic_context_id:'ac1',title:'คำนวณจำนวนเต็มได้',description:'นักเรียนสามารถบวก ลบ คูณ หาร จำนวนเต็มได้ถูกต้อง',bloom_taxonomy_level:'apply',objective_type:'skill',cognitive_domain:'การคิดเชิงคำนวณ',psychomotor_domain:'',affective_domain:'',is_measurable:true,measurement_criteria:['ตอบถูก 80% ขึ้นไป'],success_indicators:['บวกได้ถูกต้อง','ลบได้ถูกต้อง'],assessment_methods:['แบบทดสอบ'],curriculum_standards:['OBEC-MATH-1.1.1'],prerequisite_objectives:[],difficulty_level:2,estimated_time_minutes:20,teaching_strategies:['ฝึกหัดแบบกลุ่ม'],extraction_confidence:0.93,source_text:'นักเรียนสามารถคำนวณจำนวนเต็มได้ถูกต้อง',position_in_lesson:1},
  {id:'lo2',lesson_plan_id:'lp1',academic_context_id:'ac1',title:'เข้าใจสมบัติจำนวนเต็ม',description:'นักเรียนเข้าใจสมบัติของจำนวนเต็มและนำไปใช้แก้ปัญหาได้',bloom_taxonomy_level:'understand',objective_type:'knowledge',cognitive_domain:'การคิดเชิงวิเคราะห์',psychomotor_domain:'',affective_domain:'',is_measurable:true,measurement_criteria:['อธิบายสมบัติได้อย่างน้อย 2 ข้อ'],success_indicators:['อธิบายสมบัติการสลับที่ได้','อธิบายสมบัติการจัดหมู่ได้'],assessment_methods:['แบบทดสอบเชิงอธิบาย'],curriculum_standards:['OBEC-MATH-1.1.2'],prerequisite_objectives:['lo1'],difficulty_level:3,estimated_time_minutes:25,teaching_strategies:['อภิปรายกลุ่ม'],extraction_confidence:0.87,source_text:'นักเรียนเข้าใจสมบัติของจำนวนเต็ม',position_in_lesson:2},
  {id:'lo3',lesson_plan_id:'lp2',academic_context_id:'ac1',title:'เข้าใจเศษส่วน',description:'นักเรียนเข้าใจความหมายและประเภทของเศษส่วน',bloom_taxonomy_level:'understand',objective_type:'knowledge',cognitive_domain:'การคิดเชิงแนวคิด',psychomotor_domain:'',affective_domain:'',is_measurable:true,measurement_criteria:['ระบุประเภทเศษส่วนได้ถูกต้อง'],success_indificates:['แยกเศษส่วนปกติได้','แยกเศษส่วนเที่ยงได้'],assessment_methods:['แบบทดสอบ'],curriculum_standards:['OBEC-MATH-2.1.1'],prerequisite_objectives:[],difficulty_level:2,estimated_time_minutes:20,teaching_strategies:['ใช้ภาพประกอบ'],extraction_confidence:0.91,source_text:'นักเรียนเข้าใจความหมายและประเภทของเศษส่วน',position_in_lesson:1},
  {id:'lo4',lesson_plan_id:'lp2',academic_context_id:'ac1',title:'บวกลบเศษส่วนได้',description:'นักเรียนสามารถบวกและลบเศษส่วนที่มีตัวส่วนเท่ากันได้',bloom_taxonomy_level:'apply',objective_type:'skill',cognitive_domain:'การคิดเชิงคำนวณ',psychomotor_domain:'',affective_domain:'',is_measurable:true,measurement_criteria:['คำนวณถูก 85% ขึ้นไป'],success_indicators:['บวกเศษส่วนได้','ลบเศษส่วนได้'],assessment_methods:['แบบทดสอบ'],curriculum_standards:['OBEC-MATH-2.1.2'],prerequisite_objectives:['lo3'],difficulty_level:3,estimated_time_minutes:25,teaching_strategies:['ฝึกหัดแบบคู่'],extraction_confidence:0.89,source_text:'นักเรียนสามารถบวกและลบเศษส่วนที่มีตัวส่วนเท่ากันได้',position_in_lesson:2},
  {id:'lo5',lesson_plan_id:'lp3',academic_context_id:'ac1',title:'เข้าใจทศนิยม',description:'นักเรียนเข้าใจความหมายและค่าของทศนิยม',bloom_taxonomy_level:'understand',objective_type:'knowledge',cognitive_domain:'การคิดเชิงแนวคิด',psychomotor_domain:'',affective_domain:'',is_measurable:true,measurement_criteria:['อ่านค่าทศนิยมได้ถูกต้อง'],success_indicators:['อ่านทศนิยมได้','เขียนทศนิยมได้'],assessment_methods:['แบบทดสอบ'],curriculum_standards:['OBEC-MATH-2.2.1'],prerequisite_objectives:['lo3'],difficulty_level:2,estimated_time_minutes:20,teaching_strategies:['ใช้ตัวอย่างจริง'],extraction_confidence:0.88,source_text:'นักเรียนเข้าใจความหมายและค่าของทศนิยม',position_in_lesson:1},
];

// assessment_items - รายการประเมิน (aligned with database schema)
let assessment_items=[
  {id:'ai1',lesson_plan_id:'lp1',teacher_id:'t1',learning_objective_id:'lo1',title:'แบบทดสอบท้ายบท จำนวนเต็ม',description:'แบบทดสอบท้ายบทเรื่องจำนวนเต็ม',assessment_type:'summative',instructions:'ทำแบบทดสอบทุกข้อ',question_text:'',question_type:'',options:'',correct_answer:'',scoring_rubric:{},max_points:100,difficulty_level:2,estimated_time_minutes:45,cognitive_demand:'Webb Level 2',content_area:'จำนวนเต็ม',allows_multiple_attempts:false,time_limit_minutes:45,randomize_options:false,requires_manual_grading:true,curriculum_standards:['OBEC-MATH-1.1'],assessed_skills:['การคำนวณ','การแก้สมการ'],extraction_confidence:0.95,source_text:'',position_in_lesson:1,milestone_type:'formative',questions:[
    {id:'q1',text:'คำนวณ 15 + 23 = ?',type:'multiple_choice',points:10,rubric:'ตอบถูกครบ 10 คะแนน, ตอบผิด 0 คะแนน',linkedObjectiveId:'lo1'},
    {id:'q2',text:'แก้สมการ x - 7 = 12',type:'short_answer',points:15,rubric:'ตอบถูก x=19 ครบ 15 คะแนน, ตอบผิด 0 คะแนน',linkedObjectiveId:'lo1'},
    {id:'q3',text:'จงหาผลคูณของ -4 และ 6',type:'short_answer',points:10,rubric:'ตอบถูก -24 ครบ 10 คะแนน',linkedObjectiveId:'lo1'},
    {id:'q4',text:'อธิบายสมบัติการสลับที่ในการบวกจำนวนเต็ม',type:'essay',points:20,rubric:'อธิบายถูกต้องพร้อมตัวอย่าง 20 คะแนน, อธิบายบางส่วน 10-15 คะแนน',linkedObjectiveId:'lo2'},
  ]},
  {id:'ai2',lesson_plan_id:'lp2',teacher_id:'t1',learning_objective_id:'lo4',title:'แบบทดสอบท้ายบท เศษส่วน',description:'แบบทดสอบท้ายบทเรื่องเศษส่วน',assessment_type:'summative',instructions:'ทำแบบทดสอบทุกข้อ',question_text:'',question_type:'',options:'',correct_answer:'',scoring_rubric:{},max_points:100,difficulty_level:2,estimated_time_minutes:45,cognitive_demand:'Webb Level 2',content_area:'เศษส่วน',allows_multiple_attempts:false,time_limit_minutes:45,randomize_options:false,requires_manual_grading:true,curriculum_standards:['OBEC-MATH-2.1'],assessed_skills:['การคำนวณเศษส่วน'],extraction_confidence:0.92,source_text:'',position_in_lesson:1,milestone_type:'midterm',questions:[
    {id:'q5',text:'บวก 1/4 + 2/4 = ?',type:'multiple_choice',points:10,rubric:'ตอบถูก 3/4 ครบ 10 คะแนน',linkedObjectiveId:'lo4'},
    {id:'q6',text:'ลบ 5/6 - 1/6 = ?',type:'short_answer',points:10,rubric:'ตอบถูก 4/6 หรือ 2/3 ครบ 10 คะแนน',linkedObjectiveId:'lo4'},
    {id:'q7',text:'อธิบายความหมายของเศษส่วน',type:'essay',points:20,rubric:'อธิบายถูกต้องพร้อมตัวอย่าง 20 คะแนน',linkedObjectiveId:'lo3'},
  ]},
];

// student_performances - ผลการเรียนรู้นักเรียน (aligned with database schema)
let student_performances=[
  {id:'sp1',student_id:'std1',lesson_plan_id:'lp1',assessment_item_id:'ai1',learning_objective_id:'lo1',score:85,max_score:100,percentage:85,performance_level:'good',assessment_date:'2024-05-20',time_taken_minutes:40,attempts:1,student_response:'',feedback:'',teacher_comments:'',strengths:['การคำนวณพื้นฐาน','การแก้สมการ'],weaknesses:['การอธิบายแนวคิด'],improvement_suggestions:['ฝึกทักษะการเขียนอธิบายแนวคิดเพิ่มเติม'],next_steps:['ฝึกแก้สมการที่ซับซ้อน'],learning_conditions:{},accommodations:[],confidence_score:0.90,auto_graded:false,manual_review_required:true,questionScores:[{questionId:'q1',score:10,maxScore:10},{questionId:'q2',score:15,maxScore:15},{questionId:'q3',score:8,maxScore:10},{questionId:'q4',score:52,maxScore:65}]},
  {id:'sp2',student_id:'std2',lesson_plan_id:'lp1',assessment_item_id:'ai1',learning_objective_id:'lo1',score:92,max_score:100,percentage:92,performance_level:'excellent',assessment_date:'2024-05-20',time_taken_minutes:35,attempts:1,student_response:'',feedback:'',teacher_comments:'',strengths:['การคำนวณทุกข้อ','การอธิบายแนวคิด'],weaknesses:[],improvement_suggestions:['พัฒนาต่อยอดในหัวข้อที่ซับซ้อน'],next_steps:['เรียนรู้หัวข้อขั้นสูง'],learning_conditions:{},accommodations:[],confidence_score:0.95,auto_graded:false,manual_review_required:false,questionScores:[{questionId:'q1',score:10,maxScore:10},{questionId:'q2',score:15,maxScore:15},{questionId:'q3',score:10,maxScore:10},{questionId:'q4',score:57,maxScore:65}]},
  {id:'sp3',student_id:'std3',lesson_plan_id:'lp1',assessment_item_id:'ai1',learning_objective_id:'lo1',score:78,max_score:100,percentage:78,performance_level:'satisfactory',assessment_date:'2024-05-20',time_taken_minutes:45,attempts:1,student_response:'',feedback:'',teacher_comments:'',strengths:['การอธิบายแนวคิด'],weaknesses:['การคำนวณเชิงลบ','การแก้สมการ'],improvement_suggestions:['ฝึกการคำนวณจำนวนเต็มเชิงลบเพิ่มเติม'],next_steps:['ทบทวนการคำนวณพื้นฐาน'],learning_conditions:{},accommodations:['เวลาเพิ่ม'],confidence_score:0.85,auto_graded:false,manual_review_required:true,questionScores:[{questionId:'q1',score:8,maxScore:10},{questionId:'q2',score:12,maxScore:15},{questionId:'q3',score:6,maxScore:10},{questionId:'q4',score:52,maxScore:65}]},
  {id:'sp4',student_id:'std4',lesson_plan_id:'lp1',assessment_item_id:'ai1',learning_objective_id:'lo1',score:88,max_score:100,percentage:88,performance_level:'good',assessment_date:'2024-05-20',time_taken_minutes:38,attempts:1,student_response:'',feedback:'',teacher_comments:'',strengths:['การคำนวณพื้นฐาน'],weaknesses:['การแก้สมการที่ซับซ้อน'],improvement_suggestions:['ฝึกแก้สมการหลายขั้นตอนเพิ่มเติม'],next_steps:['ฝึกแก้สมการที่ซับซ้อน'],learning_conditions:{},accommodations:[],confidence_score:0.88,auto_graded:false,manual_review_required:false,questionScores:[{questionId:'q1',score:10,maxScore:10},{questionId:'q2',score:13,maxScore:15},{questionId:'q3',score:10,maxScore:10},{questionId:'q4',score:55,maxScore:65}]},
  {id:'sp5',student_id:'std5',lesson_plan_id:'lp2',assessment_item_id:'ai2',learning_objective_id:'lo4',score:95,max_score:100,percentage:95,performance_level:'excellent',assessment_date:'2024-05-27',time_taken_minutes:30,attempts:1,student_response:'',feedback:'',teacher_comments:'',strengths:['ทุกทักษะ','การอธิบายอย่างละเอียด'],weaknesses:[],improvement_suggestions:['พร้อมเรียนรู้หัวข้อขั้นสูงต่อไป'],next_steps:['เรียนรู้ทศนิยม'],learning_conditions:{},accommodations:[],confidence_score:0.97,auto_graded:false,manual_review_required:false,questionScores:[{questionId:'q5',score:10,maxScore:10},{questionId:'q6',score:10,maxScore:10},{questionId:'q7',score:20,maxScore:20}]},
];

// Legacy compatibility - courses array for backward compatibility
let courses=[
  {id:'ac1',name:'คณิตศาสตร์ ม.1',subject:'mathematics',grade:'ม.1',year:'2567',semester:'1',program_type:'MEP',classrooms:['ม.1/1','ม.1/2','ม.1/3'],size:105,plans:3,verified:2,exams:2,scores:1,color:'#3b82f6',risk_count:1},
  {id:'ac2',name:'วิทยาศาสตร์ ม.2',subject:'science',grade:'ม.2',year:'2567',semester:'1',program_type:'EP',classrooms:['ม.2/1','ม.2/2'],size:64,plans:1,verified:1,exams:0,scores:0,color:'#10b981',risk_count:0},
  {id:'ac3',name:'ภาษาไทย ม.3',subject:'language_arts',grade:'ม.3',year:'2566',semester:'2',program_type:'ปกติ',classrooms:['ม.3/1','ม.3/2','ม.3/3'],size:114,plans:5,verified:5,exams:3,scores:3,color:'#f59e0b',risk_count:0},
  {id:'ac4',name:'สังคมศึกษา ม.2',subject:'social_studies',grade:'ม.2',year:'2567',semester:'1',program_type:'ปกติ',classrooms:['ม.2/3','ม.2/4'],size:80,plans:2,verified:0,exams:0,scores:0,color:'#8b5cf6',risk_count:0},
];

// Legacy compatibility - plans array
let plans=lesson_plans.map(lp=>({
  id:lp.id,
  ctxId:lp.academic_context_id,
  title:lp.title,
  status:lp.processing_status==='completed'?'verified':'pending',
  bloom:learning_objectives.find(lo=>lo.lesson_plan_id===lp.id)?.bloom_taxonomy_level||'apply',
  objectives:lp.learning_objectives_text,
  objectivesList:learning_objectives.filter(lo=>lo.lesson_plan_id===lp.id).map(lo=>({
    id:lo.id,
    title:lo.title,
    description:lo.description,
    bloomLevel:lo.bloom_taxonomy_level,
    confidence:lo.extraction_confidence
  }))
}));

// Legacy compatibility - exams array
let exams=assessment_items.map(ai=>({
  id:ai.id,
  ctxId:academic_contexts.find(ac=>ac.id===ai.lesson_plan_id)?.academic_context_id||ai.lesson_plan_id,
  planId:ai.lesson_plan_id,
  title:ai.title,
  type:ai.assessment_type,
  milestone_type:ai.milestone_type,
  maxPoints:ai.max_points,
  status:'verified',
  questions:ai.questions
}));

// Legacy compatibility - scores array
let scores=student_performances.map(sp=>({
  id:sp.id,
  anonymizedId:'STD-'+sp.student_id.replace('std',''),
  examId:sp.assessment_item_id,
  classroom:academic_contexts.find(ac=>ac.id===sp.lesson_plan_id)?.grade_level===1?'ม.1/1':'ม.1/2',
  totalScore:sp.score,
  maxScore:sp.max_score,
  percentage:sp.percentage,
  questionScores:sp.questionScores,
  analysis:{
    strengths:sp.strengths,
    weaknesses:sp.weaknesses,
    recommendations:sp.improvement_suggestions[0]||''
  }
}));

let selectedCourse=null;
let expandedPlanId=null;
let expandedExamId=null;
let selectedAssessmentPlanIds=[];
let selectedPerformanceExamId=null;
let selectedClassroom=null;
let classroomTags=[];

// ═══ EXECUTIVE DASHBOARD DATA ═══════════════════════════════════════════════════
let executiveFilters={
  years:['2567'],
  terms:['1'],
  subjects:'all',
  grades:['ม.1','ม.2']
};

// Executive mock data - multi-year
let executiveData={
  schools:[{id:'sch1',name:'โรงเรียนสาธิตฯ',code:'SCH001',province:'กรุงเทพฯ',type:'public',students:363,teachers:12}],
  teachers:[
    {id:'t1',name:'ครูสมชาย',subject:'mathematics',submitted:12,pending:2},
    {id:'t2',name:'ครูสมหญิง',subject:'science',submitted:10,pending:1},
    {id:'t3',name:'ครูวิชัย',subject:'language_arts',submitted:8,pending:3},
    {id:'t4',name:'ครูสุดา',subject:'social_studies',submitted:9,pending:0}
  ],
  redZoneStudents:[
    {id:'std1',name:'น.ส. ก.',classroom:'ม.1/1',subject:'mathematics',scores:[45,52,48],avg:48.7},
    {id:'std2',name:'ด.ช. ข.',classroom:'ม.1/2',subject:'mathematics',scores:[42,55,50],avg:49.0},
    {id:'std3',name:'น.ส. ค.',classroom:'ม.2/1',subject:'science',scores:[38,45,42],avg:41.7},
    {id:'std4',name:'ด.ช. ง.',classroom:'ม.1/1',subject:'language_arts',scores:[50,48,52],avg:50.0},
    {id:'std5',name:'น.ส. จ.',classroom:'ม.2/2',subject:'mathematics',scores:[40,48,45],avg:44.3},
    {id:'std6',name:'ด.ช. ฉ.',classroom:'ม.1/3',subject:'science',scores:[35,42,40],avg:39.0},
    {id:'std7',name:'น.ส. ช.',classroom:'ม.2/1',subject:'social_studies',scores:[45,50,48],avg:47.7},
    {id:'std8',name:'ด.ช. ซ.',classroom:'ม.1/2',subject:'mathematics',scores:[48,52,50],avg:50.0}
  ],
  yearlyTrends:[
    {year:'2565',avgScore:78.5,math:82,science:80,thai:75,social:76},
    {year:'2566',avgScore:82.3,math:86,science:84,thai:79,social:80},
    {year:'2567',avgScore:87.6,math:89,science:87,thai:86,social:88}
  ],
  subjectDistribution:[
    {subject:'mathematics',count:45,percentage:25},
    {subject:'science',count:40,percentage:22},
    {subject:'language_arts',count:50,percentage:28},
    {subject:'social_studies',count:30,percentage:17},
    {subject:'physical_education',count:10,percentage:5},
    {subject:'arts',count:5,percentage:3}
  ],
  heatmapData:[
    {classroom:'ม.1/1',math:89,science:85,thai:82,social:88},
    {classroom:'ม.1/2',math:85,science:82,thai:80,social:85},
    {classroom:'ม.1/3',math:82,science:80,thai:78,social:82},
    {classroom:'ม.2/1',math:88,science:87,thai:85,social:86},
    {classroom:'ม.2/2',math:90,science:88,thai:87,social:89}
  ]
};

// ═══ BLUEPRINT MOCK DATA ════════════════════════════════════════════════════════
const bloomHeatmapData=[
  {level:'remember',label:'จำ (Remember)',exams:{formative:92,midterm:88,final:90}},
  {level:'understand',label:'เข้าใจ (Understand)',exams:{formative:85,midterm:82,final:86}},
  {level:'apply',label:'ประยุกต์ (Apply)',exams:{formative:78,midterm:74,final:80}},
  {level:'analyze',label:'วิเคราะห์ (Analyze)',exams:{formative:65,midterm:60,final:68}},
  {level:'evaluate',label:'ประเมิน (Evaluate)',exams:{formative:58,midterm:52,final:60}},
  {level:'create',label:'สร้างสรรค์ (Create)',exams:{formative:50,midterm:45,final:55}},
];

const classroomRiskData=[
  {id:'std1',anonymizedId:'STD-001',avg:45.3,risk:'red',subjects:['mathematics'],scores:[42,45,49]},
  {id:'std2',anonymizedId:'STD-002',avg:68.2,risk:'yellow',subjects:['science'],scores:[65,68,72]},
  {id:'std3',anonymizedId:'STD-003',avg:82.5,risk:'green',subjects:['mathematics'],scores:[80,83,85]},
  {id:'std4',anonymizedId:'STD-004',avg:51.0,risk:'red',subjects:['language_arts'],scores:[48,52,53]},
  {id:'std5',anonymizedId:'STD-005',avg:93.0,risk:'green',subjects:['mathematics'],scores:[91,93,95]},
  {id:'std6',anonymizedId:'STD-006',avg:72.0,risk:'yellow',subjects:['social_studies'],scores:[70,72,74]},
];

const alignmentScores=[
  {classroom:'ม.1/1',score:94,status:'aligned',plans_count:3,matched:3},
  {classroom:'ม.1/2',score:78,status:'partial',plans_count:3,matched:2},
  {classroom:'ม.1/3',score:55,status:'misaligned',plans_count:3,matched:1},
  {classroom:'ม.2/1',score:88,status:'aligned',plans_count:2,matched:2},
  {classroom:'ม.2/2',score:62,status:'partial',plans_count:2,matched:1},
];

const redZoneAggregate=[
  {classroom:'ม.1/1',green:22,yellow:8,red:2,total:32},
  {classroom:'ม.1/2',green:18,yellow:10,red:4,total:32},
  {classroom:'ม.1/3',green:15,yellow:12,red:6,total:33},
  {classroom:'ม.2/1',green:24,yellow:6,red:2,total:32},
  {classroom:'ม.2/2',green:20,yellow:9,red:3,total:32},
];

const hakeGainData=[
  {classroom:'ม.1/1',pre:62,post:87,gain:0.66,level:'High'},
  {classroom:'ม.1/2',pre:58,post:78,gain:0.48,level:'Medium'},
  {classroom:'ม.1/3',pre:55,post:72,gain:0.38,level:'Medium'},
  {classroom:'ม.2/1',pre:65,post:88,gain:0.66,level:'High'},
  {classroom:'ม.2/2',pre:70,post:90,gain:0.67,level:'High'},
];

const crossSubjectStats=[
  {subject:'mathematics',label:'คณิตศาสตร์',mean:89,passRate:92,sd:8.2,color:'#3b82f6'},
  {subject:'science',label:'วิทยาศาสตร์',mean:87,passRate:89,sd:9.1,color:'#10b981'},
  {subject:'language_arts',label:'ภาษาไทย',mean:86,passRate:88,sd:7.5,color:'#f59e0b'},
  {subject:'social_studies',label:'สังคมศึกษา',mean:80,passRate:84,sd:10.2,color:'#8b5cf6'},
  {subject:'physical_education',label:'พลศึกษา',mean:92,passRate:96,sd:5.8,color:'#ef4444'},
  {subject:'arts',label:'ศิลปะ',mean:88,passRate:91,sd:6.9,color:'#ec4899'},
];

// ═══ V2 MOCK DATA ════════════════════════════════════════════════════════════

const assessmentGapData=[
  {objective_id:'LO-001',title:'บวกลบจำนวนเต็ม',bloom:'apply',exam_count:3,status:'covered'},
  {objective_id:'LO-002',title:'บวกลบเศษส่วน',bloom:'apply',exam_count:0,status:'gap'},
  {objective_id:'LO-003',title:'โจทย์ปัญหาเศษส่วน',bloom:'analyze',exam_count:1,status:'partial'},
  {objective_id:'LO-004',title:'สมบัติจำนวนเต็ม',bloom:'remember',exam_count:4,status:'covered'},
  {objective_id:'LO-005',title:'การแก้สมการ',bloom:'analyze',exam_count:0,status:'gap'},
  {objective_id:'LO-006',title:'การประยุกต์สมการ',bloom:'create',exam_count:0,status:'gap'},
];

const overTestingAlerts=[
  {item_id:'AI-005',title:'วิเคราะห์กราฟสมการเชิงเส้น',planned_bloom:'understand',actual_bloom:'analyze',flag:'over_scope'},
  {item_id:'AI-008',title:'สร้างโมเดลทางคณิตศาสตร์',planned_bloom:'apply',actual_bloom:'create',flag:'over_scope'},
  {item_id:'AI-003',title:'คำนวณเปอร์เซ็นต์',planned_bloom:'apply',actual_bloom:'apply',flag:'ok'},
  {item_id:'AI-011',title:'แยกแยะประเภทจำนวน',planned_bloom:'understand',actual_bloom:'understand',flag:'ok'},
  {item_id:'AI-014',title:'ประเมินความสมเหตุสมผล',planned_bloom:'remember',actual_bloom:'evaluate',flag:'over_scope'},
];

const bloomCohortData=[
  {classroom:'ม.1/1',remember:92,understand:85,apply:72,analyze:55,evaluate:40,create:30},
  {classroom:'ม.1/2',remember:88,understand:80,apply:65,analyze:48,evaluate:35,create:22},
  {classroom:'ม.1/3',remember:82,understand:74,apply:58,analyze:40,evaluate:28,create:18},
  {classroom:'ม.2/1',remember:94,understand:88,apply:78,analyze:62,evaluate:50,create:38},
  {classroom:'ม.2/2',remember:90,understand:86,apply:75,analyze:60,evaluate:48,create:35},
];

const remediationGroups=[
  {group_id:'G1',topic:'บวกลบเศษส่วน (LO-002)',objective_id:'LO-002',bloom_gap:'apply',
   students:['STD-001','STD-004','STD-007','STD-012','STD-015']},
  {group_id:'G2',topic:'การแก้สมการ (LO-005)',objective_id:'LO-005',bloom_gap:'analyze',
   students:['STD-002','STD-010','STD-018']},
  {group_id:'G3',topic:'สมบัติจำนวนเต็ม (LO-004)',objective_id:'LO-004',bloom_gap:'remember',
   students:['STD-004','STD-008','STD-021','STD-025']},
];

const itemAnalysisData=[
  {item_no:1,title:'บวกจำนวนเต็มพื้นฐาน',bloom:'remember',p_value:0.92,r_value:0.18,status:'easy'},
  {item_no:2,title:'ลบจำนวนเต็มลบ',bloom:'understand',p_value:0.78,r_value:0.45,status:'good'},
  {item_no:3,title:'คูณเศษส่วน',bloom:'apply',p_value:0.61,r_value:0.52,status:'good'},
  {item_no:4,title:'วิเคราะห์กราฟสมการ',bloom:'analyze',p_value:0.28,r_value:0.09,status:'poor'},
  {item_no:5,title:'แก้สมการ 2 ตัวแปร',bloom:'apply',p_value:0.55,r_value:0.48,status:'good'},
  {item_no:6,title:'โจทย์ปัญหาเศษส่วน',bloom:'analyze',p_value:0.33,r_value:0.22,status:'fair'},
  {item_no:7,title:'ประยุกต์ใช้สมบัติจำนวนเต็ม',bloom:'apply',p_value:0.70,r_value:0.41,status:'good'},
  {item_no:8,title:'สร้างสูตร',bloom:'create',p_value:0.20,r_value:0.06,status:'poor'},
];

const distractorData=[
  {item_no:2,title:'ลบจำนวนเต็มลบ',choices:{A:62,B:18,C:15,D:5},correct:'A',
   flags:['D มีเพียง 5% — ตัวลวงไม่มีประสิทธิภาพ']},
  {item_no:4,title:'วิเคราะห์กราฟสมการ',choices:{A:28,B:32,C:28,D:12},correct:'B',
   flags:['D ต่ำกว่า 15% — แนะนำเปลี่ยนตัวลวง D']},
  {item_no:6,title:'โจทย์ปัญหาเศษส่วน',choices:{A:33,B:0,C:42,D:25},correct:'C',
   flags:['B ไม่มีใครเลือกเลย (0%) — ตัวลวง B ไม่มีประสิทธิภาพ']},
];

const workloadData=[
  {unit:'หน่วย 1: จำนวนเต็ม',duration_min:480,homework_count:8,bloom_max:'apply'},
  {unit:'หน่วย 2: เศษส่วน',duration_min:360,homework_count:12,bloom_max:'analyze'},
  {unit:'หน่วย 3: ทศนิยม',duration_min:300,homework_count:6,bloom_max:'apply'},
  {unit:'หน่วย 4: สมการ',duration_min:420,homework_count:10,bloom_max:'create'},
  {unit:'หน่วย 5: กราฟ',duration_min:240,homework_count:5,bloom_max:'evaluate'},
];

const knowledgeMapData=[
  {id:'LO-001',title:'จำนวนเต็ม',prereqs:[],mastery:'pass',x:60,y:40},
  {id:'LO-002',title:'เศษส่วน',prereqs:['LO-001'],mastery:'fail',x:200,y:40},
  {id:'LO-003',title:'ทศนิยม',prereqs:['LO-001'],mastery:'pass',x:200,y:130},
  {id:'LO-004',title:'สมบัติ',prereqs:['LO-001'],mastery:'pass',x:200,y:220},
  {id:'LO-005',title:'สมการ',prereqs:['LO-002','LO-003'],mastery:'locked',x:360,y:80},
  {id:'LO-006',title:'ประยุกต์',prereqs:['LO-005'],mastery:'locked',x:500,y:80},
];

const behavioralMetadata=[
  {student_id:'STD-001',item_no:1,score_pct:95,time_min:1.2,attempts:1,flag:'guess'},
  {student_id:'STD-001',item_no:4,score_pct:20,time_min:18.5,attempts:3,flag:'confused'},
  {student_id:'STD-002',item_no:2,score_pct:85,time_min:4.1,attempts:1,flag:'normal'},
  {student_id:'STD-002',item_no:6,score_pct:30,time_min:22.0,attempts:2,flag:'confused'},
  {student_id:'STD-003',item_no:3,score_pct:100,time_min:1.5,attempts:1,flag:'guess'},
  {student_id:'STD-004',item_no:4,score_pct:10,time_min:25.0,attempts:3,flag:'confused'},
  {student_id:'STD-005',item_no:7,score_pct:90,time_min:6.8,attempts:1,flag:'normal'},
  {student_id:'STD-006',item_no:5,score_pct:75,time_min:8.2,attempts:2,flag:'normal'},
  {student_id:'STD-001',item_no:3,score_pct:40,time_min:15.0,attempts:2,flag:'normal'},
  {student_id:'STD-003',item_no:6,score_pct:60,time_min:9.5,attempts:1,flag:'normal'},
];

const crossClassMasteryData=[
  {objective:'LO-001',title:'จำนวนเต็ม',m1_1:92,m1_2:88,m1_3:82,m2_1:94,program_normal:88,program_mep:95,program_ep:97},
  {objective:'LO-002',title:'เศษส่วน',m1_1:65,m1_2:58,m1_3:52,m2_1:72,program_normal:60,program_mep:82,program_ep:90},
  {objective:'LO-003',title:'ทศนิยม',m1_1:78,m1_2:74,m1_3:68,m2_1:82,program_normal:72,program_mep:88,program_ep:92},
  {objective:'LO-005',title:'สมการ',m1_1:55,m1_2:48,m1_3:42,m2_1:62,program_normal:50,program_mep:74,program_ep:85},
];

const studentAIAnalysis={
  'std1':{
    strengths:['ผ่านระดับ Remember และ Understand ครบ 100%','คะแนน Formative ดีขึ้นต่อเนื่อง 3 ครั้ง'],
    weaknesses:['ยังไม่ผ่านระดับ Apply ในหน่วยเศษส่วน (20%)','ใช้เวลาทำข้อสอบสั้นผิดปกติ — อาจเดาคำตอบ'],
    improvement_suggestions:['ฝึกโจทย์ประยุกต์ใช้เพิ่ม 10 ข้อ/สัปดาห์','เข้าร่วมกลุ่มซ่อมเสริมหน่วยเศษส่วน (G1)'],
    next_steps:['ทดสอบย่อย LO-002 ซ้ำในสัปดาห์หน้า','ทบทวนข้อสอบข้อที่ 4 ที่ตอบผิดใน Midterm']
  },
  'std2':{
    strengths:['คะแนนเฉลี่ยอยู่ในระดับเฝ้าระวัง — มีแนวโน้มพัฒนาขึ้น','ผ่านระดับ Remember ครบ'],
    weaknesses:['ยังไม่ผ่านระดับ Analyze (18%)','ใช้เวลาทำข้อสอบนานผิดปกติ — อาจสับสนในโจทย์'],
    improvement_suggestions:['จัดคู่เรียนกับนักเรียนที่ผ่านระดับ Analyze แล้ว','ทบทวนแนวคิด LO-005 (สมการ)'],
    next_steps:['เข้าร่วมกลุ่ม G2 (ซ่อมเสริมสมการ)','ทำแบบฝึกหัด 5 ข้อ/วัน เป็นเวลา 2 สัปดาห์']
  },
  'std4':{
    strengths:['เข้าชั้นเรียนสม่ำเสมอ','มีความพยายามสูง (attempts เฉลี่ย 2.8 ครั้ง/ข้อ)'],
    weaknesses:['คะแนนต่ำกว่า 60% ในทุกระดับ Bloom ตั้งแต่ Apply ขึ้นไป','ผลสัมฤทธิ์ไม่พัฒนาใน 3 Formative ต่อเนื่อง'],
    improvement_suggestions:['ควรพบครูที่ปรึกษาเพื่อวางแผนพัฒนารายบุคคล','พิจารณาจัดเข้าโปรแกรม intensive support'],
    next_steps:['นัดพบผู้ปกครองเพื่อรับทราบสถานการณ์','ทดสอบ pre-requisite LO-001 ก่อนเริ่ม LO-002']
  },
};

// ═══ NAVIGATION ═══════════════════════════════════════════════════
function nav(pageId){
  document.querySelectorAll('.pg').forEach(el=>el.classList.remove('on'));
  document.getElementById('pg-'+pageId).classList.add('on');
}

function openM(id,e){
  if(e) e.stopPropagation();
  if(id==='m-new'){
    classroomTags=[];
    renderClassroomTags();
    document.getElementById('nw-classroom-input').value='';
  }
  document.getElementById(id).classList.remove('hidden');
}

function closeM(id,e){
  if(e && e.target!==e.currentTarget) return;
  document.getElementById(id).classList.add('hidden');
}

// ═══ CLASSROOM TAG INPUT SYSTEM ═══════════════════════════════════════
document.addEventListener('DOMContentLoaded',function(){
  const classroomInput=document.getElementById('nw-classroom-input');
  if(classroomInput){
    classroomInput.addEventListener('keydown',function(e){
      if(e.key==='Enter' || e.key===','){
        e.preventDefault();
        const value=this.value.trim().replace(/,/g,'');
        if(value && !classroomTags.includes(value)){
          classroomTags.push(value);
          renderClassroomTags();
          this.value='';
        }
      }
    });
  }
});

function renderClassroomTags(){
  const container=document.getElementById('nw-classroom-tags');
  if(!container) return;
  container.innerHTML=classroomTags.map((tag,index)=>`
    <span class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-gradient-to-r from-blue-50 to-indigo-50 text-blue-700 text-sm font-medium rounded-lg border border-blue-200 shadow-sm hover:shadow-md transition-all duration-200">
      <svg class="w-3.5 h-3.5 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"/></svg>
      ${tag}
      <button onclick="removeClassroomTag(${index})" class="ml-1 text-blue-400 hover:text-red-500 hover:bg-red-50 rounded-full p-0.5 transition-all duration-200">
        <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/></svg>
      </button>
    </span>
  `).join('');
}

function removeClassroomTag(index){
  classroomTags.splice(index,1);
  renderClassroomTags();
}

// ═══ COURSE COMMAND HUB ═══════════════════════════════════════════════════
function renderCards(){
  const q=document.getElementById('q').value.toLowerCase();
  const filtered=courses.filter(c=>c.name.toLowerCase().includes(q)||SUBJ[c.subject]?.includes(q)||c.grade.includes(q));
  const grid=document.getElementById('grid');
  grid.innerHTML='';
  
  // Add New Course Card
  grid.innerHTML+=`
    <div onclick="openM('m-new')" class="bg-white border-2 border-dashed rounded-xl p-8 text-center cursor-pointer hover:border-blue-400 hover:bg-blue-50/20 transition-all group">
      <div class="w-14 h-14 bg-blue-50 group-hover:bg-blue-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-colors">
        <svg class="w-7 h-7 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 4v16m8-8H4"/></svg>
      </div>
      <p class="font-semibold text-gray-700">เปิดวิชาเรียนใหม่</p>
      <p class="text-xs text-gray-400 mt-1">คลิกเพื่อสร้างวิชาเรียน</p>
    </div>
  `;
  
  filtered.forEach(c=>{
    const programBadge=c.program_type==='MEP'?'bg-purple-100 text-purple-700 border-purple-200':c.program_type==='EP'?'bg-blue-100 text-blue-700 border-blue-200':'bg-gray-100 text-gray-600 border-gray-200';
    const riskBadge=c.risk_count>0?`<div class="mt-2 px-2 py-1 bg-red-50 border border-red-200 rounded-lg flex items-center gap-1.5">
      <svg class="w-3.5 h-3.5 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
      <span class="text-xs font-medium text-red-700">มีเด็กกลุ่มเสี่ยง ${c.risk_count} คน</span>
    </div>`:'';
    
    grid.innerHTML+=`
      <div onclick="selectCourse('${c.id}')" class="bg-white border rounded-xl p-4 cursor-pointer hover:shadow-lg transition-all group relative overflow-hidden">
        <div class="flex items-start justify-between mb-3">
          <div class="w-10 h-10 rounded-lg flex items-center justify-center" style="background:${c.color}20">
            <svg class="w-5 h-5" style="color:${c.color}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 14l9-5-9-5-9 5 9 5zm0 0l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z"/></svg>
          </div>
          <span class="px-2 py-0.5 rounded text-xs border ${programBadge}">${c.program_type}</span>
        </div>
        <h3 class="font-semibold text-sm mb-2 group-hover:text-blue-600 transition-colors">${c.name}</h3>
        <div class="text-xs text-gray-500 space-y-1">
          <p>${SUBJ[c.subject]||c.subject} · ${c.grade} · ปี${c.year} เทอม${c.semester}</p>
          <p>นักเรียน ${c.size} คน</p>
        </div>
        <div class="mt-3 pt-3 border-t">
          <div class="flex flex-wrap gap-1 mb-2">
            ${c.classrooms.map(cls=>`<span class="px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-600">${cls}</span>`).join('')}
          </div>
          <div class="flex items-center justify-between text-xs">
            <div class="flex gap-2">
              <span class="text-gray-500">แผนผ่านตรวจ: ${c.verified}/${c.plans}</span>
              <span class="text-gray-500">ข้อสอบ: ${c.exams}</span>
            </div>
            <svg class="w-4 h-4 text-gray-400 group-hover:text-blue-600 transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
          </div>
          ${riskBadge}
        </div>
      </div>
    `;
  });
}

function selectCourse(id){
  selectedCourse=courses.find(c=>c.id===id);
  selectedClassroom=selectedCourse.classrooms[0];
  // Navigate to workspace page with course ID as parameter
  window.location.href=`workspace.html?course=${id}`;
}

// ═══ VISUAL DATA HIGHLIGHTING ═══════════════════════════════════════════════════
function highlightRelationship(courseId, type, id){
  const courseCard=document.querySelector(`[data-course-id="${courseId}"]`);
  if(!courseCard) return;
  
  // Dim all boxes in the course card
  courseCard.querySelectorAll('.plan-box, .exam-box, .score-box').forEach(box=>{
    box.style.opacity='0.3';
    box.style.transform='scale(0.98)';
  });
  
  if(type==='plan'){
    // Highlight the hovered plan
    const hoveredPlan=courseCard.querySelector(`[data-plan-id="${id}"]`);
    if(hoveredPlan){
      hoveredPlan.style.opacity='1';
      hoveredPlan.style.transform='scale(1.02)';
      hoveredPlan.style.borderColor='#3b82f6';
      hoveredPlan.style.backgroundColor='#eff6ff';
      hoveredPlan.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
    }
    
    // Find and highlight related exams
    const relatedExams=exams.filter(e=>e.planId===id && e.ctxId===courseId);
    relatedExams.forEach(exam=>{
      const examBox=courseCard.querySelector(`[data-exam-id="${exam.id}"]`);
      if(examBox){
        examBox.style.opacity='1';
        examBox.style.transform='scale(1.02)';
        examBox.style.borderColor='#3b82f6';
        examBox.style.backgroundColor='#eff6ff';
        examBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
    
    // Find and highlight related scores (classrooms that have scores for these exams)
    const relatedExamIds=relatedExams.map(e=>e.id);
    const relatedClassrooms=[...new Set(scores.filter(s=>relatedExamIds.includes(s.examId)).map(s=>s.classroom))];
    relatedClassrooms.forEach(cls=>{
      const scoreBox=courseCard.querySelector(`[data-classroom="${cls}"]`);
      if(scoreBox){
        scoreBox.style.opacity='1';
        scoreBox.style.transform='scale(1.02)';
        scoreBox.style.borderColor='#3b82f6';
        scoreBox.style.backgroundColor='#eff6ff';
        scoreBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
  }
}

function clearHighlight(courseId){
  const courseCard=document.querySelector(`[data-course-id="${courseId}"]`);
  if(!courseCard) return;
  
  // Reset all boxes to default state
  courseCard.querySelectorAll('.plan-box, .exam-box, .score-box').forEach(box=>{
    box.style.opacity='1';
    box.style.transform='scale(1)';
    box.style.borderColor='';
    box.style.backgroundColor='';
    box.style.boxShadow='';
  });
}

function createCourse(){
  const name=document.getElementById('nw-name').value;
  if(!name) return alert('กรุณากรอกชื่อวิชาเรียน');
  
  if(classroomTags.length===0) return alert('กรุณาระบุห้องเรียนอย่างน้อย 1 ห้อง');
  
  const newCourse={
    id:'c'+(courses.length+1),
    name,
    subject:document.getElementById('nw-subj').value,
    grade:document.getElementById('nw-gr').value,
    year:document.getElementById('nw-yr').value,
    semester:document.getElementById('nw-sem').value,
    program_type:document.getElementById('nw-program').value,
    classrooms:[...classroomTags],
    size:classroomTags.length*35,
    plans:0,verified:0,exams:0,scores:0,
    color:'#3b82f6'
  };
  courses.push(newCourse);
  classroomTags=[];
  renderClassroomTags();
  document.getElementById('nw-classroom-input').value='';
  closeM('m-new');
  renderCards();
}

// ═══ COURSE WORKSPACE ═══════════════════════════════════════════════════
let currentWorkspaceMode='assessment';
let selectedWorkspacePlans=new Set();
let workspaceExtractionQueue=[]; // Queue of extracted items for right column pipeline

function renderWorkspace(){
  // Initialize workspace with 3-column layout
  selectedWorkspacePlans.clear();
  workspaceExtractionQueue=[];
  setWorkspaceMode('assessment');
}

function setWorkspaceMode(mode){
  currentWorkspaceMode=mode;
  
  // Update mode buttons
  document.getElementById('mode-assessment').className=mode==='assessment'?'flex-1 flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-3 rounded-xl transition-all':'flex-1 flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold px-5 py-3 rounded-xl transition-all';
  document.getElementById('mode-performance').className=mode==='performance'?'flex-1 flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-3 rounded-xl transition-all':'flex-1 flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold px-5 py-3 rounded-xl transition-all';
  
  // Render columns based on mode
  if(mode==='assessment'){
    renderAssessmentWorkspace();
  }else{
    renderPerformanceWorkspace();
  }
}

function renderAssessmentWorkspace(){
  const leftContent=document.getElementById('ws-left-content');
  const centerContent=document.getElementById('ws-center-content');
  const rightContent=document.getElementById('ws-right-content');
  const contextBreadcrumb=document.getElementById('ws-full-context');
  const confirmBtn=document.getElementById('ws-confirm-btn');
  
  // Get academic context for display
  const ctx=academic_contexts.find(ac=>ac.id===selectedCourse.id);
  const contextStr=`${SUBJ[ctx?.subject_area]||ctx?.subject_area||'คณิตศาสตร์'} · ม.${ctx?.grade_level||1} · ${selectedCourse.program_type||'MEP'} · ปี${ctx?.academic_year||'2567'} เทอม${ctx?.semester?.split('/')[0]||'1'}`;
  
  // Left Column: Verified Lesson Plans with full academic context
  const verifiedPlans=lesson_plans.filter(lp=>lp.academic_context_id===selectedCourse.id && lp.processing_status==='completed');
  leftContent.innerHTML=verifiedPlans.map(lp=>`
    <label class="flex items-start gap-3 p-4 bg-white border border-gray-200 rounded-xl cursor-pointer hover:border-blue-300 hover:shadow-md transition-all group" onclick="selectWorkspacePlan('${lp.id}')">
      <input type="checkbox" value="${lp.id}" onchange="toggleWorkspacePlan('${lp.id}')" class="mt-1 w-4 h-4 text-blue-600 rounded focus:ring-blue-500 focus:ring-offset-1"/>
      <div class="flex-1 min-w-0">
        <p class="text-sm font-bold text-gray-900 mb-1">${lp.title}</p>
        <p class="text-xs text-gray-500 mb-2 font-mono">${contextStr}</p>
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700">✓ ยืนยันแล้ว</span>
          <span class="text-xs text-gray-400">${learning_objectives.filter(lo=>lo.lesson_plan_id===lp.id).length} วัตถุประสงค์</span>
        </div>
      </div>
    </label>
  `).join('');
  
  // Center Column: Upload + Inputs + Context Lock Badge
  const selectedPlansHtml=Array.from(selectedWorkspacePlans).map(pid=>{
    const plan=lesson_plans.find(lp=>lp.id===pid);
    return plan?`<span class="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-50 border border-blue-200 rounded-lg text-xs font-medium text-blue-700 shadow-sm">${plan.title}</span>`:'';
  }).join('');
  
  centerContent.innerHTML=`
    <div class="mb-4">
      <label class="text-xs font-semibold text-gray-500 uppercase mb-2 block">ชื่อชุดข้อสอบ</label>
      <input id="ws-exam-name" type="text" placeholder="เช่น แบบทดสอบท้ายบทจำนวนเต็ม" class="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white shadow-sm transition-all"/>
    </div>
    <div class="mb-4">
      <label class="text-xs font-semibold text-gray-500 uppercase mb-2 block">ประเภทการสอบ</label>
      <select id="ws-exam-type" class="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white shadow-sm transition-all">
        <option value="pre_test">Pre-test</option>
        <option value="formative">สอบเก็บคะแนนย่อย (Formative)</option>
        <option value="midterm">สอบกลางภาค (Midterm)</option>
        <option value="final">สอบปลายภาค (Final)</option>
        <option value="post_test">Post-test</option>
      </select>
    </div>
    
    <!-- Context Lock Badge (flashing when selected) -->
    <div id="ws-context-lock-badge" class="mb-4 ${selectedWorkspacePlans.size>0?'block':'hidden'}">
      <div class="flex items-center gap-2 px-4 py-3 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg animate-pulse">
        <span class="text-xs font-semibold text-blue-700">📋 กำลังผูกสัมพันธ์กับแผน:</span>
        <div class="flex flex-wrap gap-1.5">${selectedPlansHtml}</div>
      </div>
    </div>
    
    <div onclick="triggerWorkspaceUpload()" class="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center cursor-pointer hover:border-indigo-400 hover:bg-indigo-50/30 transition-all group">
      <div class="w-14 h-14 bg-gradient-to-br from-indigo-50 to-blue-50 group-hover:from-indigo-100 group-hover:to-blue-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all shadow-sm">
        <svg class="w-7 h-7 text-indigo-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"/></svg>
      </div>
      <p class="font-semibold text-sm text-gray-700">อัปโหลดข้อสอบ PDF</p>
      <p class="text-xs text-gray-400 mt-1">.pdf — สูงสุด 50 MB</p>
    </div>
  `;
  
  // Right Column: Pipeline Board
  renderExtractionPipeline();
  contextBreadcrumb.textContent='';
  confirmBtn.disabled=true;
}

function renderPerformanceWorkspace(){
  const leftContent=document.getElementById('ws-left-content');
  const centerContent=document.getElementById('ws-center-content');
  const rightContent=document.getElementById('ws-right-content');
  const contextBreadcrumb=document.getElementById('ws-full-context');
  const confirmBtn=document.getElementById('ws-confirm-btn');
  
  // Get academic context for display
  const ctx=academic_contexts.find(ac=>ac.id===selectedCourse.id);
  const contextStr=`${SUBJ[ctx?.subject_area]||ctx?.subject_area||'คณิตศาสตร์'} · ม.${ctx?.grade_level||1} · ${selectedCourse.program_type||'MEP'} · ปี${ctx?.academic_year||'2567'} เทอม${ctx?.semester?.split('/')[0]||'1'}`;
  
  // Left Column: Verified Exams with full academic context
  const verifiedExams=assessment_items.filter(ai=>ai.lesson_plan_id && lesson_plans.find(lp=>lp.id===ai.lesson_plan_id)?.academic_context_id===selectedCourse.id);
  leftContent.innerHTML=verifiedExams.map(ai=>`
    <label class="flex items-start gap-3 p-4 bg-white border border-gray-200 rounded-xl cursor-pointer hover:border-emerald-300 hover:shadow-md transition-all group" onclick="selectWorkspaceExam('${ai.id}')">
      <input type="radio" name="ws-exam-select" value="${ai.id}" onchange="selectWorkspaceExam('${ai.id}')" class="mt-1 w-4 h-4 text-emerald-600 rounded focus:ring-emerald-500 focus:ring-offset-1"/>
      <div class="flex-1 min-w-0">
        <p class="text-sm font-bold text-gray-900 mb-1">${ai.title}</p>
        <p class="text-xs text-gray-500 mb-2 font-mono">${contextStr}</p>
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700">✓ ยืนยันแล้ว</span>
          <span class="text-xs text-gray-400">${ai.assessment_type} · ${ai.milestone_type||''}</span>
        </div>
      </div>
    </label>
  `).join('');
  
  // Center Column: Upload + Inputs + Context Lock Badge
  centerContent.innerHTML=`
    <div class="mb-4">
      <label class="text-xs font-semibold text-gray-500 uppercase mb-2 block">ชื่อชุดคะแนน</label>
      <input id="ws-score-name" type="text" placeholder="เช่น คะแนนเก็บรอบที่ 1" class="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white shadow-sm transition-all"/>
    </div>
    <div class="mb-4">
      <label class="text-xs font-semibold text-gray-500 uppercase mb-2 block">เลือกห้องเรียน</label>
      <select id="ws-classroom" class="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white shadow-sm transition-all">
        ${selectedCourse.classrooms.map(c=>`<option value="${c}">${c}</option>`).join('')}
      </select>
    </div>
    
    <!-- Context Lock Badge (flashing when selected) -->
    <div id="ws-context-lock-badge" class="mb-4 hidden">
      <div class="flex items-center gap-2 px-4 py-3 bg-gradient-to-r from-emerald-50 to-green-50 border border-emerald-200 rounded-lg animate-pulse">
        <span class="text-xs font-semibold text-emerald-700">📋 กำลังผูกสัมพันธ์กับข้อสอบ:</span>
        <span id="ws-selected-exam-name" class="text-xs font-medium text-emerald-700"></span>
      </div>
    </div>
    
    <div onclick="triggerWorkspaceUpload()" class="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center cursor-pointer hover:border-emerald-400 hover:bg-emerald-50/30 transition-all group">
      <div class="w-14 h-14 bg-gradient-to-br from-emerald-50 to-green-50 group-hover:from-emerald-100 group-hover:to-green-100 rounded-2xl flex items-center justify-center mx-auto mb-3 transition-all shadow-sm">
        <svg class="w-7 h-7 text-emerald-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"/></svg>
      </div>
      <p class="font-semibold text-sm text-gray-700">อัปโหลดไฟล์คะแนน</p>
      <p class="text-xs text-gray-400 mt-1">.xlsx, .csv — สูงสุด 50 MB</p>
    </div>
  `;
  
  // Right Column: Pipeline Board
  renderExtractionPipeline();
  contextBreadcrumb.textContent='';
  confirmBtn.disabled=true;
}

function toggleWorkspacePlan(planId){
  if(selectedWorkspacePlans.has(planId)){
    selectedWorkspacePlans.delete(planId);
  }else{
    selectedWorkspacePlans.add(planId);
  }
  // Re-render center column to update badge
  if(currentWorkspaceMode==='assessment'){
    renderAssessmentWorkspace();
  }
}

function selectWorkspaceExam(examId){
  // Select exam and update context lock badge
  const exam=assessment_items.find(ai=>ai.id===examId);
  if(exam){
    const contextBreadcrumb=document.getElementById('ws-full-context');
    contextBreadcrumb.textContent=`${selectedCourse.name} · ${exam.title} · ${exam.assessment_type}`;
    
    // Show context lock badge in center column
    const badge=document.getElementById('ws-context-lock-badge');
    const examName=document.getElementById('ws-selected-exam-name');
    if(badge && examName){
      badge.classList.remove('hidden');
      examName.textContent=exam.title;
    }
  }
}

function renderExtractionPipeline(){
  const rightContent=document.getElementById('ws-right-content');
  
  if(workspaceExtractionQueue.length===0){
    rightContent.innerHTML='<p class="text-sm text-gray-500 text-center py-12">อัปโหลดไฟล์เพื่อเริ่ม AI Extraction</p>';
    return;
  }
  
  rightContent.innerHTML=workspaceExtractionQueue.map((item, index)=>`
    <div class="bg-white border border-gray-200 rounded-xl shadow-sm overflow-hidden transition-all hover:shadow-md mb-4" id="pipeline-item-${index}">
      <!-- Card Header with Full Context -->
      <div class="p-4 border-b border-gray-100 bg-gradient-to-r from-gray-50 to-white">
        <p class="text-sm font-bold text-gray-900 mb-1">${item.context}</p>
        <div class="flex items-center justify-between">
          <span class="text-xs text-gray-500">${item.examName} · ${item.examType}</span>
          <span class="px-2 py-0.5 rounded-full text-xs font-medium ${getStatusBadgeClass(item.status)}">${getStatusBadgeText(item.status)}</span>
        </div>
      </div>
      
      <!-- Card Body with Action Buttons -->
      <div class="p-4">
        ${item.status==='pending_logic_check'?`
          <div class="flex items-center gap-3 mb-3">
            <button onclick="expandHITL('${index}')" class="flex-1 bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-600 hover:to-orange-600 text-white text-xs font-semibold py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-all shadow-sm">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/></svg>
              🚀 เริ่มตรวจสอบตรรกะ
            </button>
            <button onclick="deletePipelineItem('${index}')" class="bg-red-50 hover:bg-red-100 text-red-600 text-xs font-semibold py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-all border border-red-200">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
              🗑️ ลบชุดข้อมูล
            </button>
          </div>
        `:item.status==='logic_checking'?`
          <div class="text-center py-4">
            <div class="inline-flex items-center gap-2 px-4 py-2 bg-amber-50 border border-amber-200 rounded-lg">
              <svg class="w-4 h-4 text-amber-500 animate-spin" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
              <span class="text-xs font-medium text-amber-700">กำลังตรวจสอบตรรกะ...</span>
            </div>
          </div>
        `:item.status==='confirmed'?`
          <div class="flex items-center gap-3">
            <button onclick="deletePipelineItem('${index}')" class="flex-1 bg-red-50 hover:bg-red-100 text-red-600 text-xs font-semibold py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-all border border-red-200">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
              🗑️ ลบชุดข้อมูล
            </button>
          </div>
        `:''}
        
        <!-- Inline HITL Expansion Area -->
        <div id="hitl-expand-${index}" class="hidden mt-4 pt-4 border-t border-gray-200">
          <div class="space-y-3">
            <div class="bg-gray-50 rounded-lg p-3">
              <p class="text-xs font-semibold text-gray-700 mb-2">📊 สถิติคะแนนดิบ</p>
              <div class="grid grid-cols-3 gap-2 text-center">
                <div class="bg-white rounded p-2">
                  <p class="text-lg font-bold text-blue-600">87.5</p>
                  <p class="text-xs text-gray-500">Mean</p>
                </div>
                <div class="bg-white rounded p-2">
                  <p class="text-lg font-bold text-purple-600">8.2</p>
                  <p class="text-xs text-gray-500">SD</p>
                </div>
                <div class="bg-white rounded p-2">
                  <p class="text-lg font-bold text-red-600">ข้อ 4</p>
                  <p class="text-xs text-gray-500">ผิดมากสุด</p>
                </div>
              </div>
            </div>
            
            <div class="bg-gray-50 rounded-lg p-3">
              <p class="text-xs font-semibold text-gray-700 mb-2">❓ คำถามรายข้อ</p>
              <div class="space-y-2 max-h-32 overflow-y-auto">
                ${item.questions?.map((q, qi)=>`
                  <div class="bg-white rounded p-2 flex items-center justify-between">
                    <span class="text-xs text-gray-600">ข้อ ${qi+1}: ${q.text?.substring(0,30)||''}...</span>
                    <span class="text-xs font-medium ${q.linkedObjectiveId?'text-green-600':'text-gray-400'}">${q.linkedObjectiveId?'✓ ผูกแล้ว':'-'}</span>
                  </div>
                `).join('')||'<p class="text-xs text-gray-400">ไม่มีข้อมูลคำถาม</p>'}
              </div>
            </div>
            
            <div class="flex gap-2">
              <button onclick="confirmHITL('${index}')" class="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-all">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>
                ยืนยันข้อมูลแล้ว
              </button>
              <button onclick="collapseHITL('${index}')" class="bg-gray-100 hover:bg-gray-200 text-gray-600 text-xs font-semibold py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-all">
                ย่อ
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  `).join('');
}

// Helper functions for HITL pipeline
function getStatusBadgeClass(status){
  switch(status){
    case 'pending_logic_check': return 'bg-gray-100 text-gray-600';
    case 'logic_checking': return 'bg-amber-100 text-amber-700';
    case 'confirmed': return 'bg-emerald-100 text-emerald-700';
    default: return 'bg-gray-100 text-gray-600';
  }
}

function getStatusBadgeText(status){
  switch(status){
    case 'pending_logic_check': return 'รอวิเคราะห์';
    case 'logic_checking': return 'รอตรวจสอบตรรกะ';
    case 'confirmed': return 'ยืนยันข้อมูลแล้ว';
    default: return 'รอวิเคราะห์';
  }
}

function expandHITL(index){
  const expandArea=document.getElementById(`hitl-expand-${index}`);
  if(expandArea){
    expandArea.classList.remove('hidden');
    workspaceExtractionQueue[index].status='logic_checking';
    renderExtractionPipeline();
  }
}

function collapseHITL(index){
  const expandArea=document.getElementById(`hitl-expand-${index}`);
  if(expandArea){
    expandArea.classList.add('hidden');
    workspaceExtractionQueue[index].status='pending_logic_check';
    renderExtractionPipeline();
  }
}

function confirmHITL(index){
  workspaceExtractionQueue[index].status='confirmed';
  renderExtractionPipeline();
}

function deletePipelineItem(index){
  workspaceExtractionQueue.splice(index, 1);
  renderExtractionPipeline();
}

function triggerWorkspaceUpload(){
  // Simulate file upload and add to extraction queue
  const ctx=academic_contexts.find(ac=>ac.id===selectedCourse.id);
  const contextStr=`${SUBJ[ctx?.subject_area]||'คณิตศาสตร์'} · ม.${ctx?.grade_level||1} · ${selectedCourse.program_type||'MEP'} · ปี${ctx?.academic_year||'2567'} เทอม${ctx?.semester?.split('/')[0]||'1'}`;
  
  const newItem={
    context:contextStr,
    examName:document.getElementById('ws-exam-name')?.value||'ข้อสอบใหม่',
    examType:document.getElementById('ws-exam-type')?.value||'formative',
    status:'pending_logic_check',
    questions:assessment_items[0]?.questions||[]
  };
  
  workspaceExtractionQueue.push(newItem);
  renderExtractionPipeline();
}

function triggerWorkspaceUpload(){
  // Simulate file upload and trigger AI extraction
  if(currentWorkspaceMode==='assessment'){
    simulateAssessmentExtraction();
  }else{
    simulatePerformanceExtraction();
  }
}

// ═══ AI INDIVIDUAL DIAGNOSTICS HUB ═════════════════════════════════════════════════
let expandedStudentId=null;

function renderStudentDiagnostics(){
  const list=document.getElementById('student-diagnostics-list');
  if(!list) return;
  
  // Generate mock student data from student_performances
  const students=student_performances.map(sp=>({
    id:sp.student_id,
    anonymizedId:'STD-'+sp.student_id.replace('std',''),
    score:sp.score,
    maxScore:sp.max_score,
    percentage:sp.percentage,
    performanceLevel:sp.performance_level,
    strengths:sp.strengths,
    weaknesses:sp.weaknesses,
    improvementSuggestions:sp.improvement_suggestions,
    teacherNote:sp.teacher_comments||''
  }));
  
  list.innerHTML=students.map(student=>{
    const groupBadge=getStudentGroupBadge(student.performanceLevel);
    const isExpanded=expandedStudentId===student.id;
    
    return `
      <div class="border border-gray-200 rounded-xl overflow-hidden transition-all">
        <!-- Student Row (Clickable) -->
        <div onclick="toggleStudentAccordion('${student.id}')" class="flex items-center justify-between p-3 bg-white hover:bg-gray-50 cursor-pointer transition-colors">
          <div class="flex items-center gap-3">
            <span class="font-mono text-xs font-medium text-gray-600">${student.anonymizedId}</span>
            <span class="text-sm font-semibold text-gray-900">${student.percentage}%</span>
            <span class="px-2 py-0.5 rounded text-xs font-medium ${groupBadge.className}">${groupBadge.text}</span>
          </div>
          <svg class="w-4 h-4 text-gray-400 transition-transform ${isExpanded?'rotate-180':''}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>
        </div>
        
        <!-- Accordion Content (Hidden by default) -->
        <div class="${isExpanded?'block':'hidden'} border-t border-gray-200 bg-gray-50 p-4">
          <div class="space-y-4">
            <!-- Strengths -->
            <div>
              <p class="text-xs font-semibold text-emerald-700 mb-2">✨ จุดเด่นด้านการเรียน</p>
              <div class="flex flex-wrap gap-1">
                ${student.strengths.map(s=>`<span class="px-2 py-1 bg-emerald-100 text-emerald-700 rounded text-xs">${s}</span>`).join('')}
              </div>
            </div>
            
            <!-- Weaknesses by Bloom's Taxonomy -->
            <div>
              <p class="text-xs font-semibold text-amber-700 mb-2">⚠️ จุดบกพร่องตามระดับตัวชี้วัด Bloom's Taxonomy</p>
              <div class="flex flex-wrap gap-1">
                ${student.weaknesses.map(w=>`<span class="px-2 py-1 bg-amber-100 text-amber-700 rounded text-xs">${w}</span>`).join('')}
              </div>
            </div>
            
            <!-- Qualitative AI Insight (4-block) -->
            ${renderQualitativeInsight(student.id)}

            <!-- Teacher's Note (Inline Editable) -->
            <div>
              <p class="text-xs font-semibold text-purple-700 mb-2">✍️ บันทึกความเห็นและคำแนะนำเพิ่มเติมของครู (Teacher's Note)</p>
              <textarea id="teacher-note-${student.id}" class="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-400 focus:border-purple-400 bg-white" rows="3" placeholder="เขียนบันทึกเพิ่มเติม...">${student.teacherNote}</textarea>
            </div>
            
            <!-- Action Buttons -->
            <div class="flex gap-2">
              <button onclick="saveTeacherNote('${student.id}')" class="flex-1 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white text-xs font-semibold py-2 px-4 rounded-lg flex items-center justify-center gap-2 transition-all">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>
                💾 บันทึกการแก้ไข
              </button>
              <button onclick="exportStudentReport('${student.id}')" class="flex-1 bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold py-2 px-4 rounded-lg flex items-center justify-center gap-2 transition-all">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
                📄 ออกรายงานเดี่ยว (PDF)
              </button>
            </div>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

function getStudentGroupBadge(performanceLevel){
  switch(performanceLevel){
    case 'excellent': return {className:'bg-emerald-100 text-emerald-700',text:'เรียนดี'};
    case 'good': return {className:'bg-blue-100 text-blue-700',text:'ปานกลาง'};
    case 'satisfactory': return {className:'bg-amber-100 text-amber-700',text:'ต้องช่วยเหลือเร่งด่วน'};
    default: return {className:'bg-red-100 text-red-700',text:'ต้องช่วยเหลือเร่งด่วน'};
  }
}

function toggleStudentAccordion(studentId){
  if(expandedStudentId===studentId){
    expandedStudentId=null;
  }else{
    expandedStudentId=studentId;
  }
  renderStudentDiagnostics();
}

function saveTeacherNote(studentId){
  const textarea=document.getElementById(`teacher-note-${studentId}`);
  if(textarea){
    const student=student_performances.find(sp=>sp.student_id===studentId);
    if(student){
      student.teacher_comments=textarea.value;
      alert('บันทึกความเห็นของครูเรียบร้อยแล้ว');
    }
  }
}

function exportStudentReport(studentId){
  alert(`จำลองการออกรายงาน PDF สำหรับนักเรียน ${studentId}`);
}

// Initialize student diagnostics when analytics page loads
document.addEventListener('DOMContentLoaded',()=>{
  setTimeout(()=>{
    renderStudentDiagnostics();
  },200);
});

function simulateAssessmentExtraction(){
  const examName=document.getElementById('ws-exam-name').value||'ข้อสอบใหม่';
  const examType=document.getElementById('ws-exam-type').value;
  const classroom=document.getElementById('ws-classroom').value;
  
  // Add to pipeline queue
  const newItem={
    context: `${selectedCourse.subject || 'คณิตศาสตร์'} · ${selectedCourse.grade || 'ม.1'} · ${selectedCourse.program || 'MEP'} · ปี${selectedCourse.year || '2567'} เทอม${selectedCourse.semester || '1'} | ${Array.from(selectedWorkspacePlans).map(pid=>plans.find(p=>p.id===pid)?.title||'').join(', ')}`,
    examName: examName,
    examType: examType,
    classroom: classroom,
    status: 'pending_logic_check',
    questions: [
      {question: 'โจทย์ข้อที่ 1 ที่ AI สกัดได้', options: ['ตัวเลือกที่ 1', 'ตัวเลือกที่ 2']},
      {question: 'โจทย์ข้อที่ 2 ที่ AI สกัดได้', options: ['ตัวเลือกที่ 1', 'ตัวเลือกที่ 2']},
      {question: 'โจทย์ข้อที่ 3 ที่ AI สกัดได้', options: ['ตัวเลือกที่ 1', 'ตัวเลือกที่ 2']}
    ]
  };
  
  workspaceExtractionQueue.push(newItem);
  renderExtractionPipeline();
  
  // Update confirm button
  document.getElementById('ws-confirm-btn').disabled=false;
}

function simulatePerformanceExtraction(){
  const scoreName=document.getElementById('ws-score-name').value||'คะแนนใหม่';
  const classroom=document.getElementById('ws-classroom').value;
  
  // Add to pipeline queue
  const newItem={
    context: `${selectedCourse.subject || 'คณิตศาสตร์'} · ${selectedCourse.grade || 'ม.1'} · ${selectedCourse.program || 'MEP'} · ปี${selectedCourse.year || '2567'} เทอม${selectedCourse.semester || '1'}`,
    examName: scoreName,
    examType: 'score_set',
    classroom: classroom,
    status: 'pending_logic_check',
    scores: [
      {id: 'STD-001', score: 85},
      {id: 'STD-002', score: 82},
      {id: 'STD-003', score: 79},
      {id: 'STD-004', score: 76}
    ]
  };
  
  workspaceExtractionQueue.push(newItem);
  renderExtractionPipeline();
}

// ═══ EXECUTIVE DASHBOARD FUNCTIONS ═══════════════════════════════════════════════════
function applyExecutiveFilters(){
  // Get filter values
  const years=Array.from(document.querySelectorAll('.exec-filter-year:checked')).map(cb=>cb.value);
  const terms=Array.from(document.querySelectorAll('.exec-filter-term:checked')).map(cb=>cb.value);
  const subject=document.getElementById('exec-filter-subject').value;
  const grades=Array.from(document.querySelectorAll('.exec-filter-grade:checked')).map(cb=>cb.value);
  
  executiveFilters={years,terms,subjects:subject,grades};
  
  // Re-render executive dashboard
  renderExecutiveDashboard();
}

function renderExecutiveDashboard(){
  renderRedZoneAlert();
  renderHeatmapTable();
  renderExecutiveCharts();
  updateExecutiveStats();
}

function renderRedZoneAlert(){
  const container=document.getElementById('exec-redzone-content');
  if(!container) return;
  
  const redZoneStudents=executiveData.redZoneStudents;
  
  container.innerHTML=`
    <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
      ${redZoneStudents.map(student=>`
        <div class="bg-white border border-red-200 rounded-lg p-3">
          <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
              <span class="font-mono text-xs font-medium text-gray-600">${student.classroom}</span>
              <span class="text-sm font-semibold text-gray-900">${student.name}</span>
            </div>
            <span class="px-2 py-0.5 rounded text-xs font-medium bg-red-100 text-red-700">${student.avg.toFixed(1)}%</span>
          </div>
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <span>${SUBJ[student.subject]||student.subject}</span>
            <span>•</span>
            <span>3 ครั้งล่าสุด: ${student.scores.join(', ')}%</span>
          </div>
        </div>
      `).join('')}
    </div>
  `;
}

function getHeatmapColor(score){
  if(score>=80) return 'bg-emerald-100 text-emerald-800';
  if(score>=60) return 'bg-blue-100 text-blue-800';
  if(score>=40) return 'bg-amber-100 text-amber-800';
  return 'bg-red-100 text-red-800';
}

function renderHeatmapTable(){
  const tbody=document.getElementById('exec-heatmap-table');
  if(!tbody) return;
  
  tbody.innerHTML=executiveData.heatmapData.map(row=>`
    <tr>
      <td class="py-2 px-4 font-medium text-gray-900">${row.classroom}</td>
      <td class="py-2 px-4 text-center font-semibold ${getHeatmapColor(row.math)}">${row.math}%</td>
      <td class="py-2 px-4 text-center font-semibold ${getHeatmapColor(row.science)}">${row.science}%</td>
      <td class="py-2 px-4 text-center font-semibold ${getHeatmapColor(row.thai)}">${row.thai}%</td>
      <td class="py-2 px-4 text-center font-semibold ${getHeatmapColor(row.social)}">${row.social}%</td>
    </tr>
  `).join('');
}

const _execCharts={};
function renderExecutiveCharts(){
  // Destroy previous instances to prevent resize loop on re-render
  ['exec-line-chart','exec-bar-chart','exec-pie-chart','exec-submission-chart'].forEach(id=>{
    if(_execCharts[id]){_execCharts[id].destroy();delete _execCharts[id];}
  });

  // Line Chart - Yearly Trends
  const lineCtx=document.getElementById('exec-line-chart');
  if(lineCtx){
    _execCharts['exec-line-chart']=new Chart(lineCtx,{
      type:'line',
      data:{
        labels:executiveData.yearlyTrends.map(t=>t.year),
        datasets:[
          {
            label:'คะแนนเฉลี่ย',
            data:executiveData.yearlyTrends.map(t=>t.avgScore),
            borderColor:'#8b5cf6',
            backgroundColor:'rgba(139,92,246,0.1)',
            tension:0.4,
            fill:true
          }
        ]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{display:false}},
        scales:{y:{beginAtZero:false,min:70,max:100}}
      }
    });
  }
  
  // Bar Chart - Subject Averages
  const barCtx=document.getElementById('exec-bar-chart');
  if(barCtx){
    _execCharts['exec-bar-chart']=new Chart(barCtx,{
      type:'bar',
      data:{
        labels:['คณิตศาสตร์','วิทยาศาสตร์','ภาษาไทย','สังคมศึกษา'],
        datasets:[{
          label:'คะแนนเฉลี่ย',
          data:[89,87,86,88],
          backgroundColor:['#3b82f6','#10b981','#f59e0b','#8b5cf6']
        }]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{display:false}},
        scales:{y:{beginAtZero:false,min:70,max:100}}
      }
    });
  }
  
  // Pie Chart - Subject Distribution
  const pieCtx=document.getElementById('exec-pie-chart');
  if(pieCtx){
    _execCharts['exec-pie-chart']=new Chart(pieCtx,{
      type:'doughnut',
      data:{
        labels:executiveData.subjectDistribution.map(s=>SUBJ[s.subject]||s.subject),
        datasets:[{
          data:executiveData.subjectDistribution.map(s=>s.percentage),
          backgroundColor:['#3b82f6','#10b981','#f59e0b','#8b5cf6','#ef4444','#ec4899']
        }]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{position:'bottom'}}
      }
    });
  }
  
  // Submission Chart - Teacher Submission Rate
  const submissionCtx=document.getElementById('exec-submission-chart');
  if(submissionCtx){
    _execCharts['exec-submission-chart']=new Chart(submissionCtx,{
      type:'bar',
      data:{
        labels:executiveData.teachers.map(t=>t.name),
        datasets:[
          {
            label:'ส่งแล้ว',
            data:executiveData.teachers.map(t=>t.submitted),
            backgroundColor:'#10b981'
          },
          {
            label:'รอส่ง',
            data:executiveData.teachers.map(t=>t.pending),
            backgroundColor:'#f59e0b'
          }
        ]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{position:'bottom'}},
        scales:{x:{stacked:true},y:{stacked:true}}
      }
    });
  }
}

function updateExecutiveStats(){
  document.getElementById('exec-stat-schools').textContent=executiveData.schools.length;
  document.getElementById('exec-stat-teachers').textContent=executiveData.teachers.length;
  document.getElementById('exec-stat-students').textContent=executiveData.schools[0].students;
  document.getElementById('exec-stat-courses').textContent=courses.length;
  document.getElementById('exec-stat-redzone').textContent=executiveData.redZoneStudents.length;
}

// Initialize executive dashboard when page loads
document.addEventListener('DOMContentLoaded',()=>{
  setTimeout(()=>{
    renderExecutiveDashboard();
  },300);
});

// ═══ INLINE LIVE EDITING FUNCTIONS ═════════════════════════════════════════════════
let inlineEditPanelExpanded=false;
let selectedInlineStudentId=null;

// ═══ ANALYTICS PERSPECTIVE TABS STATE ═════════════════════════════════════════════════
let currentAnalyticsPerspective='classroom';
let analyticsFilters={
  years:['2567'],
  terms:['1'],
  subjects:'all',
  classrooms:['ม.1/1','ม.1/2'],
  grades:['ม.1']
};
let analyticsSelectedStudentId=null;
let aiSummaryEditing=false;
let aiGradeEditing=false;
let aiTrendEditing=false;

function toggleInlineEditPanel(){
  const panel=document.getElementById('inline-edit-panel');
  const toggleBtn=document.getElementById('inline-edit-toggle');
  
  if(inlineEditPanelExpanded){
    panel.classList.add('hidden');
    toggleBtn.innerHTML='<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg> ขยาย';
  inlineEditPanelExpanded=false;
  }else{
    panel.classList.remove('hidden');
    toggleBtn.innerHTML='<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7"/></svg> ย่อ';
    inlineEditPanelExpanded=true;
    renderInlineStudentList();
  }
}

function renderInlineStudentList(){
  const container=document.getElementById('inline-student-list');
  if(!container) return;
  
  // Get students from current course
  const students=student_performances.map(sp=>({
    id:sp.student_id,
    anonymizedId:'STD-'+sp.student_id.replace('std',''),
    score:sp.percentage,
    performanceLevel:sp.performance_level
  }));
  
  container.innerHTML=students.map(student=>`
    <div onclick="selectInlineStudent('${student.id}')" class="flex items-center justify-between p-2 bg-white border rounded-lg cursor-pointer hover:border-purple-300 hover:shadow-sm transition-all ${selectedInlineStudentId===student.id?'border-purple-500 bg-purple-50':''}">
      <div class="flex items-center gap-2">
        <span class="font-mono text-xs font-medium text-gray-600">${student.anonymizedId}</span>
        <span class="text-sm font-semibold text-gray-900">${student.score}%</span>
      </div>
      <span class="px-2 py-0.5 rounded text-xs font-medium ${getStudentGroupBadge(student.performanceLevel).className}">${getStudentGroupBadge(student.performanceLevel).text}</span>
    </div>
  `).join('');
}

function selectInlineStudent(studentId){
  selectedInlineStudentId=studentId;
  renderInlineStudentList();
  renderInlineEditForm();
}

function renderInlineEditForm(){
  const container=document.getElementById('inline-edit-form');
  if(!container || !selectedInlineStudentId) return;
  
  const student=student_performances.find(sp=>sp.student_id===selectedInlineStudentId);
  if(!student) return;
  
  container.innerHTML=`
    <div class="space-y-3">
      <div>
        <label class="text-xs font-medium text-gray-600 mb-1 block">คะแนน (%)</label>
        <input type="number" id="inline-score" value="${student.percentage}" class="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-400" min="0" max="100"/>
      </div>
      <div>
        <label class="text-xs font-medium text-gray-600 mb-1 block">ระดับผลสัมฤทธิ์</label>
        <select id="inline-performance" class="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-400">
          <option value="excellent" ${student.performance_level==='excellent'?'selected':''}>ดีเยี่ยม</option>
          <option value="good" ${student.performance_level==='good'?'selected':''}>ดี</option>
          <option value="satisfactory" ${student.performance_level==='satisfactory'?'selected':''}>พอใช้</option>
          <option value="needs_improvement" ${student.performance_level==='needs_improvement'?'selected':''}>ต้องปรับปรุง</option>
          <option value="unsatisfactory" ${student.performance_level==='unsatisfactory'?'selected':''}>ไม่ผ่าน</option>
        </select>
      </div>
      <div>
        <label class="text-xs font-medium text-gray-600 mb-1 block">ความเห็นครู</label>
        <textarea id="inline-comments" class="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-purple-400" rows="3" placeholder="เขียนความเห็นเพิ่มเติม...">${student.teacher_comments||''}</textarea>
      </div>
      <div class="flex gap-2">
        <button onclick="saveInlineEdit()" class="flex-1 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white text-xs font-semibold py-2 px-4 rounded-lg flex items-center justify-center gap-2 transition-all">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>
          บันทึก
        </button>
        <button onclick="exportInlineReport()" class="flex-1 bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold py-2 px-4 rounded-lg flex items-center justify-center gap-2 transition-all">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
          ออกรายงาน
        </button>
      </div>
    </div>
  `;
}

function saveInlineEdit(){
  const score=document.getElementById('inline-score').value;
  const performance=document.getElementById('inline-performance').value;
  const comments=document.getElementById('inline-comments').value;
  
  const student=student_performances.find(sp=>sp.student_id===selectedInlineStudentId);
  if(student){
    student.percentage=parseFloat(score);
    student.performance_level=performance;
    student.teacher_comments=comments;
    
    alert('บันทึกข้อมูลเรียบร้อยแล้ว');
    renderInlineStudentList();
  }
}

function exportInlineReport(){
  alert(`จำลองการออกรายงาน PDF สำหรับนักเรียน ${selectedInlineStudentId}`);
}

// ═══ ANALYTICS PERSPECTIVE TABS FUNCTIONS ═════════════════════════════════════════════════
function setAnalyticsPerspective(perspective){
  currentAnalyticsPerspective=perspective;
  
  // Update tab buttons
  document.getElementById('persp-classroom').className=perspective==='classroom'?'flex-1 flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-4 py-2.5 rounded-xl transition-all':'flex-1 flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold px-4 py-2.5 rounded-xl transition-all';
  document.getElementById('persp-grade').className=perspective==='grade'?'flex-1 flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-4 py-2.5 rounded-xl transition-all':'flex-1 flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold px-4 py-2.5 rounded-xl transition-all';
  document.getElementById('persp-trend').className=perspective==='trend'?'flex-1 flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-4 py-2.5 rounded-xl transition-all':'flex-1 flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold px-4 py-2.5 rounded-xl transition-all';
  
  // Hide all tabs
  document.querySelectorAll('.analytics-tab').forEach(tab=>tab.classList.add('hidden'));
  
  // Show selected tab
  document.getElementById(`analytics-tab-${perspective}`).classList.remove('hidden');
  
  // Adjust filters based on perspective
  adjustFiltersForPerspective(perspective);
  
  // Render content for selected tab
  renderAnalyticsContent(perspective);
}

function adjustFiltersForPerspective(perspective){
  if(perspective==='classroom'){
    // Show classroom filter, hide grade filter
    // Keep current filter state
  }else if(perspective==='grade'){
    // Lock to grade filter, auto-select all classrooms in that grade
    analyticsFilters.classrooms=['ม.1/1','ม.1/2','ม.1/3'];
    // Update classroom checkboxes
    document.querySelectorAll('.analytics-filter-classroom').forEach(cb=>{
      cb.checked=analyticsFilters.classrooms.includes(cb.value);
    });
  }else if(perspective==='trend'){
    // Enable year and subject multi-select
    // Keep current filter state
  }
}

function renderAnalyticsContent(perspective){
  if(perspective==='classroom'){
    renderClassroomTab();
  }else if(perspective==='grade'){
    renderGradeTab();
  }else if(perspective==='trend'){
    renderTrendTab();
  }
}

function renderClassroomTab(){
  // Render classroom charts
  renderClassroomCharts();
  // Render student list
  renderAnalyticsStudentList();
}

const _analyticsCharts={};
function renderClassroomCharts(){
  if(_analyticsCharts.classroomLine){_analyticsCharts.classroomLine.destroy();}
  if(_analyticsCharts.classroomBar){_analyticsCharts.classroomBar.destroy();}
  // Line chart - classroom average over time
  const lineCtx=document.getElementById('classroom-line-chart');
  if(lineCtx){
    _analyticsCharts.classroomLine=new Chart(lineCtx,{
      type:'line',
      data:{
        labels:['ทดสอบ 1','ทดสอบ 2','ทดสอบ 3','ทดสอบ 4','ทดสอบ 5'],
        datasets:[{
          label:'คะแนนเฉลี่ย',
          data:[82,85,87,86,88],
          borderColor:'#3b82f6',
          backgroundColor:'rgba(59,130,246,0.1)',
          tension:0.4,
          fill:true
        }]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{display:false}},
        scales:{y:{beginAtZero:false,min:70,max:100}}
      }
    });
  }
  
  // Bar chart - score distribution
  const barCtx=document.getElementById('classroom-bar-chart');
  if(barCtx){
    _analyticsCharts.classroomBar=new Chart(barCtx,{
      type:'bar',
      data:{
        labels:['ดีเยี่ยม','ดี','พอใช้','ต้องปรับปรุง'],
        datasets:[{
          label:'จำนวนนักเรียน',
          data:[12,8,3,2],
          backgroundColor:['#10b981','#3b82f6','#f59e0b','#ef4444']
        }]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{display:false}},
        scales:{y:{beginAtZero:true}}
      }
    });
  }
}

function renderAnalyticsStudentList(){
  const container=document.getElementById('analytics-student-list');
  if(!container) return;
  
  const students=student_performances.map(sp=>({
    id:sp.student_id,
    anonymizedId:'STD-'+sp.student_id.replace('std',''),
    score:sp.percentage,
    performanceLevel:sp.performance_level
  }));
  
  container.innerHTML=students.map(student=>`
    <div class="flex items-center justify-between p-2 bg-white border rounded-lg hover:border-blue-300 hover:shadow-sm transition-all ${analyticsSelectedStudentId===student.id?'border-blue-500 bg-blue-50':''}">
      <div onclick="selectAnalyticsStudent('${student.id}')" class="flex items-center gap-2 cursor-pointer flex-1">
        <span class="font-mono text-xs font-medium text-gray-600">${student.anonymizedId}</span>
        <span class="text-sm font-semibold text-gray-900">${student.score}%</span>
      </div>
      <div class="flex items-center gap-2">
        <span class="px-2 py-0.5 rounded text-xs font-medium ${getStudentGroupBadge(student.performanceLevel).className}">${getStudentGroupBadge(student.performanceLevel).text}</span>
        <button onclick="switchToSROReport('${student.id}')" class="text-xs bg-purple-100 hover:bg-purple-200 text-purple-700 px-2 py-1 rounded flex items-center gap-1 transition-all" title="ส่องรายงาน AI">
          <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"/></svg>
          ส่อง AI
        </button>
      </div>
    </div>
  `).join('');
}

function selectAnalyticsStudent(studentId){
  analyticsSelectedStudentId=studentId;
  renderAnalyticsStudentList();
  renderAnalyticsInlineEditForm();
}

function renderAnalyticsInlineEditForm(){
  const container=document.getElementById('analytics-individual-stats');
  if(!container || !analyticsSelectedStudentId) return;
  
  const student=student_performances.find(sp=>sp.student_id===analyticsSelectedStudentId);
  if(!student) return;
  
  const anonymizedId='STD-'+student.student_id.replace('std','');
  
  container.innerHTML=`
    <div class="space-y-4">
      <div class="bg-white rounded-lg p-3 border">
        <p class="text-xs font-semibold text-gray-700 mb-2">รหัสนักเรียน: ${anonymizedId}</p>
        <div class="grid grid-cols-2 gap-2 text-xs">
          <div class="bg-gray-50 rounded p-2">
            <span class="text-gray-500">คะแนนเฉลี่ย</span>
            <p class="font-bold text-gray-900">${student.percentage}%</p>
          </div>
          <div class="bg-gray-50 rounded p-2">
            <span class="text-gray-500">ระดับ</span>
            <p class="font-bold ${getStudentGroupBadge(student.performance_level).className.replace('bg-', 'text-')}">${getStudentGroupBadge(student.performance_level).text}</p>
          </div>
        </div>
      </div>
      
      <div class="bg-white rounded-lg p-3 border">
        <p class="text-xs font-semibold text-gray-700 mb-2">คะแนนรายข้อ (Raw Scores)</p>
        <div class="space-y-1 text-xs">
          <div class="flex justify-between py-1 border-b">
            <span class="text-gray-600">ข้อ 1: จำนวนเต็ม</span>
            <span class="font-medium">8/10</span>
          </div>
          <div class="flex justify-between py-1 border-b">
            <span class="text-gray-600">ข้อ 2: เศษส่วน</span>
            <span class="font-medium">7/10</span>
          </div>
          <div class="flex justify-between py-1 border-b">
            <span class="text-gray-600">ข้อ 3: การบวกลบ</span>
            <span class="font-medium">9/10</span>
          </div>
          <div class="flex justify-between py-1">
            <span class="text-gray-600">ข้อ 4: สมการ</span>
            <span class="font-medium">6/10</span>
          </div>
        </div>
      </div>
      
      <div class="bg-white rounded-lg p-3 border">
        <p class="text-xs font-semibold text-gray-700 mb-2">ระดับเกณฑ์ Rubrics</p>
        <div style="position:relative;height:120px;">
          <canvas id="individual-radar-chart"></canvas>
        </div>
      </div>
    </div>
  `;
  
  // Render radar chart
  setTimeout(() => renderIndividualRadarChart(), 100);
}

function renderIndividualRadarChart(){
  const ctx=document.getElementById('individual-radar-chart');
  if(!ctx) return;
  
  new Chart(ctx, {
    type:'radar',
    data:{
      labels:['ความเข้าใจ','การคิดวิเคราะห์','การประยุกต์','การสื่อสาร'],
      datasets:[{
        label:'คะแนน',
        data:[85,70,75,80],
        backgroundColor:'rgba(147,51,234,0.2)',
        borderColor:'rgb(147,51,234)',
        pointBackgroundColor:'rgb(147,51,234)',
        pointBorderColor:'#fff',
        pointHoverBackgroundColor:'#fff',
        pointHoverBorderColor:'rgb(147,51,234)'
      }]
    },
    options:{
      responsive:true,
      maintainAspectRatio:false,
      scales:{
        r:{
          beginAtZero:true,
          max:100,
          ticks:{stepSize:20}
        }
      },
      plugins:{
        legend:{display:false}
      }
    }
  });
}

function renderGradeTab(){
  if(_analyticsCharts.gradeComparison){_analyticsCharts.gradeComparison.destroy();}
  // Render grade comparison chart
  const ctx=document.getElementById('grade-comparison-chart');
  if(ctx){
    _analyticsCharts.gradeComparison=new Chart(ctx,{
      type:'bar',
      data:{
        labels:['ม.1/1','ม.1/2','ม.1/3'],
        datasets:[
          {
            label:'ค่าเฉลี่ย',
            data:[87.5,85.2,82.8],
            backgroundColor:'#3b82f6'
          },
          {
            label:'SD',
            data:[8.2,10.5,12.3],
            backgroundColor:'#f59e0b'
          }
        ]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{position:'bottom'}},
        scales:{y:{beginAtZero:false,min:70,max:100}}
      }
    });
  }
}

function renderTrendTab(){
  if(_analyticsCharts.trendLine){_analyticsCharts.trendLine.destroy();}
  // Render trend line chart
  const ctx=document.getElementById('trend-line-chart');
  if(ctx){
    _analyticsCharts.trendLine=new Chart(ctx,{
      type:'line',
      data:{
        labels:['2565','2566','2567'],
        datasets:[
          {
            label:'คณิตศาสตร์',
            data:[82,86,89],
            borderColor:'#3b82f6',
            backgroundColor:'rgba(59,130,246,0.1)',
            tension:0.4
          },
          {
            label:'วิทยาศาสตร์',
            data:[80,84,87],
            borderColor:'#10b981',
            backgroundColor:'rgba(16,185,129,0.1)',
            tension:0.4
          },
          {
            label:'ภาษาไทย',
            data:[75,79,86],
            borderColor:'#f59e0b',
            backgroundColor:'rgba(245,158,11,0.1)',
            tension:0.4
          }
        ]
      },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        plugins:{legend:{position:'bottom'}},
        scales:{y:{beginAtZero:false,min:70,max:100}}
      }
    });
  }
}

// AI Edit toggle functions
function toggleAISummaryEdit(){
  aiSummaryEditing=!aiSummaryEditing;
  const display=document.getElementById('ai-classroom-summary-display');
  const edit=document.getElementById('ai-classroom-summary-edit');
  
  if(aiSummaryEditing){
    display.classList.add('hidden');
    edit.classList.remove('hidden');
  }else{
    display.classList.remove('hidden');
    edit.classList.add('hidden');
    // Update display with edited content
    display.textContent=edit.value;
  }
}

function toggleAIGradeEdit(){
  aiGradeEditing=!aiGradeEditing;
  const display=document.getElementById('ai-grade-analysis-display');
  const edit=document.getElementById('ai-grade-analysis-edit');
  
  if(aiGradeEditing){
    display.classList.add('hidden');
    edit.classList.remove('hidden');
  }else{
    display.classList.remove('hidden');
    edit.classList.add('hidden');
    display.textContent=edit.value;
  }
}

function toggleAITrendEdit(){
  aiTrendEditing=!aiTrendEditing;
  const display=document.getElementById('ai-trend-insight-display');
  const edit=document.getElementById('ai-trend-insight-edit');
  
  if(aiTrendEditing){
    display.classList.add('hidden');
    edit.classList.remove('hidden');
  }else{
    display.classList.remove('hidden');
    edit.classList.add('hidden');
    // Parse edited content and update display blocks
    const lines=edit.value.split('\n\n');
    display.innerHTML=lines.map(line=>`
      <div class="bg-white border border-purple-200 rounded-lg p-3">
        <p class="text-sm text-gray-700">${line}</p>
      </div>
    `).join('');
  }
}

// Initialize analytics dashboard when page loads
document.addEventListener('DOMContentLoaded',()=>{
  setTimeout(()=>{
    setAnalyticsPerspective('classroom');
  },400);
});

function startHITLCheck(index){
  const hitlArea=document.getElementById(`hitl-area-${index}`);
  hitlArea.classList.remove('hidden');
  hitlArea.classList.add('block');
}

function confirmHITLCheck(index){
  workspaceExtractionQueue[index].status='verified';
  renderExtractionPipeline();
}

function deletePipelineItem(index){
  workspaceExtractionQueue.splice(index, 1);
  renderExtractionPipeline();
  if(workspaceExtractionQueue.length===0){
    document.getElementById('ws-confirm-btn').disabled=true;
  }
}

function confirmWorkspaceData(){
  if(currentWorkspaceMode==='assessment'){
    alert('บันทึกข้อสอบเรียบร้อยแล้ว');
  }else{
    alert('นำเข้าคะแนนเรียบร้อยแล้ว');
  }
}

function closeDashboardPopup(event){
  if(event && event.target!==event.currentTarget) return;
  document.getElementById('dashboard-overview').classList.add('hidden');
}

function goToTabView(){
  closeDashboardPopup();
  document.getElementById('tab-navigation').classList.remove('hidden');
  document.getElementById('tab-content-container').classList.remove('hidden');
  switchTab('plans');
}

function renderDashboard(){
  const plansContainer=document.getElementById('dashboard-plans');
  const examsContainer=document.getElementById('dashboard-exams');
  const scoresContainer=document.getElementById('dashboard-scores');
  
  // Render Plans
  plansContainer.innerHTML='';
  plans.filter(p=>p.ctxId===selectedCourse.id).forEach(p=>{
    plansContainer.innerHTML+=`
      <div class="dashboard-plan-box border border-gray-200 rounded-lg p-3 cursor-pointer transition-all duration-200 hover:border-blue-300 hover:bg-blue-50/50"
           data-plan-id="${p.id}"
           onmouseenter="highlightDashboardRelationship('plan','${p.id}')"
           onmouseleave="clearDashboardHighlight()">
        <div class="flex items-center justify-between mb-1">
          <p class="text-sm font-medium text-gray-700 truncate">${p.title}</p>
          <span class="px-2 py-0.5 rounded text-xs font-semibold ${p.status==='verified'?'bg-emerald-100 text-emerald-700':'bg-amber-100 text-amber-700'}">${p.status==='verified'?'✓':'รอ'}</span>
        </div>
        <p class="text-xs text-gray-400">${p.objectivesList.length} วัตถุประสงค์</p>
      </div>
    `;
  });
  
  // Render Exams
  examsContainer.innerHTML='';
  exams.filter(e=>e.ctxId===selectedCourse.id).forEach(e=>{
    const milestoneLabels={pre_test:'Pre-test',formative:'Formative',midterm:'กลางภาค',final:'ปลายภาค',post_test:'Post-test'};
    examsContainer.innerHTML+=`
      <div class="dashboard-exam-box border border-gray-200 rounded-lg p-3 cursor-pointer transition-all duration-200"
           data-exam-id="${e.id}" data-plan-id="${e.planId}"
           onmouseenter="highlightDashboardRelationship('exam','${e.id}')"
           onmouseleave="clearDashboardHighlight()">
        <div class="flex items-center justify-between mb-1">
          <p class="text-sm font-medium text-gray-700 truncate">${e.title}</p>
          <span class="px-2 py-0.5 rounded text-xs bg-indigo-100 text-indigo-700">${milestoneLabels[e.milestone_type]||e.milestone_type}</span>
        </div>
        <p class="text-xs text-gray-400">${e.questions.length} ข้อ · ${e.maxPoints} คะแนน</p>
      </div>
    `;
  });
  
  // Render Scores (grouped by classroom)
  scoresContainer.innerHTML='';
  const courseExams=exams.filter(e=>e.ctxId===selectedCourse.id);
  const courseScores=scores.filter(s=>courseExams.some(e=>e.id===s.examId));
  const classrooms=[...new Set(courseScores.map(s=>s.classroom))];
  
  classrooms.forEach(cls=>{
    const clsScores=courseScores.filter(s=>s.classroom===cls);
    const avgScore=Math.round(clsScores.reduce((sum,s)=>sum+s.percentage,0)/clsScores.length);
    scoresContainer.innerHTML+=`
      <div class="dashboard-score-box border border-gray-200 rounded-lg p-3 cursor-pointer transition-all duration-200"
           data-classroom="${cls}"
           onmouseenter="highlightDashboardRelationship('score','${cls}')"
           onmouseleave="clearDashboardHighlight()">
        <div class="flex items-center justify-between mb-1">
          <p class="text-sm font-medium text-gray-700">${cls}</p>
          <span class="px-2 py-0.5 rounded text-xs font-semibold ${avgScore>=80?'bg-emerald-100 text-emerald-700':avgScore>=60?'bg-blue-100 text-blue-700':'bg-red-100 text-red-700'}">${avgScore}%</span>
        </div>
        <p class="text-xs text-gray-400">${clsScores.length} นักเรียน</p>
      </div>
    `;
  });
}

function toggleDashboardView(){
  const dashboard=document.getElementById('dashboard-overview');
  const tabNav=document.getElementById('tab-navigation');
  const tabContents=document.querySelectorAll('[id^="content-"]');
  
  if(dashboard.classList.contains('hidden')){
    dashboard.classList.remove('hidden');
    tabNav.classList.add('hidden');
    tabContents.forEach(el=>el.classList.add('hidden'));
  }else{
    dashboard.classList.add('hidden');
    tabNav.classList.remove('hidden');
    document.getElementById('content-plans').classList.remove('hidden');
  }
}

function togglePlanUpload(){
  document.getElementById('plan-upload-zone').classList.toggle('hidden');
}

function toggleExamUpload(){
  document.getElementById('exam-upload-zone').classList.toggle('hidden');
}

function toggleScoreUpload(){
  document.getElementById('score-upload-zone').classList.toggle('hidden');
}

// ═══ DASHBOARD INTERACTIVE HIGHLIGHTING ═══════════════════════════════════════
function highlightDashboardRelationship(type, id){
  const dashboard=document.getElementById('dashboard-overview');
  if(!dashboard) return;
  
  // Dim all boxes
  dashboard.querySelectorAll('.dashboard-plan-box, .dashboard-exam-box, .dashboard-score-box').forEach(box=>{
    box.style.opacity='0.3';
    box.style.transform='scale(0.98)';
  });
  
  if(type==='plan'){
    // Highlight the hovered plan
    const hoveredPlan=dashboard.querySelector(`[data-plan-id="${id}"]`);
    if(hoveredPlan){
      hoveredPlan.style.opacity='1';
      hoveredPlan.style.transform='scale(1.02)';
      hoveredPlan.style.borderColor='#3b82f6';
      hoveredPlan.style.backgroundColor='#eff6ff';
      hoveredPlan.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
    }
    
    // Find and highlight related exams
    const relatedExams=exams.filter(e=>e.planId===id && e.ctxId===selectedCourse.id);
    relatedExams.forEach(exam=>{
      const examBox=dashboard.querySelector(`[data-exam-id="${exam.id}"]`);
      if(examBox){
        examBox.style.opacity='1';
        examBox.style.transform='scale(1.02)';
        examBox.style.borderColor='#3b82f6';
        examBox.style.backgroundColor='#eff6ff';
        examBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
    
    // Find and highlight related scores
    const relatedExamIds=relatedExams.map(e=>e.id);
    const relatedClassrooms=[...new Set(scores.filter(s=>relatedExamIds.includes(s.examId)).map(s=>s.classroom))];
    relatedClassrooms.forEach(cls=>{
      const scoreBox=dashboard.querySelector(`[data-classroom="${cls}"]`);
      if(scoreBox){
        scoreBox.style.opacity='1';
        scoreBox.style.transform='scale(1.02)';
        scoreBox.style.borderColor='#3b82f6';
        scoreBox.style.backgroundColor='#eff6ff';
        scoreBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
  }else if(type==='exam'){
    // Highlight the hovered exam
    const hoveredExam=dashboard.querySelector(`[data-exam-id="${id}"]`);
    if(hoveredExam){
      hoveredExam.style.opacity='1';
      hoveredExam.style.transform='scale(1.02)';
      hoveredExam.style.borderColor='#3b82f6';
      hoveredExam.style.backgroundColor='#eff6ff';
      hoveredExam.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
    }
    
    // Find and highlight related plan
    const exam=exams.find(e=>e.id===id);
    if(exam){
      const planBox=dashboard.querySelector(`[data-plan-id="${exam.planId}"]`);
      if(planBox){
        planBox.style.opacity='1';
        planBox.style.transform='scale(1.02)';
        planBox.style.borderColor='#3b82f6';
        planBox.style.backgroundColor='#eff6ff';
        planBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    }
    
    // Find and highlight related scores
    const relatedClassrooms=[...new Set(scores.filter(s=>s.examId===id).map(s=>s.classroom))];
    relatedClassrooms.forEach(cls=>{
      const scoreBox=dashboard.querySelector(`[data-classroom="${cls}"]`);
      if(scoreBox){
        scoreBox.style.opacity='1';
        scoreBox.style.transform='scale(1.02)';
        scoreBox.style.borderColor='#3b82f6';
        scoreBox.style.backgroundColor='#eff6ff';
        scoreBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
  }else if(type==='score'){
    // Highlight the hovered score
    const hoveredScore=dashboard.querySelector(`[data-classroom="${id}"]`);
    if(hoveredScore){
      hoveredScore.style.opacity='1';
      hoveredScore.style.transform='scale(1.02)';
      hoveredScore.style.borderColor='#3b82f6';
      hoveredScore.style.backgroundColor='#eff6ff';
      hoveredScore.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
    }
    
    // Find and highlight related exams
    const relatedExamIds=[...new Set(scores.filter(s=>s.classroom===id).map(s=>s.examId))];
    relatedExamIds.forEach(examId=>{
      const examBox=dashboard.querySelector(`[data-exam-id="${examId}"]`);
      if(examBox){
        examBox.style.opacity='1';
        examBox.style.transform='scale(1.02)';
        examBox.style.borderColor='#3b82f6';
        examBox.style.backgroundColor='#eff6ff';
        examBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
    
    // Find and highlight related plans
    const relatedPlans=[...new Set(relatedExamIds.map(eid=>exams.find(e=>e.id===eid)?.planId).filter(Boolean))];
    relatedPlans.forEach(planId=>{
      const planBox=dashboard.querySelector(`[data-plan-id="${planId}"]`);
      if(planBox){
        planBox.style.opacity='1';
        planBox.style.transform='scale(1.02)';
        planBox.style.borderColor='#3b82f6';
        planBox.style.backgroundColor='#eff6ff';
        planBox.style.boxShadow='0 4px 12px rgba(59,130,246,0.15)';
      }
    });
  }
}

function clearDashboardHighlight(){
  const dashboard=document.getElementById('dashboard-overview');
  if(!dashboard) return;
  
  dashboard.querySelectorAll('.dashboard-plan-box, .dashboard-exam-box, .dashboard-score-box').forEach(box=>{
    box.style.opacity='1';
    box.style.transform='scale(1)';
    box.style.borderColor='';
    box.style.backgroundColor='';
    box.style.boxShadow='';
  });
}

function switchTab(tabId){
  // Hide dashboard and show tab navigation
  document.getElementById('dashboard-overview').classList.add('hidden');
  document.getElementById('tab-navigation').classList.remove('hidden');
  document.getElementById('tab-content-container').classList.remove('hidden');
  
  document.querySelectorAll('[id^="tab-"]').forEach(el=>{
    el.classList.remove('border-blue-600','text-blue-600');
    el.classList.add('border-transparent','text-gray-500');
  });
  document.querySelectorAll('[id^="content-"]').forEach(el=>el.classList.add('hidden'));
  
  document.getElementById('tab-'+tabId).classList.remove('border-transparent','text-gray-500');
  document.getElementById('tab-'+tabId).classList.add('border-blue-600','text-blue-600');
  document.getElementById('content-'+tabId).classList.remove('hidden');
  
  // Reset right column states when switching tabs
  if(tabId==='assessment'){
    document.getElementById('assess-right-column').classList.add('opacity-50','pointer-events-none');
    document.getElementById('assess-selected-plan-badge').classList.add('hidden');
    selectedAssessmentPlanIds=[];
    renderAssessmentTab();
  }
  if(tabId==='performance'){
    document.getElementById('perf-right-column').classList.add('opacity-50','pointer-events-none');
    document.getElementById('perf-context-badges').classList.add('hidden');
    selectedPerformanceExamId=null;
    renderPerformanceTab();
  }
  if(tabId==='analytics') renderAnalyticsTab();
}

function renderPlans(){
  const list=document.getElementById('pl-list');
  list.innerHTML='';
  plans.filter(p=>p.ctxId===selectedCourse.id).forEach(p=>{
    list.innerHTML+=`
      <div class="border rounded-lg overflow-hidden">
        <div onclick="togglePlan('${p.id}')" class="p-4 cursor-pointer hover:bg-gray-50 transition-colors flex items-center justify-between">
          <div class="flex items-center gap-3">
            <svg class="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
            <div>
              <p class="font-medium text-sm">${p.title}</p>
              <p class="text-xs text-gray-500">${p.objectives}</p>
            </div>
          </div>
          <div class="flex items-center gap-2">
            <span class="px-2 py-0.5 rounded text-xs font-semibold ${p.status==='verified'?'bg-emerald-100 text-emerald-700':'bg-gray-100 text-gray-600'}">${p.status==='verified'?'ยืนยันแล้ว':'รอตรวจสอบ'}</span>
            ${expandedPlanId===p.id?'<svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7"/></svg>':'<svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>'}
          </div>
        </div>
        ${expandedPlanId===p.id?renderPlanHITL(p):''}
      </div>
    `;
  });
}

function renderPlanHITL(plan){
  return `
    <div class="border-t bg-amber-50/50 p-4">
      <div class="flex items-center gap-2 mb-3">
        <svg class="w-4 h-4 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
        <span class="text-sm font-medium text-amber-800">Human-in-the-Loop: ตรวจสอบข้อมูลที่ AI สกัดได้</span>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div class="space-y-2">
          <p class="text-xs font-semibold text-gray-500 uppercase">🤖 ข้อมูลดิบจาก AI</p>
          ${plan.objectivesList.map(obj=>`
            <div class="bg-white border rounded-lg p-3">
              <p class="font-medium text-sm">${obj.title}</p>
              <p class="text-xs text-gray-500 mt-1">${obj.description}</p>
              <div class="flex items-center gap-2 mt-2">
                <span class="px-2 py-0.5 rounded text-xs border">${BLOOM_TH[obj.bloomLevel]||obj.bloomLevel}</span>
                <span class="text-xs text-gray-400">ความมั่นใจ: ${(obj.confidence*100).toFixed(0)}%</span>
              </div>
            </div>
          `).join('')}
        </div>
        <div class="space-y-2">
          <p class="text-xs font-semibold text-gray-500 uppercase">✏️ แก้ไขและยืนยัน</p>
          <div>
            <label class="text-xs font-medium text-gray-500">ชื่อแผนการสอน</label>
            <input type="text" value="${plan.title}" class="w-full border rounded-lg px-3 py-2 text-sm mt-1 focus:ring-2 focus:ring-blue-400"/>
          </div>
          <div>
            <label class="text-xs font-medium text-gray-500">วัตถุประสงค์รวม</label>
            <textarea rows="3" class="w-full border rounded-lg px-3 py-2 text-sm mt-1 focus:ring-2 focus:ring-blue-400 resize-none">${plan.objectives}</textarea>
          </div>
          ${plan.status!=='verified'?`<button onclick="verifyPlan('${plan.id}')" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm py-2.5 rounded-xl flex items-center justify-center gap-2">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>ยืนยันและบันทึกผล
          </button>`:''}
        </div>
      </div>
    </div>
  `;
}

function togglePlan(id){
  expandedPlanId=expandedPlanId===id?null:id;
  renderPlans();
}

function verifyPlan(id){
  const plan=plans.find(p=>p.id===id);
  if(plan){
    plan.status='verified';
    selectedCourse.verified++;
    expandedPlanId=null;
    renderPlans();
  }
}

function renderExams(){
  const list=document.getElementById('ex-list');
  list.innerHTML='';
  exams.filter(e=>e.ctxId===selectedCourse.id).forEach(e=>{
    list.innerHTML+=`
      <div class="border rounded-lg overflow-hidden">
        <div onclick="toggleExam('${e.id}')" class="p-4 cursor-pointer hover:bg-gray-50 transition-colors flex items-center justify-between">
          <div class="flex items-center gap-3">
            <svg class="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
            <div>
              <p class="font-medium text-sm">${e.title}</p>
              <p class="text-xs text-gray-500">${e.type} · ${e.maxPoints} คะแนน</p>
            </div>
          </div>
          <div class="flex items-center gap-2">
            ${e.linkedObjectiveId?'<span class="px-2 py-0.5 rounded text-xs bg-emerald-50 text-emerald-700 border-emerald-200">ผูกกับวัตถุประสงค์ ✓</span>':''}
            <span class="px-2 py-0.5 rounded text-xs font-semibold ${e.status==='verified'?'bg-emerald-100 text-emerald-700':'bg-gray-100 text-gray-600'}">${e.status==='verified'?'ยืนยันแล้ว':'รอตรวจสอบ'}</span>
            ${expandedExamId===e.id?'<svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7"/></svg>':'<svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>'}
          </div>
        </div>
        ${expandedExamId===e.id?renderExamHITL(e):''}
      </div>
    `;
  });
}

function renderExamHITL(exam){
  const plan=plans.find(p=>p.ctxId===selectedCourse.id);
  return `
    <div class="border-t bg-amber-50/50 p-4">
      <div class="flex items-center gap-2 mb-3">
        <svg class="w-4 h-4 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
        <span class="text-sm font-medium text-amber-800">Human-in-the-Loop: ผูกข้อสอบเข้ากับวัตถุประสงค์</span>
      </div>
      <div class="space-y-3">
        <div>
          <label class="text-xs font-medium text-gray-500">ผูกข้อสอบข้อนี้เข้ากับวัตถุประสงค์ของแผนการสอนในวิชานี้</label>
          <select onchange="linkExam('${exam.id}',this.value)" class="w-full border rounded-lg px-3 py-2 text-sm mt-1 focus:ring-2 focus:ring-blue-400">
            <option value="">-- เลือกวัตถุประสงค์ --</option>
            ${plan.objectivesList.map(obj=>`<option value="${obj.id}" ${exam.linkedObjectiveId===obj.id?'selected':''}>${plan.title} - ${obj.title}</option>`).join('')}
          </select>
        </div>
        <div class="bg-white border rounded-lg p-3">
          <p class="text-xs font-semibold text-gray-500 mb-2">คำถามในข้อสอบ</p>
          ${exam.questions.map(q=>`<div class="text-sm py-1 border-b last:border-0"><span class="font-medium">${q.points} คะแนน:</span> ${q.text}</div>`).join('')}
        </div>
      </div>
    </div>
  `;
}

function toggleExam(id){
  expandedExamId=expandedExamId===id?null:id;
  renderExams();
}

function linkExam(examId,objectiveId){
  const exam=exams.find(e=>e.id===examId);
  if(exam){
    exam.linkedObjectiveId=objectiveId;
    exam.status='verified';
    selectedCourse.exams++;
    renderExams();
  }
}

function renderAssessmentTab(){
  const planList=document.getElementById('assess-plan-list');
  const examList=document.getElementById('assess-exam-list');
  
  planList.innerHTML='';
  plans.filter(p=>p.ctxId===selectedCourse.id && p.status==='verified').forEach(p=>{
    const isSelected=selectedAssessmentPlanIds.includes(p.id);
    planList.innerHTML+=`
      <label class="flex items-center gap-3 p-3 rounded-lg border cursor-pointer hover:bg-gray-50 transition-colors ${isSelected?'bg-blue-50 border-blue-300 ring-2 ring-blue-200':''}">
        <input type="checkbox" value="${p.id}" ${isSelected?'checked':''} onchange="toggleAssessmentPlan('${p.id}')" class="w-4 h-4 text-blue-600 focus:ring-blue-500 rounded"/>
        <div class="flex-1">
          <p class="font-medium text-sm">${p.title}</p>
          <p class="text-xs text-gray-500">${p.objectivesList.length} วัตถุประสงค์</p>
        </div>
        <span class="px-2 py-0.5 rounded text-xs bg-emerald-100 text-emerald-700 border-emerald-200">ยืนยันแล้ว</span>
      </label>
    `;
  });
  
  examList.innerHTML='';
  if(selectedAssessmentPlanIds.length>0){
    exams.filter(e=>selectedAssessmentPlanIds.includes(e.planId)).forEach(e=>{
      examList.innerHTML+=`
        <div onclick="openQuestionModal('${e.id}')" class="p-3 rounded-lg border cursor-pointer hover:bg-gray-50 transition-colors">
          <div class="flex items-center justify-between mb-2">
            <p class="font-medium text-sm">${e.title}</p>
            <span class="px-2 py-0.5 rounded text-xs font-semibold ${e.status==='verified'?'bg-emerald-100 text-emerald-700':'bg-gray-100 text-gray-600'}">${e.status==='verified'?'ยืนยันแล้ว':'รอตรวจสอบ'}</span>
          </div>
          <p class="text-xs text-gray-500">${e.questions.length} ข้อ · ${e.maxPoints} คะแนน</p>
        </div>
      `;
    });
  }else{
    examList.innerHTML='<p class="text-sm text-gray-400 text-center py-4">เลือกแผนการสอนทางซ้ายเพื่อดูข้อสอบ</p>';
  }
}

function filterAssessmentPlans(){
  const search=document.getElementById('assess-plan-search').value.toLowerCase();
  const items=document.querySelectorAll('#assess-plan-list label');
  items.forEach(item=>{
    const text=item.textContent.toLowerCase();
    item.style.display=text.includes(search)?'flex':'none';
  });
}

function toggleAssessmentPlan(planId){
  const index=selectedAssessmentPlanIds.indexOf(planId);
  if(index>-1){
    selectedAssessmentPlanIds.splice(index,1);
  }else{
    selectedAssessmentPlanIds.push(planId);
  }
  
  const rightColumn=document.getElementById('assess-right-column');
  const badge=document.getElementById('assess-selected-plan-badge');
  const planName=document.getElementById('assess-selected-plan-name');
  
  if(selectedAssessmentPlanIds.length>0){
    rightColumn.classList.remove('opacity-50','pointer-events-none');
    badge.classList.remove('hidden');
    const selectedPlans=selectedAssessmentPlanIds.map(id=>plans.find(p=>p.id===id)?.title).filter(Boolean);
    planName.textContent=selectedPlans.join(', ');
  }else{
    rightColumn.classList.add('opacity-50','pointer-events-none');
    badge.classList.add('hidden');
  }
  
  renderAssessmentTab();
}

function renderPerformanceTab(){
  const examList=document.getElementById('perf-exam-list');
  const scoreTable=document.getElementById('perf-score-table');
  const classroomSelect=document.getElementById('perf-classroom-select');
  const classroomLabel=document.getElementById('perf-classroom-label');
  
  // Populate classroom selector
  classroomSelect.innerHTML='';
  selectedCourse.classrooms.forEach(cls=>{
    classroomSelect.innerHTML+=`<option value="${cls}" ${selectedClassroom===cls?'selected':''}>${cls}</option>`;
  });
  classroomLabel.textContent=`(${selectedClassroom})`;
  
  examList.innerHTML='';
  exams.filter(e=>e.ctxId===selectedCourse.id && e.status==='verified').forEach(e=>{
    examList.innerHTML+=`
      <label class="flex items-center gap-3 p-3 rounded-lg border cursor-pointer hover:bg-gray-50 transition-colors ${selectedPerformanceExamId===e.id?'bg-emerald-50 border-emerald-300 ring-2 ring-emerald-200':''}">
        <input type="radio" name="perf-exam" value="${e.id}" ${selectedPerformanceExamId===e.id?'checked':''} onchange="selectPerformanceExam('${e.id}')" class="w-4 h-4 text-emerald-600 focus:ring-emerald-500"/>
        <div class="flex-1">
          <p class="font-medium text-sm">${e.title}</p>
          <p class="text-xs text-gray-500">${e.questions.length} ข้อ · ${e.maxPoints} คะแนน</p>
        </div>
        <span class="px-2 py-0.5 rounded text-xs bg-emerald-100 text-emerald-700 border-emerald-200">ยืนยันแล้ว</span>
      </label>
    `;
  });
  
  scoreTable.innerHTML='';
  if(selectedPerformanceExamId){
    const examScores=scores.filter(s=>s.examId===selectedPerformanceExamId && s.classroom===selectedClassroom);
    scoreTable.innerHTML=`
      <table class="w-full text-sm">
        <thead class="bg-gray-50">
          <tr>
            <th class="text-left py-2 px-4 font-medium text-gray-500">รหัสนักเรียน</th>
            <th class="text-right py-2 px-4 font-medium text-gray-500">คะแนน</th>
            <th class="text-right py-2 px-4 font-medium text-gray-500">%</th>
          </tr>
        </thead>
        <tbody>
          ${examScores.map(s=>`
            <tr onclick="openStudentModal('${s.id}')" class="border-t cursor-pointer hover:bg-gray-50 transition-colors">
              <td class="py-2 px-4">${s.anonymizedId}</td>
              <td class="text-right py-2 px-4 font-medium">${s.totalScore}</td>
              <td class="text-right py-2 px-4">
                <span class="px-2 py-0.5 rounded text-xs font-semibold ${s.percentage>=80?'bg-emerald-100 text-emerald-700':s.percentage>=60?'bg-blue-100 text-blue-700':'bg-red-100 text-red-700'}">${s.percentage}%</span>
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  }else{
    scoreTable.innerHTML='<p class="text-sm text-gray-400 text-center py-4">เลือกข้อสอบทางซ้ายเพื่อดูคะแนน</p>';
  }
}

function selectClassroom(classroom){
  selectedClassroom=classroom;
  const classroomName=document.getElementById('perf-selected-classroom-name');
  if(classroomName){
    classroomName.textContent=classroom;
  }
  renderPerformanceTab();
}

function selectPerformanceExam(examId){
  selectedPerformanceExamId=examId;
  const rightColumn=document.getElementById('perf-right-column');
  const contextBadges=document.getElementById('perf-context-badges');
  const examBadge=document.getElementById('perf-selected-exam-badge');
  const examName=document.getElementById('perf-selected-exam-name');
  const classroomBadge=document.getElementById('perf-selected-classroom-badge');
  const classroomName=document.getElementById('perf-selected-classroom-name');
  
  if(examId){
    const exam=exams.find(e=>e.id===examId);
    if(exam){
      rightColumn.classList.remove('opacity-50','pointer-events-none');
      contextBadges.classList.remove('hidden');
      examBadge.classList.remove('hidden');
      examName.textContent=exam.title;
      classroomBadge.classList.remove('hidden');
      classroomName.textContent=selectedClassroom;
    }
  }else{
    rightColumn.classList.add('opacity-50','pointer-events-none');
    contextBadges.classList.add('hidden');
    examBadge.classList.add('hidden');
    classroomBadge.classList.add('hidden');
  }
  
  renderPerformanceTab();
}

function openQuestionModal(examId){
  const exam=exams.find(e=>e.id===examId);
  if(!exam) return;
  
  const plan=plans.find(p=>p.id===exam.planId);
  const content=document.getElementById('question-content');
  
  content.innerHTML=`
    <div class="bg-gray-50 rounded-xl p-4 mb-4">
      <p class="font-semibold text-sm">${exam.title}</p>
      <p class="text-xs text-gray-500 mt-1">แผนการสอน: ${plan?.title||'N/A'}</p>
    </div>
    <div class="space-y-3">
      ${exam.questions.map((q,idx)=>`
        <div class="border rounded-lg p-4">
          <div class="flex items-start justify-between mb-3">
            <div class="flex-1">
              <p class="font-medium text-sm mb-1">ข้อที่ ${idx+1}: ${q.text}</p>
              <p class="text-xs text-gray-500">ประเภท: ${q.type} · ${q.points} คะแนน</p>
            </div>
          </div>
          <div class="bg-amber-50 border border-amber-200 rounded-lg p-3 mb-3">
            <p class="text-xs font-semibold text-amber-800 mb-1">📋 เกณฑ์การให้คะแนน (Rubric)</p>
            <p class="text-xs text-amber-700">${q.rubric}</p>
          </div>
          <div>
            <label class="text-xs font-medium text-gray-500 mb-1 block">🔗 ผูกข้อสอบเข้ากับวัตถุประสงค์</label>
            <select onchange="linkQuestion('${exam.id}','${q.id}',this.value)" class="w-full border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-400">
              <option value="">-- เลือกวัตถุประสงค์ --</option>
              ${plan?.objectivesList.map(obj=>`<option value="${obj.id}" ${q.linkedObjectiveId===obj.id?'selected':''}>${obj.title}</option>`).join('')||''}
            </select>
          </div>
        </div>
      `).join('')}
    </div>
  `;
  
  openM('m-question');
}

function linkQuestion(examId,questionId,objectiveId){
  const exam=exams.find(e=>e.id===examId);
  if(exam){
    const question=exam.questions.find(q=>q.id===questionId);
    if(question){
      question.linkedObjectiveId=objectiveId;
    }
  }
}

function openStudentModal(scoreId){
  const score=scores.find(s=>s.id===scoreId);
  if(!score) return;
  
  const exam=exams.find(e=>e.id===score.examId);
  const content=document.getElementById('student-content');
  
  content.innerHTML=`
    <div class="bg-gradient-to-r from-emerald-500 to-teal-500 text-white rounded-xl p-4 mb-4">
      <div class="flex items-center justify-between">
        <div>
          <p class="font-bold text-lg">${score.anonymizedId}</p>
          <p class="text-sm text-emerald-100">${exam?.title||'N/A'}</p>
        </div>
        <div class="text-right">
          <p class="text-3xl font-bold">${score.totalScore}</p>
          <p class="text-sm text-emerald-100">/ ${score.maxScore} (${score.percentage}%)</p>
        </div>
      </div>
    </div>
    
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
      <div class="bg-emerald-50 border border-emerald-200 rounded-lg p-4">
        <p class="text-xs font-semibold text-emerald-800 mb-2">💪 จุดแข็ง</p>
        <ul class="text-sm text-emerald-700 space-y-1">
          ${score.analysis.strengths.map(s=>`<li>• ${s}</li>`).join('')}
        </ul>
      </div>
      <div class="bg-red-50 border border-red-200 rounded-lg p-4">
        <p class="text-xs font-semibold text-red-800 mb-2">📉 จุดอ่อน</p>
        <ul class="text-sm text-red-700 space-y-1">
          ${score.analysis.weaknesses.length?score.analysis.weaknesses.map(w=>`<li>• ${w}</li>`).join(''):'<li>ไม่พบจุดอ่อนเด่น</li>'}
        </ul>
      </div>
    </div>
    
    <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
      <p class="text-xs font-semibold text-blue-800 mb-2">💡 คำแนะนำ</p>
      <p class="text-sm text-blue-700">${score.analysis.recommendations}</p>
    </div>
    
    <div class="border rounded-lg overflow-hidden">
      <div class="bg-gray-50 px-4 py-2 border-b">
        <p class="text-xs font-semibold text-gray-500 uppercase">คะแนนรายข้อ</p>
      </div>
      <table class="w-full text-sm">
        <thead class="bg-gray-50">
          <tr>
            <th class="text-left py-2 px-4 font-medium text-gray-500">ข้อ</th>
            <th class="text-right py-2 px-4 font-medium text-gray-500">ได้</th>
            <th class="text-right py-2 px-4 font-medium text-gray-500">เต็ม</th>
            <th class="text-right py-2 px-4 font-medium text-gray-500">%</th>
          </tr>
        </thead>
        <tbody>
          ${score.questionScores.map(qs=>{
            const question=exam?.questions.find(q=>q.id===qs.questionId);
            const pct=Math.round((qs.score/qs.maxScore)*100);
            return `
              <tr class="border-t">
                <td class="py-2 px-4">${question?.text.substring(0,30)+'...'||qs.questionId}</td>
                <td class="text-right py-2 px-4 font-medium">${qs.score}</td>
                <td class="text-right py-2 px-4 text-gray-500">${qs.maxScore}</td>
                <td class="text-right py-2 px-4">
                  <span class="px-2 py-0.5 rounded text-xs font-semibold ${pct>=80?'bg-emerald-100 text-emerald-700':pct>=60?'bg-blue-100 text-blue-700':'bg-red-100 text-red-700'}">${pct}%</span>
                </td>
              </tr>
            `;
          }).join('')}
        </tbody>
      </table>
    </div>
  `;
  
  openM('m-student');
}

function simUp(type){
  if(type==='plan'){
    openPlanVerificationModal();
  }else if(type==='exam'){
    if(selectedAssessmentPlanIds.length===0){
      alert('กรุณาเลือกแผนการสอนก่อนอัปโหลดข้อสอบ');
      return;
    }
    openAssessmentVerificationModal();
  }else if(type==='scores'){
    if(!selectedPerformanceExamId){
      alert('กรุณาเลือกข้อสอบก่อนอัปโหลดคะแนน');
      return;
    }
    openPerformanceVerificationModal();
  }
}

// ═══ HITL VERIFICATION FUNCTIONS ═══════════════════════════════════════
function openPlanVerificationModal(){
  const list=document.getElementById('plan-objectives-list');
  list.innerHTML='';
  
  const mockObjectives=[
    {id:'obj1',title:'นักเรียนสามารถบวกจำนวนเต็มได้',description:'เข้าใจแนวคิดการบวกจำนวนเต็ม',bloomLevel:'understand',confidence:0.92},
    {id:'obj2',title:'นักเรียนสามารถลบจำนวนเต็มได้',description:'เข้าใจแนวคิดการลบจำนวนเต็ม',bloomLevel:'understand',confidence:0.88},
    {id:'obj3',title:'นักเรียนสามารถแก้สมการพื้นฐานได้',description:'ประยุกต์ใช้การแก้สมการ',bloomLevel:'apply',confidence:0.85}
  ];
  
  mockObjectives.forEach((obj,idx)=>{
    list.innerHTML+=`
      <div class="bg-gray-50 border rounded-xl p-4">
        <div class="flex items-start justify-between mb-3">
          <span class="text-xs font-semibold text-gray-500 uppercase">วัตถุประสงค์ที่ ${idx+1}</span>
          <span class="px-2 py-0.5 rounded text-xs bg-blue-100 text-blue-700">ความมั่นใจ: ${(obj.confidence*100).toFixed(0)}%</span>
        </div>
        <input type="text" value="${obj.title}" class="w-full border rounded-lg px-3 py-2 text-sm mb-2 focus:ring-2 focus:ring-blue-400" placeholder="ชื่อวัตถุประสงค์"/>
        <textarea class="w-full border rounded-lg px-3 py-2 text-sm mb-2 focus:ring-2 focus:ring-blue-400" rows="2" placeholder="คำอธิบายวัตถุประสงค์">${obj.description}</textarea>
        <div class="flex items-center gap-2">
          <label class="text-xs font-medium text-gray-600">ระดับ Bloom's:</label>
          <select class="border rounded-lg px-2 py-1 text-xs focus:ring-2 focus:ring-blue-400">
            <option value="remember" ${obj.bloomLevel==='remember'?'selected':''}>จำ (Remember)</option>
            <option value="understand" ${obj.bloomLevel==='understand'?'selected':''}>เข้าใจ (Understand)</option>
            <option value="apply" ${obj.bloomLevel==='apply'?'selected':''}>ประยุกต์ (Apply)</option>
            <option value="analyze" ${obj.bloomLevel==='analyze'?'selected':''}>วิเคราะห์ (Analyze)</option>
            <option value="evaluate" ${obj.bloomLevel==='evaluate'?'selected':''}>ประเมิน (Evaluate)</option>
            <option value="create" ${obj.bloomLevel==='create'?'selected':''}>สร้างสรรค์ (Create)</option>
          </select>
        </div>
      </div>
    `;
  });
  
  openM('m-plan-verify');
}

function confirmPlanVerification(){
  const newPlan={
    id:'p'+(plans.length+1),
    ctxId:selectedCourse.id,
    title:'แผนการสอนใหม่',
    status:'verified',
    bloom:'understand',
    objectives:'วัตถุประสงค์การเรียนรู้',
    objectivesList:[{id:'obj'+Date.now(),title:'วัตถุประสงค์ใหม่',description:'คำอธิบายวัตถุประสงค์',bloomLevel:'understand',confidence:0.85}]
  };
  plans.push(newPlan);
  selectedCourse.plans++;
  selectedCourse.verified++;
  expandedPlanId=newPlan.id;
  closeM('m-plan-verify');
  renderPlans();
  alert('บันทึกแผนการสอนเรียบร้อยแล้ว');
}

function openAssessmentVerificationModal(){
  const list=document.getElementById('assess-questions-list');
  list.innerHTML='';
  
  const selectedPlans=selectedAssessmentPlanIds.map(id=>plans.find(p=>p.id===id)).filter(Boolean);
  
  const mockQuestions=[
    {id:'q1',question:'บวก 5 + 3 = ?',options:['5','8','10','12'],correct:1,linkedObjective:null},
    {id:'q2',question:'ลบ 10 - 4 = ?',options:['4','5','6','7'],correct:2,linkedObjective:null},
    {id:'q3',question:'แก้สมการ x + 5 = 10',options:['x=3','x=4','x=5','x=6'],correct:2,linkedObjective:null}
  ];
  
  mockQuestions.forEach((q,idx)=>{
    const objectiveOptions=selectedPlans.map(p=>p.objectivesList).flat().map(obj=>`<option value="${obj.id}">${obj.title}</option>`).join('');
    
    list.innerHTML+=`
      <div class="bg-gray-50 border rounded-xl p-4">
        <div class="flex items-start justify-between mb-3">
          <span class="text-xs font-semibold text-gray-500 uppercase">ข้อที่ ${idx+1}</span>
          <span class="px-2 py-0.5 rounded text-xs bg-emerald-100 text-emerald-700">เฉลย: ตัวเลือกที่ ${q.correct+1}</span>
        </div>
        <input type="text" value="${q.question}" class="w-full border rounded-lg px-3 py-2 text-sm mb-3 focus:ring-2 focus:ring-indigo-400" placeholder="โจทย์"/>
        <div class="grid grid-cols-2 gap-2 mb-3">
          ${q.options.map((opt,i)=>`<input type="text" value="${opt}" class="border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-400" placeholder="ตัวเลือกที่ ${i+1}"/>`).join('')}
        </div>
        <div class="flex items-center gap-2">
          <label class="text-xs font-medium text-gray-600">ผูกกับวัตถุประสงค์:</label>
          <select class="border rounded-lg px-2 py-1 text-xs focus:ring-2 focus:ring-indigo-400 flex-1">
            <option value="">-- เลือกวัตถุประสงค์ --</option>
            ${objectiveOptions}
          </select>
        </div>
      </div>
    `;
  });
  
  openM('m-assess-verify');
}

function confirmAssessmentVerification(){
  const milestoneType=document.getElementById('assess-milestone-type').value;
  const newExam={
    id:'ex'+(exams.length+1),
    ctxId:selectedCourse.id,
    planId:selectedAssessmentPlanIds[0],
    title:document.getElementById('assess-exam-name').value||'ข้อสอบใหม่',
    type:'summative',
    milestone_type:milestoneType,
    maxPoints:100,
    status:'verified',
    questions:[]
  };
  exams.push(newExam);
  selectedCourse.exams++;
  closeM('m-assess-verify');
  renderAssessmentTab();
  alert('บันทึกข้อสอบเรียบร้อยแล้ว');
}

function openPerformanceVerificationModal(){
  const table=document.getElementById('perf-scores-table');
  table.innerHTML='';
  
  const mockScores=[
    {anonymizedId:'STD-001',totalScore:85,maxScore:100,percentage:85,questionScores:[{q:'q1',score:10,max:10},{q:'q2',score:15,max:15},{q:'q3',score:8,max:10},{q:'q4',score:52,max:65}]},
    {anonymizedId:'STD-002',totalScore:92,maxScore:100,percentage:92,questionScores:[{q:'q1',score:10,max:10},{q:'q2',score:15,max:15},{q:'q3',score:10,max:10},{q:'q4',score:57,max:65}]},
    {anonymizedId:'STD-003',totalScore:78,maxScore:100,percentage:78,questionScores:[{q:'q1',score:8,max:10},{q:'q2',score:12,max:15},{q:'q3',score:6,max:10},{q:'q4',score:52,max:65}]},
    {anonymizedId:'STD-004',totalScore:88,maxScore:100,percentage:88,questionScores:[{q:'q1',score:10,max:10},{q:'q2',score:13,max:15},{q:'q3',score:10,max:10},{q:'q4',score:55,max:65}]}
  ];
  
  table.innerHTML=`
    <table class="w-full text-sm">
      <thead class="bg-gray-50">
        <tr>
          <th class="text-left py-2 px-3 font-medium text-gray-500">Anonymized ID</th>
          <th class="text-right py-2 px-3 font-medium text-gray-500">คะแนนรวม</th>
          <th class="text-right py-2 px-3 font-medium text-gray-500">%</th>
          <th class="text-center py-2 px-3 font-medium text-gray-500">สถานะ</th>
        </tr>
      </thead>
      <tbody>
        ${mockScores.map(s=>`
          <tr class="border-t hover:bg-gray-50">
            <td class="py-2 px-3 font-mono text-xs">${s.anonymizedId}</td>
            <td class="py-2 px-3 text-right">${s.totalScore}/${s.maxScore}</td>
            <td class="py-2 px-3 text-right ${s.percentage>=80?'text-emerald-600':s.percentage>=60?'text-amber-600':'text-red-600'}">${s.percentage}%</td>
            <td class="py-2 px-3 text-center">
              <span class="px-2 py-0.5 rounded text-xs ${s.percentage>=80?'bg-emerald-100 text-emerald-700':s.percentage>=60?'bg-amber-100 text-amber-700':'bg-red-100 text-red-700'}">
                ${s.percentage>=80?'ผ่าน':s.percentage>=60?'พอใช้':'ต้องปรับปรุง'}
              </span>
            </td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
  
  openM('m-perf-verify');
}

function confirmPerformanceVerification(){
  const newScore={
    id:'s'+(scores.length+1),
    anonymizedId:'STD-'+String(scores.length+1).padStart(3,'0'),
    examId:selectedPerformanceExamId,
    classroom:selectedClassroom,
    totalScore:85,
    maxScore:100,
    percentage:85,
    questionScores:[],
    analysis:{strengths:[],weaknesses:[],recommendations:''}
  };
  scores.push(newScore);
  closeM('m-perf-verify');
  renderPerformanceTab();
  alert('นำเข้าคะแนนเรียบร้อยแล้ว');
}

// ═══ ANALYTICS FUNCTIONS ═══════════════════════════════════════════════════
let analyticsLineChart=null;
let analyticsBarChart=null;
let systemLineChart=null;
let systemBarChart=null;

// Mock analytics data
const analyticsMockData={
  courses:[
    {name:'คณิตศาสตร์ ม.1/1',mean:87.6,sd:8.2,grade:3.8,scores:[85,92,78,88,95,82,90,76,89,94]},
    {name:'วิทยาศาสตร์ ม.2/1',mean:82.3,sd:9.5,grade:3.5,scores:[80,85,75,88,90,78,82,77,86,89]},
    {name:'ภาษาไทย ม.3/2',mean:88.5,sd:7.8,grade:3.9,scores:[90,88,85,92,87,89,84,91,86,88]},
    {name:'สังคมศึกษา ม.2/3',mean:79.8,sd:10.2,grade:3.2,scores:[75,82,70,85,88,78,80,72,84,86]},
  ],
  exams:[
    {id:'ex1',title:'แบบทดสอบท้ายบท จำนวนเต็ม',mean:87.6,sd:8.2,grade:3.8},
    {id:'ex2',title:'แบบทดสอบท้ายบท เศษส่วน',mean:85.2,sd:7.5,grade:3.6},
  ]
};

function renderAnalyticsTab(){
  renderAnalyticsExamList();
  initAnalyticsCharts();
  renderAnalyticsStatsTable();
}

function renderAnalyticsExamList(){
  const examList=document.getElementById('analytics-exam-list');
  examList.innerHTML='';
  
  exams.filter(e=>e.ctxId===selectedCourse.id && e.status==='verified').forEach(e=>{
    examList.innerHTML+=`
      <label class="flex items-center gap-2 cursor-pointer hover:bg-white rounded p-1 transition-colors">
        <input type="checkbox" value="${e.id}" class="analytics-exam-checkbox w-4 h-4 text-purple-600 rounded focus:ring-purple-500" checked/>
        <span class="text-sm">${e.title}</span>
      </label>
    `;
  });
}

function initAnalyticsCharts(){
  const lineCtx=document.getElementById('analytics-line-chart').getContext('2d');
  const barCtx=document.getElementById('analytics-bar-chart').getContext('2d');
  
  if(analyticsLineChart) analyticsLineChart.destroy();
  if(analyticsBarChart) analyticsBarChart.destroy();
  
  analyticsLineChart=new Chart(lineCtx,{
    type:'line',
    data:{
      labels:['Pre-test','Post-test','Midterm','Final'],
      datasets:[{
        label:'คะแนนเฉลี่ย',
        data:[72,85,82,89],
        borderColor:'#8b5cf6',
        backgroundColor:'rgba(139,92,246,0.1)',
        tension:0.4,
        fill:true
      }]
    },
    options:{
      responsive:true,
      maintainAspectRatio:false,
      plugins:{legend:{display:false}},
      scales:{y:{beginAtZero:true,max:100}}
    }
  });
  
  analyticsBarChart=new Chart(barCtx,{
    type:'bar',
    data:{
      labels:['Pre-test','Post-test','Midterm','Final'],
      datasets:[{
        label:'คะแนนเฉลี่ย',
        data:[72,85,82,89],
        backgroundColor:['#ef4444','#3b82f6','#10b981','#8b5cf6'],
        borderRadius:8
      }]
    },
    options:{
      responsive:true,
      maintainAspectRatio:false,
      plugins:{legend:{display:false}},
      scales:{y:{beginAtZero:true,max:100}}
    }
  });
}

function renderAnalyticsStatsTable(){
  const table=document.getElementById('analytics-stats-table');
  table.innerHTML='';
  
  analyticsMockData.exams.forEach(exam=>{
    table.innerHTML+=`
      <tr class="border-t">
        <td class="py-2 px-4">${exam.title}</td>
        <td class="text-right py-2 px-4 font-medium">${exam.mean}</td>
        <td class="text-right py-2 px-4">${exam.sd}</td>
        <td class="text-right py-2 px-4">
          <span class="px-2 py-0.5 rounded text-xs font-semibold ${exam.grade>=3.5?'bg-emerald-100 text-emerald-700':exam.grade>=3?'bg-blue-100 text-blue-700':'bg-amber-100 text-amber-700'}">${exam.grade}</span>
        </td>
      </tr>
    `;
  });
}

function applyAnalyticsFilters(){
  alert('จำลองการประมวลผลข้อมูลตามตัวกรองที่เลือก');
  initAnalyticsCharts();
}

function applySystemFilters(){
  alert('จำลองการประมวลผลข้อมูลทั่วระบบตามตัวกรองที่เลือก');
  initSystemCharts();
  renderSystemStatsTable();
}

function initSystemCharts(){
  const lineCtx=document.getElementById('system-line-chart').getContext('2d');
  const barCtx=document.getElementById('system-bar-chart').getContext('2d');
  
  if(systemLineChart) systemLineChart.destroy();
  if(systemBarChart) systemBarChart.destroy();
  
  systemLineChart=new Chart(lineCtx,{
    type:'line',
    data:{
      labels:['2565','2566','2567'],
      datasets:[
        {label:'คณิตศาสตร์',data:[82,85,89],borderColor:'#3b82f6',tension:0.4},
        {label:'วิทยาศาสตร์',data:[78,82,87],borderColor:'#10b981',tension:0.4},
        {label:'ภาษาไทย',data:[85,88,90],borderColor:'#f59e0b',tension:0.4}
      ]
    },
    options:{
      responsive:true,
      maintainAspectRatio:false,
      plugins:{legend:{position:'bottom'}},
      scales:{y:{beginAtZero:true,max:100}}
    }
  });
  
  systemBarChart=new Chart(barCtx,{
    type:'bar',
    data:{
      labels:['คณิตศาสตร์','วิทยาศาสตร์','ภาษาไทย','สังคมศึกษา'],
      datasets:[{
        label:'คะแนนเฉลี่ย 2567',
        data:[89,87,90,80],
        backgroundColor:['#3b82f6','#10b981','#f59e0b','#8b5cf6'],
        borderRadius:8
      }]
    },
    options:{
      responsive:true,
      maintainAspectRatio:false,
      plugins:{legend:{display:false}},
      scales:{y:{beginAtZero:true,max:100}}
    }
  });
}

function renderSystemStatsTable(){
  const table=document.getElementById('system-stats-table');
  table.innerHTML='';
  
  analyticsMockData.courses.forEach(course=>{
    table.innerHTML+=`
      <tr class="border-t">
        <td class="py-2 px-4">${course.name}</td>
        <td class="text-right py-2 px-4 font-medium">${course.mean}</td>
        <td class="text-right py-2 px-4">${course.sd}</td>
        <td class="text-right py-2 px-4">
          <span class="px-2 py-0.5 rounded text-xs font-semibold ${course.grade>=3.5?'bg-emerald-100 text-emerald-700':course.grade>=3?'bg-blue-100 text-blue-700':'bg-amber-100 text-amber-700'}">${course.grade}</span>
        </td>
      </tr>
    `;
  });
}

// Initialize system charts when page loads
document.addEventListener('DOMContentLoaded',()=>{
  setTimeout(()=>{
    initSystemCharts();
    renderSystemStatsTable();
  },100);
});

// ═══ BLUEPRINT RENDER FUNCTIONS ══════════════════════════════════════════════

// ── Bloom Heatmap ──────────────────────────────────────────────────────────
function renderBloomHeatmap(){
  const body=document.getElementById('bloom-heatmap-body');
  if(!body) return;
  body.innerHTML='';
  bloomHeatmapData.forEach(row=>{
    const cells=['formative','midterm','final'].map(key=>{
      const v=row.exams[key];
      const bg=v>=80?'bg-emerald-100 text-emerald-800':v>=60?'bg-amber-100 text-amber-800':'bg-red-100 text-red-800';
      return `<td class="text-center py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-semibold ${bg}">${v}%</span></td>`;
    }).join('');
    body.innerHTML+=`<tr class="border-t"><td class="py-2 px-3 text-sm font-medium">${row.label}</td>${cells}</tr>`;
  });
}

// ── Risk-sorted student list ───────────────────────────────────────────────
function renderRiskStudentList(){
  const list=document.getElementById('analytics-student-list');
  if(!list) return;
  const sorted=[...classroomRiskData].sort((a,b)=>{
    const order={red:0,yellow:1,green:2};
    return order[a.risk]-order[b.risk];
  });
  list.innerHTML='';
  sorted.forEach(s=>{
    const badge=s.risk==='red'?'🔴':s.risk==='yellow'?'🟡':'🟢';
    const bg=s.risk==='red'?'bg-red-50 border-red-200':s.risk==='yellow'?'bg-amber-50 border-amber-200':'bg-emerald-50 border-emerald-200';
    list.innerHTML+=`
      <div class="flex items-center justify-between p-2 rounded-lg border ${bg} cursor-pointer hover:opacity-80 transition-opacity" onclick="selectAnalyticsStudent('${s.id}')">
        <span class="text-sm font-medium">${badge} ${s.anonymizedId}</span>
        <span class="text-xs font-bold text-gray-600">${s.avg}%</span>
      </div>`;
  });
}

// ── Alignment Score Table ─────────────────────────────────────────────────
function renderAlignmentTable(){
  const body=document.getElementById('alignment-table-body');
  if(!body) return;
  body.innerHTML='';
  alignmentScores.forEach(row=>{
    const badge=row.status==='aligned'?'✅ สอดคล้อง':row.status==='partial'?'⚠️ บางส่วน':'🚨 ไม่สอดคล้อง';
    const badgeCls=row.status==='aligned'?'bg-emerald-100 text-emerald-700':row.status==='partial'?'bg-amber-100 text-amber-700':'bg-red-100 text-red-700';
    const scoreCls=row.score>=80?'text-emerald-600 font-bold':row.score>=60?'text-amber-600 font-bold':'text-red-600 font-bold';
    body.innerHTML+=`
      <tr class="border-t hover:bg-gray-50">
        <td class="py-2 px-3 font-medium">${row.classroom}</td>
        <td class="text-center py-2 px-3 ${scoreCls}">${row.score}%</td>
        <td class="text-center py-2 px-3 text-gray-600">${row.matched}/${row.plans_count}</td>
        <td class="text-center py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-semibold ${badgeCls}">${badge}</span></td>
      </tr>`;
  });
}

// ── Red Zone Aggregate Table ──────────────────────────────────────────────
function renderRedZoneAggregate(){
  const body=document.getElementById('redzone-aggregate-body');
  if(!body) return;
  body.innerHTML='';
  redZoneAggregate.forEach(row=>{
    const redPct=Math.round((row.red/row.total)*100);
    const rowBg=row.red>=5?'bg-red-50':row.red>=3?'bg-amber-50':'';
    body.innerHTML+=`
      <tr class="border-t hover:bg-gray-50 ${rowBg}">
        <td class="py-2 px-3 font-medium">${row.classroom}</td>
        <td class="text-center py-2 px-3"><span class="text-emerald-700 font-semibold">${row.green}</span></td>
        <td class="text-center py-2 px-3"><span class="text-amber-700 font-semibold">${row.yellow}</span></td>
        <td class="text-center py-2 px-3"><span class="text-red-700 font-bold">${row.red}</span></td>
        <td class="text-center py-2 px-3 text-gray-500 text-xs">${row.total} <span class="text-red-500">(${redPct}%)</span></td>
      </tr>`;
  });
}

// ── Hake's Gain Index Table ───────────────────────────────────────────────
function renderHakeGainTable(){
  const body=document.getElementById('hake-gain-body');
  if(!body) return;
  body.innerHTML='';
  hakeGainData.forEach(row=>{
    const badge=row.level==='High'?'bg-emerald-100 text-emerald-700':row.level==='Medium'?'bg-amber-100 text-amber-700':'bg-red-100 text-red-700';
    const emoji=row.level==='High'?'🟢':row.level==='Medium'?'🟡':'🔴';
    body.innerHTML+=`
      <tr class="border-t hover:bg-gray-50">
        <td class="py-2 px-3 font-medium">${row.classroom}</td>
        <td class="text-center py-2 px-3 text-gray-700">${row.pre}%</td>
        <td class="text-center py-2 px-3 text-gray-700">${row.post}%</td>
        <td class="text-center py-2 px-3 font-bold text-blue-600">${row.gain.toFixed(2)}</td>
        <td class="text-center py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-semibold ${badge}">${emoji} ${row.level}</span></td>
      </tr>`;
  });
}

// ── Cross-Subject Horizontal Bar Chart ───────────────────────────────────
let crossSubjectChart=null;
function renderCrossSubjectChart(){
  const ctx=document.getElementById('cross-subject-chart');
  if(!ctx) return;
  if(crossSubjectChart) crossSubjectChart.destroy();
  crossSubjectChart=new Chart(ctx,{
    type:'bar',
    data:{
      labels:crossSubjectStats.map(s=>s.label),
      datasets:[
        {label:'คะแนนเฉลี่ย',data:crossSubjectStats.map(s=>s.mean),backgroundColor:crossSubjectStats.map(s=>s.color),borderRadius:6},
        {label:'อัตราผ่าน (%)',data:crossSubjectStats.map(s=>s.passRate),backgroundColor:crossSubjectStats.map(s=>s.color+'66'),borderRadius:6}
      ]
    },
    options:{
      indexAxis:'y',
      responsive:true,
      maintainAspectRatio:false,
      plugins:{legend:{position:'bottom'}},
      scales:{x:{beginAtZero:false,min:60,max:100,ticks:{callback:v=>v+'%'}}}
    }
  });
}

// ── Action Button Handlers ────────────────────────────────────────────────
function saveGradePolicyNote(){
  const note=document.getElementById('grade-policy-note').value;
  alert('บันทึกนโยบายสายชั้นเรียบร้อยแล้ว');
}

function exportGradeReport(){
  alert('จำลองการออก PDF รายงานสายชั้น (Grade Report)');
}

function saveExecutiveSummary(){
  const note=document.getElementById('executive-summary-note').value;
  alert('บันทึก Executive Summary เรียบร้อยแล้ว');
}

function exportExecutivePDF(){
  alert('จำลองการออก Executive PDF Report — ระบบจะรวม AI Insights + Red Zone + Alignment Summary ในเอกสารเดียว');
}

// ═══ V2 RENDER FUNCTIONS ═══════════════════════════════════════════════════

// ── 1. Assessment Gap Detection ────────────────────────────────────────────
function renderAssessmentGap(){
  const body=document.getElementById('assessment-gap-body');
  if(!body) return;
  body.innerHTML='';
  const gaps=assessmentGapData.filter(r=>r.status==='gap');
  const countEl=document.getElementById('gap-alert-count');
  if(countEl) countEl.textContent=gaps.length>0?`${gaps.length} ช่องโหว่`:'';
  assessmentGapData.forEach(row=>{
    const st=row.status==='covered'?{cls:'bg-emerald-100 text-emerald-700',txt:'✅ ครบ'}
            :row.status==='partial'?{cls:'bg-amber-100 text-amber-700',txt:'⚠️ บางส่วน'}
            :{cls:'bg-red-100 text-red-700',txt:'🚨 ขาด'};
    body.innerHTML+=`<tr class="border-t hover:bg-gray-50${row.status==='gap'?' bg-red-50':''}">
      <td class="py-2 px-3 font-medium text-sm">${row.objective_id}: ${row.title}</td>
      <td class="text-center py-2 px-3 text-xs text-gray-600 capitalize">${row.bloom}</td>
      <td class="text-center py-2 px-3 font-bold ${row.exam_count===0?'text-red-600':'text-gray-700'}">${row.exam_count}</td>
      <td class="text-center py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-semibold ${st.cls}">${st.txt}</span></td>
    </tr>`;
  });
  const alertBox=document.getElementById('gap-alert-box');
  const alertList=document.getElementById('gap-alert-list');
  if(alertBox&&alertList){
    if(gaps.length>0){
      alertBox.classList.remove('hidden');
      alertList.innerHTML=gaps.map(g=>`<p class="text-xs text-red-700">• <strong>${g.objective_id}</strong>: ${g.title} (Bloom: ${g.bloom})</p>`).join('');
    }else{alertBox.classList.add('hidden');}
  }
}

// ── 2. Over-testing Alert ──────────────────────────────────────────────────
function renderOverTestingAlert(){
  const body=document.getElementById('over-testing-body');
  if(!body) return;
  body.innerHTML='';
  overTestingAlerts.forEach(row=>{
    const isOver=row.flag==='over_scope';
    const planCls=isOver?'text-gray-500 line-through':'text-gray-700';
    body.innerHTML+=`<tr class="border-t hover:bg-gray-50${isOver?' bg-red-50':''}">
      <td class="py-2 px-3 text-sm font-medium">${row.item_id}: ${row.title}</td>
      <td class="text-center py-2 px-3 text-xs ${planCls}">${row.planned_bloom}</td>
      <td class="text-center py-2 px-3 text-xs ${isOver?'font-bold text-red-600':'text-gray-700'}">${row.actual_bloom}</td>
      <td class="text-center py-2 px-3">${isOver
        ?'<span class="px-2 py-0.5 rounded text-xs font-semibold bg-red-100 text-red-700">🔴 เกินระดับ</span>'
        :'<span class="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-700">✅ ตรงแผน</span>'}</td>
    </tr>`;
  });
}

// ── 3. Bloom Cohort Chart ──────────────────────────────────────────────────
const _v2Charts={};
function renderBloomCohortChart(){
  const ctx=document.getElementById('bloom-cohort-chart');
  if(!ctx) return;
  if(_v2Charts.bloomCohort) _v2Charts.bloomCohort.destroy();
  const levels=['remember','understand','apply','analyze','evaluate','create'];
  const colors=['#10b981','#3b82f6','#f59e0b','#8b5cf6','#ef4444','#ec4899'];
  _v2Charts.bloomCohort=new Chart(ctx,{
    type:'bar',
    data:{
      labels:bloomCohortData.map(c=>c.classroom),
      datasets:levels.map((lv,i)=>({
        label:lv,
        data:bloomCohortData.map(c=>c[lv]),
        backgroundColor:colors[i]+'99',
        borderColor:colors[i],
        borderWidth:1,
        borderRadius:3
      }))
    },
    options:{
      responsive:true,maintainAspectRatio:false,
      plugins:{legend:{position:'bottom',labels:{boxWidth:12,font:{size:11}}}},
      scales:{x:{stacked:false},y:{beginAtZero:true,max:100,ticks:{callback:v=>v+'%'}}}
    }
  });
}

// ── 4. Dynamic Remediation Grouping ───────────────────────────────────────
function renderDynamicGrouping(){
  const container=document.getElementById('remediation-groups-list');
  if(!container) return;
  container.innerHTML='';
  remediationGroups.forEach(g=>{
    const bloomColor=g.bloom_gap==='remember'?'blue':g.bloom_gap==='apply'?'amber':'purple';
    container.innerHTML+=`
    <div class="border rounded-xl overflow-hidden">
      <button class="w-full flex items-center justify-between p-3 bg-gray-50 hover:bg-gray-100 text-left"
        onclick="this.nextElementSibling.classList.toggle('hidden')">
        <div class="flex items-center gap-3">
          <span class="w-7 h-7 bg-${bloomColor}-100 text-${bloomColor}-700 rounded-lg flex items-center justify-center text-xs font-bold">${g.group_id}</span>
          <div>
            <p class="text-sm font-semibold text-gray-800">${g.topic}</p>
            <p class="text-xs text-gray-500">Bloom gap: <span class="font-medium">${g.bloom_gap}</span> · ${g.students.length} คน</p>
          </div>
        </div>
        <svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>
      </button>
      <div class="hidden p-3 border-t bg-white">
        <p class="text-xs text-gray-500 mb-2">รายชื่อนักเรียน (anonymized):</p>
        <div class="flex flex-wrap gap-1 mb-3">
          ${g.students.map(s=>`<span class="px-2 py-0.5 bg-gray-100 text-gray-700 rounded text-xs font-mono">${s}</span>`).join('')}
        </div>
        <button onclick="alert('จำลอง: สร้างแผนซ่อมเสริมสำหรับกลุ่ม ${g.group_id} — ${g.topic}')"
          class="w-full bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold py-2 rounded-lg transition-all">
          📋 สร้าง Remedial Action Plan
        </button>
      </div>
    </div>`;
  });
}

// ── 5. Item Analysis Table ─────────────────────────────────────────────────
function renderItemAnalysisTable(){
  const body=document.getElementById('item-analysis-body');
  if(!body) return;
  body.innerHTML='';
  itemAnalysisData.forEach(row=>{
    const pCls=row.p_value<0.30||row.p_value>0.90?'text-amber-600 font-bold':'text-gray-700';
    const rCls=row.r_value<0.20?'text-red-600 font-bold':'text-gray-700';
    const st=row.status==='good'?{cls:'bg-emerald-100 text-emerald-700',txt:'✅ ดี'}
            :row.status==='easy'?{cls:'bg-sky-100 text-sky-700',txt:'💧 ง่ายเกิน'}
            :row.status==='fair'?{cls:'bg-amber-100 text-amber-700',txt:'⚠️ พอใช้'}
            :{cls:'bg-red-100 text-red-700',txt:'🚨 ควรปรับปรุง'};
    body.innerHTML+=`<tr class="border-t hover:bg-gray-50${row.status==='poor'?' bg-red-50':''}">
      <td class="text-center py-2 px-3 font-bold text-gray-600">${row.item_no}</td>
      <td class="py-2 px-3 text-sm">${row.title}</td>
      <td class="text-center py-2 px-3 text-xs capitalize text-gray-600">${row.bloom}</td>
      <td class="text-center py-2 px-3 text-xs ${pCls}">${row.p_value.toFixed(2)}</td>
      <td class="text-center py-2 px-3 text-xs ${rCls}">${row.r_value.toFixed(2)}</td>
      <td class="text-center py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-semibold ${st.cls}">${st.txt}</span></td>
    </tr>`;
  });
}

// ── 6. Distractor Analysis ─────────────────────────────────────────────────
function renderDistractorAnalysis(){
  const container=document.getElementById('distractor-analysis-list');
  if(!container) return;
  container.innerHTML='';
  distractorData.forEach(row=>{
    const choiceHTML=Object.entries(row.choices).map(([k,v])=>{
      const isCorrect=k===row.correct;
      const isWeak=v<10;
      const barW=Math.max(v,2);
      const barCls=isCorrect?'bg-emerald-500':isWeak?'bg-red-300':'bg-blue-300';
      return `<div class="flex items-center gap-2 text-xs">
        <span class="w-5 font-bold ${isCorrect?'text-emerald-700':'text-gray-600'}">${k}${isCorrect?'✓':''}</span>
        <div class="flex-1 bg-gray-100 rounded-full h-4 relative">
          <div class="${barCls} h-4 rounded-full" style="width:${barW}%"></div>
          <span class="absolute right-2 top-0 text-xs leading-4 font-semibold text-gray-700">${v}%</span>
        </div>
        ${isWeak&&!isCorrect?'<span class="text-red-500 text-xs">⚠️</span>':''}
      </div>`;
    }).join('');
    const flagHTML=row.flags.map(f=>`<p class="text-xs text-amber-700 mt-1">• ${f}</p>`).join('');
    container.innerHTML+=`
    <div class="border rounded-xl overflow-hidden">
      <button class="w-full flex items-center justify-between p-3 bg-gray-50 hover:bg-gray-100 text-left"
        onclick="this.nextElementSibling.classList.toggle('hidden')">
        <p class="text-sm font-medium">ข้อ ${row.item_no}: ${row.title}</p>
        <svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>
      </button>
      <div class="hidden p-3 border-t bg-white space-y-2">
        ${choiceHTML}
        ${flagHTML?`<div class="mt-2 bg-amber-50 rounded p-2">${flagHTML}</div>`:''}
      </div>
    </div>`;
  });
}

// ── 7. Workload Distribution Chart ────────────────────────────────────────
function renderWorkloadChart(){
  const ctx=document.getElementById('workload-chart');
  if(!ctx) return;
  if(_v2Charts.workload) _v2Charts.workload.destroy();
  _v2Charts.workload=new Chart(ctx,{
    type:'bar',
    data:{
      labels:workloadData.map(u=>u.unit.split(':')[0]),
      datasets:[
        {label:'เวลาเรียน (นาที)',data:workloadData.map(u=>u.duration_min),backgroundColor:'#3b82f666',borderColor:'#3b82f6',borderWidth:1,borderRadius:4,yAxisID:'y'},
        {label:'ชิ้นงานบ้าน',data:workloadData.map(u=>u.homework_count),backgroundColor:'#f59e0b99',borderColor:'#f59e0b',borderWidth:1,borderRadius:4,yAxisID:'y1'}
      ]
    },
    options:{
      responsive:true,maintainAspectRatio:false,
      plugins:{legend:{position:'bottom'}},
      scales:{
        y:{beginAtZero:true,title:{display:true,text:'นาที'},position:'left'},
        y1:{beginAtZero:true,title:{display:true,text:'ชิ้นงาน'},position:'right',grid:{drawOnChartArea:false}}
      }
    }
  });
  const maxHW=Math.max(...workloadData.map(u=>u.homework_count));
  const alert=document.getElementById('workload-alert');
  if(alert){
    const heavy=workloadData.filter(u=>u.homework_count>=10);
    if(heavy.length>0){
      alert.classList.remove('hidden');
      alert.textContent=`⚠️ ${heavy.map(u=>u.unit.split(':')[0]).join(', ')} มีภาระงานหนาแน่นสูง (${heavy.map(u=>u.homework_count+' ชิ้น').join(', ')}) — พิจารณาปรับเกลี่ยแผนการสอน`;
    }
  }
}

// ── 8. Knowledge Map SVG Tree ─────────────────────────────────────────────
function renderKnowledgeMap(){
  const svg=document.getElementById('knowledge-map-svg');
  if(!svg) return;
  const colors={pass:'#10b981',fail:'#ef4444',locked:'#9ca3af'};
  const textColors={pass:'#fff',fail:'#fff',locked:'#374151'};
  let html='';
  knowledgeMapData.forEach(node=>{
    node.prereqs.forEach(prereqId=>{
      const src=knowledgeMapData.find(n=>n.id===prereqId);
      if(src){
        html+=`<line x1="${src.x+50}" y1="${src.y+20}" x2="${node.x}" y2="${node.y+20}"
          stroke="#94a3b8" stroke-width="2" marker-end="url(#arrow)"/>`;
      }
    });
  });
  knowledgeMapData.forEach(node=>{
    const fill=colors[node.mastery];
    const tc=textColors[node.mastery];
    html+=`<g>
      <rect x="${node.x}" y="${node.y}" width="100" height="40" rx="8" fill="${fill}" stroke="${fill}" stroke-width="1.5"/>
      <text x="${node.x+50}" y="${node.y+14}" text-anchor="middle" fill="${tc}" font-size="10" font-weight="600">${node.id}</text>
      <text x="${node.x+50}" y="${node.y+28}" text-anchor="middle" fill="${tc}" font-size="10">${node.title}</text>
    </g>`;
  });
  svg.innerHTML=`<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
    <path d="M0,0 L0,6 L8,3 z" fill="#94a3b8"/></marker></defs>${html}`;
}

// ── 9. Behavioral Scatter Plot ────────────────────────────────────────────
function renderBehavioralScatter(){
  const ctx=document.getElementById('behavioral-scatter-chart');
  if(!ctx) return;
  if(_v2Charts.scatter) _v2Charts.scatter.destroy();
  const colorMap={guess:'#fbbf24',confused:'#ef4444',normal:'#3b82f6'};
  const datasets=[
    {label:'อาจเดา',backgroundColor:'#fbbf24cc',data:behavioralMetadata.filter(d=>d.flag==='guess').map(d=>({x:d.time_min,y:d.score_pct,r:5+d.attempts*2}))},
    {label:'สับสน',backgroundColor:'#ef4444cc',data:behavioralMetadata.filter(d=>d.flag==='confused').map(d=>({x:d.time_min,y:d.score_pct,r:5+d.attempts*2}))},
    {label:'ปกติ',backgroundColor:'#3b82f6cc',data:behavioralMetadata.filter(d=>d.flag==='normal').map(d=>({x:d.time_min,y:d.score_pct,r:5+d.attempts*2}))}
  ];
  _v2Charts.scatter=new Chart(ctx,{
    type:'bubble',
    data:{datasets},
    options:{
      responsive:true,maintainAspectRatio:false,
      plugins:{legend:{position:'bottom'},tooltip:{callbacks:{
        label:ctx=>`เวลา: ${ctx.raw.x} นาที · คะแนน: ${ctx.raw.y}% · พยายาม: ${Math.round((ctx.raw.r-5)/2)} ครั้ง`
      }}},
      scales:{
        x:{title:{display:true,text:'เวลาทำข้อสอบ (นาที)'},min:0},
        y:{title:{display:true,text:'คะแนน (%)'},min:0,max:100}
      }
    }
  });
}

// ── 10. Cross-Class Mastery Table ─────────────────────────────────────────
function renderCrossClassMastery(){
  const body=document.getElementById('cross-class-mastery-body');
  if(!body) return;
  body.innerHTML='';
  const fields=['m1_1','m1_2','m1_3','m2_1','program_normal','program_mep','program_ep'];
  crossClassMasteryData.forEach(row=>{
    const cells=fields.map(f=>{
      const v=row[f];
      const cls=v>=80?'text-emerald-600 font-bold':v>=60?'text-amber-600 font-semibold':'text-red-600 font-bold';
      return `<td class="text-center py-2 px-2 text-xs ${cls}">${v}%</td>`;
    }).join('');
    body.innerHTML+=`<tr class="border-t hover:bg-gray-50">
      <td class="py-2 px-3 text-sm font-medium">${row.title}</td>${cells}
    </tr>`;
  });
}

// ── 11. Qualitative AI Insight (returns HTML string) ──────────────────────
function renderQualitativeInsight(studentId){
  const data=studentAIAnalysis[studentId];
  if(!data) return `<div class="bg-gray-50 border border-gray-200 rounded-xl p-3 text-xs text-gray-400 italic">ยังไม่มีข้อมูล AI Insight สำหรับนักเรียนคนนี้</div>`;
  const block=(icon,titleTh,items,bgCls,textCls,borderCls)=>`
    <div class="${bgCls} border ${borderCls} rounded-lg p-3">
      <p class="text-xs font-semibold ${textCls} mb-2">${icon} ${titleTh}</p>
      <ul class="space-y-1">${items.map(i=>`<li class="text-xs text-gray-700 flex gap-1.5"><span class="${textCls}">•</span>${i}</li>`).join('')}</ul>
    </div>`;
  return `<div class="space-y-2">
    <p class="text-xs font-semibold text-indigo-700 mb-1">🤖 AI Qualitative Insight — วิเคราะห์เชิงคุณภาพรายบุคคล</p>
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
      ${block('💪','จุดแข็ง (Strengths)',data.strengths,'bg-emerald-50','text-emerald-700','border-emerald-200')}
      ${block('⚠️','จุดอ่อน (Weaknesses)',data.weaknesses,'bg-red-50','text-red-700','border-red-200')}
      ${block('💡','ข้อเสนอแนะ (Suggestions)',data.improvement_suggestions,'bg-blue-50','text-blue-700','border-blue-200')}
      ${block('🗺️','ขั้นตอนถัดไป (Next Steps)',data.next_steps,'bg-purple-50','text-purple-700','border-purple-200')}
    </div>
  </div>`;
}

// ── Hook into setAnalyticsPerspective to render new components ────────────
const _origSetPerspective=setAnalyticsPerspective;
setAnalyticsPerspective=function(perspective){
  _origSetPerspective(perspective);
  if(perspective==='classroom'){
    renderBloomHeatmap();
    renderRiskStudentList();
    renderAssessmentGap();
    renderOverTestingAlert();
    setTimeout(renderBloomCohortChart,100);
    renderDynamicGrouping();
  }else if(perspective==='grade'){
    renderAlignmentTable();
    renderRedZoneAggregate();
    renderItemAnalysisTable();
    renderDistractorAnalysis();
  }else if(perspective==='trend'){
    renderHakeGainTable();
    setTimeout(()=>{
      renderCrossSubjectChart();
      renderWorkloadChart();
      renderKnowledgeMap();
      renderBehavioralScatter();
      renderCrossClassMastery();
    },100);
  }
};

// ═══ CLASSROOM REPORT ═══════════════════════════════════════════════════════
function openClassroomReport(){
  const sel=document.getElementById('report-classroom-select');
  const classroom=sel?sel.value:'ม.1/1';
  window.open(`classroom-report.html?classroom=${encodeURIComponent(classroom)}`,'_blank');
}

function generateStudentNarrative(sp){
  // Lookup linked data
  const anonId='STD-'+sp.student_id.replace('std','').padStart('3','0');
  const assessmentItem=assessment_items.find(ai=>ai.id===sp.assessment_item_id)||assessment_items[0];
  const milestoneMap={formative:'Formative (ระหว่างภาค)',midterm:'กลางภาค',summative:'ปลายภาค',final:'ปลายภาค'};
  const milestoneTh=milestoneMap[assessmentItem.milestone_type]||assessmentItem.milestone_type||'ข้อสอบ';

  // Bloom pass/fail analysis from questionScores + learning_objectives
  const bloomPass=[];
  const bloomFail=[];
  const failedLOs=[];
  const failedQuestions=[];

  if(sp.questionScores){
    sp.questionScores.forEach(qs=>{
      const q=assessmentItem.questions?assessmentItem.questions.find(q=>q.id===qs.questionId):null;
      if(!q) return;
      const lo=q.linkedObjectiveId?learning_objectives.find(l=>l.id===q.linkedObjectiveId):null;
      const passed=qs.score>=qs.maxScore*0.8;
      if(lo){
        if(passed){
          if(!bloomPass.includes(lo.bloom_taxonomy_level)) bloomPass.push(lo.bloom_taxonomy_level);
        } else {
          if(!bloomFail.includes(lo.bloom_taxonomy_level)) bloomFail.push(lo.bloom_taxonomy_level);
          if(!failedLOs.find(f=>f.id===lo.id)) failedLOs.push(lo);
          failedQuestions.push({q,qs,lo});
        }
      }
    });
  }

  // Fallback from strengths/weaknesses data
  const passLevels=bloomPass.length>0
    ? bloomPass.map(l=>BLOOM_TH[l]||l).join('และ')
    : (sp.strengths&&sp.strengths.length>0 ? 'Remember และ Understand' : 'ระดับพื้นฐาน');

  // Find remediation group matches
  const matchGroups=remediationGroups.filter(g=>
    failedLOs.some(lo=>lo.id===g.objective_id)||(bloomFail.includes(g.bloom_gap))
  );
  const peerCount=matchGroups.length>0
    ? matchGroups.reduce((sum,g)=>sum+g.students.length,0)-1
    : 3;
  const groupTopic=matchGroups.length>0?matchGroups[0].topic:'ซ่อมเสริมวัตถุประสงค์ที่ตกเกณฑ์';

  // Failed LO details
  let failedDetail='';
  if(failedLOs.length>0){
    const lo=failedLOs[0];
    const lp=lesson_plans.find(l=>l.id===lo.lesson_plan_id);
    const unitStr=lp?`แผนการสอนหน่วยที่ ${lp.unit_number} (${lp.unit_title})`:'แผนการสอน';
    const bloomTh=BLOOM_TH[lo.bloom_taxonomy_level]||lo.bloom_taxonomy_level;
    const posStr=lo.position_in_lesson?`ข้อที่ ${lo.position_in_lesson} `:'';
    const fq=failedQuestions.find(fq=>fq.lo.id===lo.id);
    const qDetail=fq?` เนื่องจากทำข้อสอบข้อที่ ${fq.q.text.substring(0,20)}… ผิด`:'';
    const timeDetail=sp.time_taken_minutes>35?` และใช้เวลาคิดไปถึง ${sp.time_taken_minutes} นาทีแต่ก็ยังไม่ผ่านเกณฑ์`:'';
    failedDetail=` แต่ตกเกณฑ์ในวัตถุประสงค์${posStr}เรื่อง"${lo.title}" ในระดับ${bloomTh} (${lo.bloom_taxonomy_level.charAt(0).toUpperCase()+lo.bloom_taxonomy_level.slice(1)}) ของ${unitStr}${qDetail}${timeDetail}`;
  } else if(sp.weaknesses&&sp.weaknesses.length>0){
    failedDetail=` แต่ยังมีจุดบกพร่องในเรื่อง${sp.weaknesses[0]}`;
  }

  // Remediation recommendation
  const remediationStr=peerCount>0&&peerCount<30
    ? ` แนะนำให้ครูจัดกลุ่ม${anonId}เข้าซ่อมเสริมร่วมกับเพื่อนอีก ${peerCount} คนในห้องที่พบปัญหาระดับเดียวกัน (กลุ่ม: ${groupTopic})`
    : ` แนะนำให้ครูจัดโปรแกรมซ่อมเสริมเฉพาะบุคคล`;

  const perfMap={excellent:'ดีเยี่ยม',good:'ดี',satisfactory:'พอใช้',needs_improvement:'ต้องปรับปรุง',unsatisfactory:'ไม่ผ่าน'};
  const perfTh=perfMap[sp.performance_level]||sp.performance_level;

  return `${anonId} ได้คะแนนรวม ${sp.percentage}% (ระดับ: ${perfTh}) ในข้อสอบ${milestoneTh} เมื่อเจาะลึกดูความสัมพันธ์ SRO (kru_sro_relationships) พบว่าผ่านเกณฑ์ระดับ${passLevels}${bloomPass.length>0?` ได้ดี`:''}${failedDetail}${remediationStr}`;
}

// Auto-init all blueprint components on DOMContentLoaded
document.addEventListener('DOMContentLoaded',()=>{
  setTimeout(()=>{
    // V1 components
    renderBloomHeatmap();
    renderRiskStudentList();
    renderAlignmentTable();
    renderRedZoneAggregate();
    renderHakeGainTable();
    // V2 Tab 1
    renderAssessmentGap();
    renderOverTestingAlert();
    renderBloomCohortChart();
    renderDynamicGrouping();
    // V2 Tab 2
    renderItemAnalysisTable();
    renderDistractorAnalysis();
  },500);
});

// ═══ INIT ═══════════════════════════════════════════════════
renderCards();

