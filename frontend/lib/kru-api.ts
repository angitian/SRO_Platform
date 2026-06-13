import { postgresApi } from "./api";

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
  getClassrooms: () =>
    postgresApi.get('kru/classrooms'),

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
  }) =>
    postgresApi.post('kru/extract', payload),

  // ── Document upload ──
  uploadDocument: (formData: FormData) =>
    postgresApi.post('documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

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

  // ── Lesson plans ──
  getLessonPlans: (academicContextId?: string) =>
    postgresApi.get('kru/lesson-plans', {
      params: academicContextId ? { academic_context_id: academicContextId } : undefined,
    }),

  // ── Assessment items ──
  getAssessmentItems: (lessonPlanId?: string) =>
    postgresApi.get('kru/assessment-items', {
      params: lessonPlanId ? { lesson_plan_id: lessonPlanId } : undefined,
    }),

  // ── Learning objectives ──
  getLearningObjectives: (lessonPlanId?: string) =>
    postgresApi.get('kru/learning-objectives', {
      params: lessonPlanId ? { lesson_plan_id: lessonPlanId } : undefined,
    }),

  // ── Documents ──
  getDocuments: (projectId?: string) =>
    postgresApi.get('documents', {
      params: projectId ? { project_id: projectId } : undefined,
    }),
};
