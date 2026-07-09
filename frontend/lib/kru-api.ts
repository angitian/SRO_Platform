import { postgresApi } from "./api";

export interface BulkStudentItem {
  anonymized_id: string;
  encrypted_name: string;
  encrypted_student_id: string;
  classroom_id: string;
  encryption_key_version: number;
}

export interface CurriculumAlignmentItem {
  strand: string | null;
  standard_code: string | null;
  standard_title: string | null;
  indicator_ids: string[];
  indicator_texts: string[];
}

export interface ScannedObjective {
  objective_text: string;
  bloom_level: string;
  confidence_score: number;
}

export interface ScannedAssessment {
  assessment_name: string;
  assessment_type: string;
  tool_type: string;
  max_score: number;
}

export interface FullScanMetadata {
  subject_area: string | null;
  grade_label: string | null;
  grade_level: number | null;
  academic_level: string | null;
  academic_year: string | null;
  semester: string | null;
  unit_number: number | null;
  lesson_number: number | null;
  unit_title: string | null;
  lesson_title: string | null;
  suggested_standard_codes: string[];
  suggested_indicator_numbers: string[];
  wave_used: number;
  confidence: Record<string, number>;
  overall_confidence: number;
  missing_fields: string[];
  message: string;
  curriculum_alignment: CurriculumAlignmentItem | null;
  learning_objectives: ScannedObjective[];
  assessments: ScannedAssessment[];
  teaching_methods: string[];
  activities: string[];
  resources_needed: string[];
  duration_minutes: number | null;
}

export interface AssociatedObject {
  type: 'image' | 'equation';
  id: string;
}

export interface ScannedExamItem {
  question_number: number;
  question_text: string;
  question_body?: string;
  question_body_hash?: string;
  choices: Record<string, string>;
  choices_reference?: string | null;
  correct_answer: string | null;
  question_type: string;
  difficulty_level: number;
  bloom_level: string | null;
  cognitive_demand: string;
  max_score: number;
  suggested_indicator: string | null;
  confidence_score: number;
  associated_objects?: AssociatedObject[];
  confidence?: string;
}

export interface LLMUsage {
  prompt_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  estimated_cost_thb: number;
}

export interface TaxonomyResultItem {
  question_no: string | null;
  question_body_hash: string;
  bloom_level: string;
  obec_indicators: string[];
  source: string;
}

export interface AnalyzeTaxonomyResponse {
  batch_id: string;
  total_questions: number;
  cache_hits: number;
  cache_misses: number;
  results: TaxonomyResultItem[];
  estimated_cost_usd: number;
  estimated_cost_thb: number;
}

export interface LLMUsageSummaryResponse {
  total_requests: number;
  total_prompt_tokens: number;
  total_output_tokens: number;
  total_tokens: number;
  total_cost_usd: number;
  total_cost_thb: number;
  by_task_type: Record<string, { requests: number; tokens: number; cost_usd: number }>;
  by_provider: Record<string, { requests: number; tokens: number; cost_usd: number }>;
  recent_requests: Array<Record<string, any>>;
}

export interface AssessmentScanResponse {
  subject_area: string | null;
  grade_label: string | null;
  grade_level: number | null;
  academic_level: string | null;
  academic_year: string | null;
  semester: string | null;
  unit_title: string | null;
  exam_title: string | null;
  total_items: number;
  exam_items: ScannedExamItem[];
  wave_used: number;
  llm_metadata_refined: boolean;
  confidence: Record<string, number>;
  overall_confidence: number;
  missing_fields: string[];
  message: string;
  curriculum_alignment: CurriculumAlignmentItem | null;
  is_exam_file?: boolean;
}

export const kruApi = {
  // ── Analytics endpoints ──
  getHardStats: (courseId: string) =>
    postgresApi.get(`/analytics/hard-stats/${courseId}`),

  getBloomHeatmap: (courseId: string) =>
    postgresApi.get(`/analytics/bloom-heatmap/${courseId}`),

  getCurriculumAlignment: (courseId: string) =>
    postgresApi.get(`/analytics/curriculum-alignment/${courseId}`),

  getAssessmentGap: (courseId: string) =>
    postgresApi.get(`/analytics/assessment-gap/${courseId}`),

  getKnowledgeMap: (courseId: string) =>
    postgresApi.get(`/analytics/knowledge-map/${courseId}`),

  getBehavioralScatter: (assessmentId: string) =>
    postgresApi.get(`/analytics/behavioral-scatter/${assessmentId}`),

  // ── KRU data endpoints ──
  getAssessments: (courseId?: string) =>
    postgresApi.get('kru/assessments', {
      params: courseId ? { course_id: courseId } : undefined,
    }),

  getStudentPerformances: (courseId?: string) =>
    postgresApi.get('kru/student-performances', {
      params: courseId ? { lesson_plan_id: courseId } : undefined,
    }),

  bulkCreatePerformances: (payload: { items: any[] }) =>
    postgresApi.post('student-performances/bulk', payload),

  // ── OBEC curriculum endpoints ──
  getOBECIndicators: (subject: string, grade: string, year?: number, search?: string, strand?: string) =>
    postgresApi.get('curriculum/obec/indicators', {
      params: { subject, grade, year, search, strand },
    }),

  getOBECStrands: (subject: string, grade: string, year?: number) =>
    postgresApi.get('curriculum/obec/strands', {
      params: { subject, grade, year },
    }),

  analyzeExam: (formData: FormData) =>
    postgresApi.post('kru/exam-analyze', formData),

  scanAssessmentWave2: (
    formData: FormData,
    documentId?: string,
    lessonPlanId?: string
  ) => {
    if (documentId) formData.append('document_id', documentId);
    if (lessonPlanId) formData.append('lesson_plan_id', lessonPlanId);
    return postgresApi.post('kru/scan-assessment-wave2', formData, {
      timeout: 120000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // ── Lesson plan extraction ──
  extractLessonPlan: (payload: {
    document_id: string;
    academic_context_id: string;
    lesson_title?: string;
    subject_area?: string;
    academic_level?: string;
    duration_minutes?: number;
    obec_strand_name?: string;
    obec_standard_codes?: string[];
    obec_indicator_ids?: string[];
    obec_curriculum_year?: number;
    pre_scanned_objectives?: ScannedObjective[];
    pre_scanned_assessments?: ScannedAssessment[];
    pre_scanned_teaching_methods?: string[];
    pre_scanned_activities?: string[];
    pre_scanned_resources_needed?: string[];
    pre_scanned_duration_minutes?: number;
    unit_title?: string;
    unit_number?: number;
    lesson_number?: number;
  }) =>
    postgresApi.post('kru/extract', payload),

  // ── Document upload ──
  uploadDocument: (formData: FormData) =>
    postgresApi.post('documents/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  // ── Smart metadata scan (2-Wave Adaptive Chunking) ──
  scanMetadata: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return postgresApi.post('kru/scan-metadata', fd, {
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // ── Assessment scan (Smart Preview) ──
  scanAssessment: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return postgresApi.post('kru/scan-assessment', fd, {
      timeout: 30000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // ── Academic context ──
  getAcademicContexts: (params?: {
    academic_year?: string;
    semester?: string;
    subject_area?: string;
    academic_level?: string;
    grade_level?: string;
  }) =>
    postgresApi.get('kru/academic-contexts', {
      params,
    }),

  createAcademicContext: (payload: {
    name: string;
    academic_level: string;
    subject_area: string;
    grade_level?: number;
    semester?: string;
    academic_year?: string;
    class_size?: number;
    curriculum_standards?: string[];
  }) =>
    postgresApi.post('kru/academic-contexts', payload),

  updateAcademicContext: (id: string, payload: {
    name?: string;
    academic_level?: string;
    subject_area?: string;
    grade_level?: number;
    semester?: string;
    academic_year?: string;
    class_size?: number;
    curriculum_standards?: string[];
    language_of_instruction?: string;
  }) =>
    postgresApi.patch(`kru/academic-contexts/${id}`, payload),

  deleteAcademicContext: (id: string) =>
    postgresApi.delete(`kru/academic-contexts/${id}`),

  // ── Students (encrypted) ──
  getStudentsByClassroom: (classroomId: string) =>
    postgresApi.get('kru/students', {
      params: { classroom_id: classroomId },
    }),

  updateStudent: (id: string, payload: { encrypted_name?: string; encrypted_student_id?: string }) =>
    postgresApi.patch(`kru/students/${id}`, payload),

  deleteStudent: (id: string) =>
    postgresApi.delete(`kru/students/${id}`),

  bulkCreateStudents: (payload: { items: BulkStudentItem[] }) =>
    postgresApi.post('kru/students/bulk', payload),

  // ── Classrooms (V2.8) ──
  createClassroom: (payload: {
    name: string;
    grade_level: number;
    semester: string;
    academic_year: string;
    class_size?: number;
  }) =>
    postgresApi.post('kru/classrooms', payload),

  getClassrooms: (params?: { academic_year?: string; semester?: string }) =>
    postgresApi.get('kru/classrooms', { params }),

  updateClassroom: (id: string, payload: {
    name?: string;
    grade_level?: number;
    semester?: string;
    academic_year?: string;
    class_size?: number;
  }) =>
    postgresApi.patch(`kru/classrooms/${id}`, payload),

  deleteClassroom: (id: string) =>
    postgresApi.delete(`kru/classrooms/${id}`),

  // ── Lesson plans ──
  getLessonPlans: (academicContextId?: string) =>
    postgresApi.get('kru/lesson-plans', {
      params: academicContextId ? { academic_context_id: academicContextId } : undefined,
    }),

  // ── Assessment items ──
  getAssessmentItems: (lessonPlanId?: string, documentId?: string, academicContextId?: string) =>
    postgresApi.get('kru/assessment-items', {
      params: {
        ...(lessonPlanId ? { lesson_plan_id: lessonPlanId } : {}),
        ...(documentId ? { document_id: documentId } : {}),
        ...(academicContextId ? { academic_context_id: academicContextId } : {}),
      },
    }),

  bulkCreateAssessmentItems: (payload: {
    lesson_plan_id: string;
    academic_context_id?: string;
    document_id?: string;
    items: Array<{
      title: string;
      question_text?: string;
      question_type?: string;
      options?: string[];
      correct_answer?: string;
      assessment_type: string;
      max_points?: number;
      difficulty_level?: string;
      cognitive_demand?: string;
      assessed_skills?: string[];
      curriculum_standards?: string[];
      position_in_lesson?: number;
    }>;
  }) =>
    postgresApi.post('kru/assessment-items/bulk', payload),

  // ── Learning objectives ──
  getLearningObjectives: (lessonPlanId?: string) =>
    postgresApi.get('kru/learning-objectives', {
      params: lessonPlanId ? { lesson_plan_id: lessonPlanId } : undefined,
    }),

  // ── Documents ──
  getDocuments: (projectId?: string, size?: number) =>
    postgresApi.get('documents/', {
      params: { ...(projectId && typeof projectId === 'string' ? { project_id: projectId } : {}), ...(size ? { size } : {}) },
    }),

  deleteDocument: (id: string) =>
    postgresApi.delete(`documents/${id}`),

  updateDocument: (id: string, payload: { status?: string; [key: string]: any }) =>
    postgresApi.put(`documents/${id}`, payload),

  verifyLessonPlan: (id: string) =>
    postgresApi.put(`kru/lesson-plans/${id}/verify`, {}),

  reExtractLessonPlan: (id: string) =>
    postgresApi.post(`kru/lesson-plans/${id}/re-extract`, {}),

  deleteLessonPlan: (id: string) =>
    postgresApi.delete(`kru/lesson-plans/${id}`),

  // ── Schema v1.2 — Exam Ingestion Pipeline ──
  attachImage: (itemId: string, payload: {
    parent_image_b64?: string;
    parent_image_url?: string;
    parent_context_type?: string;
  }) =>
    postgresApi.patch(`kru/assessment-items/${itemId}/attach-image`, payload),

  analyzeTaxonomy: (batchId: string, forceRefresh?: boolean) =>
    postgresApi.post(`kru/assessment-items/${batchId}/analyze-taxonomy`, {
      force_refresh: forceRefresh ?? false,
    }),

  getLLMUsageSummary: (days?: number) =>
    postgresApi.get('kru/llm-usage-summary', {
      params: days ? { days } : undefined,
    }),
};
