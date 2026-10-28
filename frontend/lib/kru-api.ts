import { postgresApi, publicApi } from "./api";

export interface BulkStudentItem {
  anonymized_id: string;
  encrypted_name: string;
  encrypted_student_id: string;
  classroom_id: string;
  encryption_key_version: number;
}

// ── Term Summary types (end-of-term AI executive report) ──
export interface TermSummaryRequest {
  course_id: string;
  academic_year?: string | null;
  semester?: string | null;
  class_id?: string | null;
}

export interface TermSummaryQuery {
  course_id: string;
  academic_year?: string | null;
  semester?: string | null;
  class_id?: string | null;
}

export interface TermSummaryStrength {
  title?: string;
  description?: string;
}

export interface TermSummaryGap {
  indicator?: string;
  description?: string;
}

export interface TermSummaryAction {
  action?: string;
}

export interface TermSummaryRemedial {
  topic?: string;
  focus?: string;
}

export interface TermSummaryPayload {
  summary: {
    overall_narrative: string;
    strengths: TermSummaryStrength[];
    critical_gaps: TermSummaryGap[];
    pa_action_plan: TermSummaryAction[];
    remedial_suggestions: TermSummaryRemedial[];
    usage_metadata?: Record<string, any>;
    provider?: string;
    _error?: string;
  };
  meta: {
    report_id: string;
    course_id: string;
    course_name?: string | null;
    subject_area?: string | null;
    grade_level?: number | null;
    academic_level?: string | null;
    semester?: string | null;
    academic_year?: string | null;
    class_id?: string | null;
    class_name?: string | null;
    total_students: number;
    assessment_count: number;
    class_mean: number;
    class_sd: number;
    pass_rate: number;
    grade_distribution: { high: number; medium: number; low: number };
    red_zone_count: number;
    indicator_mastery: Array<{ code: string; avg_p: number; item_count: number; bloom?: string | null; struggling: boolean }>;
    bloom_mastery: Array<{ bloom: string; avg_p: number; item_count: number }>;
    last_evaluated_at?: string | null;
    generated_at?: string | null;
  };
  students?: TermSummaryStudent[];
}

export interface TermSummaryStudent {
  anonymized_id: string;
  student_no: number | null;
  student_name: string;
  avg_pct: number;
  assessment_count: number;
  status: "high" | "medium" | "low";
  indicator_mastery: Array<{ code: string; pct: number; correct: number; total: number }>;
  bloom_mastery: Array<{ bloom: string; pct: number; passed: boolean }>;
  feedback: {
    behavioral_strength?: string | null;
    behavioral_weakness?: string | null;
    wpa_individual_plan?: string | null;
  } | null;
}

export interface CurriculumAlignmentItem {
  strand: string | null;
  standard_code: string | null;
  standard_title: string | null;
  curriculum_year: number | null;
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
  // P9: dataset provenance (populated when project_id is passed to scan-metadata)
  document_id?: string | null;
  oversized_warning?: boolean;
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
  getHardStats: (courseId: string, classrooms?: string[]) =>
    postgresApi.get(`/analytics/hard-stats/${courseId}`, {
      params: classrooms?.length ? { classrooms: classrooms.join(",") } : {},
    }),

  getBloomHeatmap: (courseId: string, classrooms?: string[], dimension?: string, bloomDomain?: string) =>
    postgresApi.get(`/analytics/bloom-heatmap/${courseId}`, {
      params: {
        ...(classrooms?.length ? { classrooms: classrooms.join(",") } : {}),
        ...(dimension ? { dimension } : {}),
        ...(bloomDomain ? { bloom_domain: bloomDomain } : {}),
      },
    }),

  getCurriculumAlignment: (courseId: string) =>
    postgresApi.get(`/analytics/curriculum-alignment/${courseId}`),

  getAssessmentGap: (courseId: string, exams?: string[]) =>
    postgresApi.get(`/analytics/assessment-gap/${courseId}`, {
      params: { ...(exams?.length ? { exams: exams.join(",") } : {}), _t: Date.now() },
      headers: { 'X-Cache': 'false' },
    }),

  getItemAnalysis: (courseId: string, exams?: string[]) =>
    postgresApi.get(`/analytics/item-analysis/${courseId}`, {
      params: { ...(exams?.length ? { exams: exams.join(",") } : {}), _t: Date.now() },
      headers: { 'X-Cache': 'false' },
    }),

  getBloomMismatch: (courseId: string, exams?: string[]) =>
    postgresApi.get(`/analytics/bloom-mismatch/${courseId}`, {
      params: { ...(exams?.length ? { exams: exams.join(",") } : {}), _t: Date.now() },
      headers: { 'X-Cache': 'false' },
    }),

  getDistractorAnalysis: (courseId: string, exams?: string[]) =>
    postgresApi.get(`/analytics/distractor-analysis/${courseId}`, {
      params: { ...(exams?.length ? { exams: exams.join(",") } : {}), _t: Date.now() },
      headers: { 'X-Cache': 'false' },
    }),

  getKnowledgeMap: (courseId: string) =>
    postgresApi.get('/analytics/knowledge-map', {
      params: { academic_context_id: courseId, _t: Date.now() },
      timeout: 30000,
      headers: { 'X-Cache': 'false' },
    }),

  getBehavioralScatter: (assessmentId: string) =>
    postgresApi.get(`/analytics/behavioral-scatter/${assessmentId}`),

  getWeeklyTrends: (courseId: string, classrooms?: string[], dimension?: string) =>
    postgresApi.get(`/analytics/weekly-trends/${courseId}`, {
      params: {
        ...(classrooms?.length ? { classrooms: classrooms.join(",") } : {}),
        ...(dimension ? { dimension } : {}),
      },
    }),

  getBloomCohort: (courseId: string, classrooms?: string[], dimension?: string, bloomDomain?: string) =>
    postgresApi.get(`/analytics/bloom-cohort/${courseId}`, {
      params: {
        ...(classrooms?.length ? { classrooms: classrooms.join(",") } : {}),
        ...(dimension ? { dimension } : {}),
        ...(bloomDomain ? { bloom_domain: bloomDomain } : {}),
      },
    }),

  getRedZone: (courseId: string, classrooms?: string[], dimension?: string) =>
    postgresApi.get(`/analytics/red-zone/${courseId}`, {
      params: {
        ...(classrooms?.length ? { classrooms: classrooms.join(",") } : {}),
        ...(dimension ? { dimension } : {}),
      },
    }),

  getRemediationGroups: (courseId: string, classrooms?: string[], dimension?: string) =>
    postgresApi.get(`/analytics/remediation-groups/${courseId}`, {
      params: {
        ...(classrooms?.length ? { classrooms: classrooms.join(",") } : {}),
        ...(dimension ? { dimension } : {}),
      },
    }),

  getHakeGain: (
    courseId: string,
    classrooms?: string[],
    dimension?: string,
    subjectId?: string,
    preExamSetId?: string,
    postExamSetId?: string,
  ) =>
    postgresApi.get(`/analytics/hake-gain/${courseId}`, {
      params: {
        ...(classrooms?.length ? { classrooms: classrooms.join(",") } : {}),
        ...(dimension ? { dimension } : {}),
        ...(subjectId ? { subject_id: subjectId } : {}),
        ...(preExamSetId ? { pre_exam_set_id: preExamSetId } : {}),
        ...(postExamSetId ? { post_exam_set_id: postExamSetId } : {}),
      },
    }),

  // ── KRU data endpoints ──
  getAssessments: (courseId?: string) =>
    postgresApi.get('kru/assessments', {
      params: courseId ? { course_id: courseId } : undefined,
    }),

  getStudentPerformances: (courseId?: string, options?: { academicContextId?: string; size?: number; page?: number }) =>
    postgresApi.get('kru/student-performances', {
      params: {
        ...(courseId ? { lesson_plan_id: courseId } : {}),
        ...(options?.academicContextId ? { academic_context_id: options.academicContextId } : {}),
        ...(options?.size ? { size: options.size } : {}),
        ...(options?.page ? { page: options.page } : {}),
      },
    }),

  bulkCreatePerformances: (payload: { items: any[] }) =>
    postgresApi.post('student-performances/bulk', payload),

  // ── OBEC curriculum endpoints ──
  getOBECIndicators: (subject: string, grade: string, year?: number, search?: string, strand?: string) =>
    postgresApi.get('curriculum/obec/indicators', {
      params: { subject, grade, year, search, strand },
    }),

  getOBECIndicatorsByIds: (indicatorIds: string[]) =>
    postgresApi.get('curriculum/obec/indicators', {
      params: { indicator_ids: indicatorIds.join(",") },
    }),

  getOBECStrands: (subject: string, grade: string, year?: number) =>
    postgresApi.get('curriculum/obec/strands', {
      params: { subject, grade, year },
    }),

  analyzeExam: (formData: FormData) =>
    postgresApi.post('kru/exam-analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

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

  // ── HITL: item edit + review finalize (P4) ──
  updateAssessmentItem: (itemId: string, payload: Record<string, unknown>) =>
    postgresApi.patch(`kru/assessment-items/${itemId}`, payload),

  finalizeAssessmentItem: (itemId: string, status: string) =>
    postgresApi.post(`kru/assessment-items/${itemId}/finalize-review`, { status }),

  batchFinalizeAssessmentItems: (itemIds: string[]) =>
    postgresApi.post('kru/assessment-items/batch-finalize-review', itemIds),

  finalizeLessonPlan: (lessonPlanId: string, status: string) =>
    postgresApi.post(`kru/lesson-plans/${lessonPlanId}/finalize-review`, { status }),

  // ── Lesson plan extraction ──
  extractLessonPlan: (payload: {
    document_id: string;
    academic_context_id: string;
    classroom_id?: string;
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
    postgresApi.post('kru/extract', payload, {
      // V2.x: extraction request goes through the proxy chain and can exceed
      // the default 15s postgresApi timeout for large documents. Match the
      // generous timeout used by other AI-heavy endpoints (generateAINarrative
      // uses 90s; we use 120s to be safe for big lesson-plan PDFs).
      timeout: 120000,
    }),

  // ── Document upload ──
  uploadDocument: (formData: FormData) =>
    postgresApi.post('documents/upload', formData, {
      // V2.x: file transfer through browser → nginx → Next.js → backend can
      // exceed the default 15s timeout for larger lesson-plan/exam PDFs.
      timeout: 120000,
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  // ── Smart metadata scan (2-Wave Adaptive Chunking) ──
  // P9: projectId optional — when provided, the backend persists the raw
  // document and returns document_id so the caller can reuse it (avoids
  // creating a duplicate upload in the subsequent extract step).
  scanMetadata: (file: File, projectId?: string) => {
    const fd = new FormData();
    fd.append("file", file);
    if (projectId) fd.append("project_id", projectId);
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
  // Send ``classroom_id`` for UUID values (resolved precisely to that
  // classroom) and ``classroom_name`` for legacy name tokens (e.g. "ป.2/1"
  // or academic-context UUIDs that don't match a Classroom row, which the
  // backend resolves via name and falls back to all-teacher students).
  getStudentsByClassroom: (classroomNameOrId: string) =>
    postgresApi.get('kru/students', {
      params: /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(classroomNameOrId)
        ? { classroom_id: classroomNameOrId }
        : { classroom_name: classroomNameOrId },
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

  // V2.x: find-or-create AcademicContext (+ Project) bound to a Classroom.
  // Used by the workspace when a classroom-backed course card is opened so
  // lesson-plan upload (which requires academic_context_id + project) works.
  resolveClassroomAcademicContext: (classroomId: string) =>
    postgresApi.post(`kru/classrooms/${classroomId}/academic-context`),

  // ── Lesson plans ──
  getLessonPlans: (academicContextId?: string, classroomId?: string) =>
    postgresApi.get('kru/lesson-plans', {
      params: {
        ...(academicContextId ? { academic_context_id: academicContextId } : {}),
        ...(classroomId ? { classroom_id: classroomId } : {}),
        _t: Date.now(),
      },
      headers: { 'X-Cache': 'false' },
    }),

  // P16-audit (data-browser): download the original uploaded file for a
  // document (lesson plan / exam). Returns a Blob for the caller to turn
  // into a download link. Backend enforces project ownership.
  getOriginalDocument: (documentId: string) =>
    postgresApi.get(`kru/documents/${documentId}/original`, {
      responseType: 'blob',
      timeout: 60000,
    }),

  // ── Assessment items ──
  getAssessmentItems: (lessonPlanId?: string, documentId?: string, academicContextId?: string, sourceType?: string) =>
    postgresApi.get('kru/assessment-items', {
      params: {
        ...(lessonPlanId ? { lesson_plan_id: lessonPlanId } : {}),
        ...(documentId ? { document_id: documentId } : {}),
        ...(academicContextId ? { academic_context_id: academicContextId } : {}),
        ...(sourceType ? { source_type: sourceType } : {}),
        _t: Date.now(),
      },
      headers: { 'X-Cache': 'false' },
    }),


  bulkCreateAssessmentItems: (payload: {
    lesson_plan_id: string;
    academic_context_id?: string;
    classroom_id?: string;
    document_id?: string;
    source_type?: string;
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
      params: {
        ...(lessonPlanId ? { lesson_plan_id: lessonPlanId } : {}),
        _t: Date.now(),
      },
      headers: { 'X-Cache': 'false' },
    }),

  // ── Documents ──
  getDocuments: (projectId?: string, size?: number, isExam?: boolean) =>
    postgresApi.get('documents', {
      params: { ...(projectId && typeof projectId === 'string' ? { project_id: projectId } : {}), ...(size ? { size } : {}), ...(isExam !== undefined ? { is_exam: isExam } : {}), _t: Date.now() },
      headers: { 'X-Cache': 'false' },
    }),

  deleteDocument: (id: string) =>
    postgresApi.delete(`documents/${id}`),

  updateDocument: (id: string, payload: { status?: string; [key: string]: any }) =>
    postgresApi.put(`documents/${id}`, payload),

  // P9: PDPA opt-in for using a document in model fine-tuning.
  // Backend logs to teacher_consents for audit.
  setDocumentConsent: (id: string, consent: boolean) => {
    const fd = new FormData();
    fd.append("consent", String(consent));
    return postgresApi.put(`documents/${id}/consent`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  verifyLessonPlan: (id: string) =>
    postgresApi.put(`kru/lesson-plans/${id}/verify`, {}),

  updateLessonPlan: (id: string, payload: {
    title?: string;
    description?: string;
    unit_number?: number;
    unit_title?: string;
    lesson_number?: number;
    duration_minutes?: number;
    teaching_methods?: string[];
    teaching_materials?: string[];
    resources_needed?: string[];
    homework_assignment?: string;
    subject_area?: string;
    grade_level?: number;
    obec_strand_name?: string;
    obec_standard_codes?: string[];
    obec_indicator_ids?: string[];
    sections?: Array<{
      section_key: string;
      section_type?: string;
      title?: string;
      content_markdown: string;
      order?: number;
    }>;
    objectives?: Array<{
      id?: string;
      title: string;
      description?: string;
      bloom_taxonomy_level: string;
      difficulty_level?: number;
    }>;
    assessments?: Array<{
      id?: string;
      title: string;
      assessment_type: string;
      question_type?: string;
      max_points?: number;
    }>;
  }) =>
    postgresApi.put(`kru/lesson-plans/${id}`, payload),

  reExtractLessonPlan: (id: string) =>
    postgresApi.post(`kru/lesson-plans/${id}/re-extract`, {}),

  getExtractedText: (lessonPlanId: string) =>
    postgresApi.get(`kru/lesson-plans/${lessonPlanId}/extracted-text`),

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

  // ── Score extraction & analytics ──
  getExamBatches: (courseId?: string) =>
    postgresApi.get('kru/scores/exam-batches', {
      params: courseId ? { course_id: courseId } : undefined,
    }),

  previewScores: (
    file: File,
    encryptionKey: string,
    classroomId?: string,
    assessmentId?: string,
    examBatchId?: string,
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    if (classroomId) fd.append("classroom_id", classroomId);
    fd.append("encryption_key", encryptionKey);
    if (assessmentId) fd.append("assessment_id", assessmentId);
    if (examBatchId) fd.append("exam_batch_id", examBatchId);
    return postgresApi.post('kru/scores/preview', fd, {
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  downloadScoreTemplate: (
    classroomId: string,
    encryptionKey: string,
    examBatchId?: string,
    documentId?: string,
  ) => {
    const fd = new FormData();
    fd.append("classroom_id", classroomId);
    fd.append("encryption_key", encryptionKey);
    if (examBatchId) fd.append("exam_batch_id", examBatchId);
    if (documentId) fd.append("document_id", documentId);
    return postgresApi.post('kru/scores/template', fd, {
      responseType: 'blob',
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  uploadScores: (
    file: File,
    encryptionKey: string,
    overrides?: Record<string, string>,
    classroomId?: string,
    assessmentId?: string,
    academicYear?: string,
    examBatchId?: string,
    itemColumnMappings?: Record<string, string>,
    title?: string,
    academicContextId?: string,
    assessmentType?: string,
    examDate?: string,
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    if (classroomId) fd.append("classroom_id", classroomId);
    fd.append("encryption_key", encryptionKey);
    if (assessmentId) fd.append("assessment_id", assessmentId);
    if (examBatchId) fd.append("exam_batch_id", examBatchId);
    if (academicYear) fd.append("academic_year", academicYear);
    if (title) fd.append("title", title);
    if (academicContextId) fd.append("academic_context_id", academicContextId);
    if (assessmentType) fd.append("assessment_type", assessmentType);
    if (examDate) fd.append("exam_date", examDate);
    if (overrides && Object.keys(overrides).length > 0) {
      fd.append("mapping_overrides", JSON.stringify(overrides));
    }
    if (itemColumnMappings && Object.keys(itemColumnMappings).length > 0) {
      fd.append("item_column_mappings", JSON.stringify(itemColumnMappings));
    }
    return postgresApi.post('kru/scores/upload', fd, {
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // P14-followup: upload scores from the web paste-grid (no Excel file).
  // scoresJson is a JSON string: [{"student_id":"<uuid>","scores":[2,3,...]}, ...]
  uploadScoresJson: (
    scoresJson: string,
    encryptionKey: string,
    classroomId: string,
    examBatchId?: string,
    title?: string,
    assessmentType?: string,
    examDate?: string,
    academicYear?: string,
    academicContextId?: string,
  ) => {
    const fd = new FormData();
    fd.append("scores_json", scoresJson);
    fd.append("encryption_key", encryptionKey);
    fd.append("classroom_id", classroomId);
    if (examBatchId) fd.append("exam_batch_id", examBatchId);
    if (title) fd.append("title", title);
    if (assessmentType) fd.append("assessment_type", assessmentType);
    if (examDate) fd.append("exam_date", examDate);
    if (academicYear) fd.append("academic_year", academicYear);
    if (academicContextId) fd.append("academic_context_id", academicContextId);
    return postgresApi.post('kru/scores/upload', fd, {
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // ── Report Cards ──
  getReportCards: (classroomId?: string, examBatchId?: string, academicContextId?: string) =>
    postgresApi.get('kru/scores/report-cards', {
      params: {
        ...(classroomId ? { classroom_id: classroomId } : {}),
        ...(examBatchId ? { exam_batch_id: examBatchId } : {}),
        ...(academicContextId ? { academic_context_id: academicContextId } : {}),
      },
    }),

  getReportCard: (reportId: string) =>
    postgresApi.get(`kru/scores/report-cards/${reportId}`),

  deleteReportCard: (reportId: string) =>
    postgresApi.delete(`kru/scores/report-cards/${reportId}`),

  downloadReportCard: (reportId: string, format: 'excel' | 'pdf' | 'docx', sections?: string[]) =>
    postgresApi.get(`kru/scores/report-cards/${reportId}/download`, {
      params: { format, ...(sections?.length ? { sections: sections.join(',') } : {}) },
      responseType: 'blob',
      timeout: 60000,
      headers: { 'X-Cache': 'false' },
    }),

  generateAIDiagnostic: (reportId: string) =>
    postgresApi.post(`kru/scores/report-cards/${reportId}/ai-diagnostic`, {}, {
      timeout: 120000,
      headers: { 'X-Cache': 'false' },
    }),

  getCachedAIDiagnostic: (reportId: string) =>
    postgresApi.get(`kru/scores/report-cards/${reportId}/ai-diagnostic`, {
      headers: { 'X-Cache': 'false' },
    }),

  // ── Legacy endpoints (kept for backward compat) ──
  downloadReport: (assessmentId: string, format: 'excel' | 'pdf', classroomToken?: string, academicYear?: string) =>
    postgresApi.get(`kru/scores/report/${assessmentId}`, {
      params: {
        format,
        ...(classroomToken ? { classroom_token: classroomToken } : {}),
        ...(academicYear ? { academic_year: academicYear } : {}),
      },
      responseType: 'blob',
      timeout: 30000,
    }),

  getScoreAnalytics: (courseId: string, classroomToken?: string, academicYear?: string, assessmentId?: string) =>
    postgresApi.get(`kru/scores/analytics/${courseId}`, {
      params: {
        ...(classroomToken ? { classroom_token: classroomToken } : {}),
        ...(academicYear ? { academic_year: academicYear } : {}),
        ...(assessmentId ? { assessment_id: assessmentId } : {}),
      },
    }),

  generateAINarrative: (data: { composite_token: string; student_id: string; academic_context_id?: string; classroom_id?: string }) =>
    postgresApi.post("kru/generate-ai-narrative", data, { timeout: 90000 })
      .then(res => res.data),

  // ── Term Summary (end-of-term AI executive report) ──
  generateTermSummary: (payload: TermSummaryRequest) =>
    postgresApi.post('kru/analytics/term-summary', payload, {
      timeout: 120000,
      headers: { 'X-Cache': 'false' },
    }),

  getCachedTermSummary: (params: TermSummaryQuery) =>
    postgresApi.get('kru/analytics/term-summary', {
      params,
      timeout: 30000,
      headers: { 'X-Cache': 'false' },
    }),

  downloadTermSummaryPdf: (params: TermSummaryQuery) =>
    postgresApi.get('kru/analytics/term-summary/pdf', {
      params,
      responseType: 'blob',
      timeout: 60000,
      headers: { 'X-Cache': 'false' },
    }),

  downloadTermSummaryStudents: (params: TermSummaryQuery, format: 'excel' | 'pdf') =>
    postgresApi.get('kru/analytics/term-summary/students/export', {
      params: { ...params, format },
      responseType: 'blob',
      timeout: 60000,
      headers: { 'X-Cache': 'false' },
    }),

  // ── Timetable schedules (multiple named timetables per term) ──
  getTimetableSchedules: (params: { academic_year: string; semester: string }) =>
    postgresApi.get('kru/timetable/schedules', { params }),
  createTimetableSchedule: (payload: Record<string, unknown>) =>
    postgresApi.post('kru/timetable/schedules', payload),
  cloneTimetableSchedule: (scheduleId: string, payload: {
    name: string;
    academic_year?: string;
    semester?: string;
    description?: string;
  }) =>
    postgresApi.post(`kru/timetable/schedules/${scheduleId}/clone`, payload),
  updateTimetableSchedule: (scheduleId: string, payload: Record<string, unknown>) =>
    postgresApi.patch(`kru/timetable/schedules/${scheduleId}`, payload),
  deleteTimetableSchedule: (scheduleId: string) =>
    postgresApi.delete(`kru/timetable/schedules/${scheduleId}`),
  populateScheduleClassrooms: (scheduleId: string) =>
    postgresApi.post(`kru/timetable/schedules/${scheduleId}/populate-classrooms`),
  addScheduleClassroom: (scheduleId: string, payload: {
    classroom_id?: string | null;
    name: string;
    grade_level?: number | null;
    is_extra?: boolean;
  }) =>
    postgresApi.post(`kru/timetable/schedules/${scheduleId}/classrooms`, payload),
  removeScheduleClassroom: (scheduleId: string, rowId: string) =>
    postgresApi.delete(`kru/timetable/schedules/${scheduleId}/classrooms/${rowId}`),
  getScheduleRooms: (scheduleId: string) =>
    postgresApi.get(`kru/timetable/schedules/${scheduleId}/rooms`),
  getScheduleConstraints: (scheduleId: string) =>
    postgresApi.get(`kru/timetable/schedules/${scheduleId}/constraints`),
  putScheduleConstraints: (scheduleId: string, constraints: Record<string, unknown>) =>
    postgresApi.put(`kru/timetable/schedules/${scheduleId}/constraints`, constraints),
  importScheduleExcel: (scheduleId: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return postgresApi.post(`kru/timetable/schedules/${scheduleId}/import`, fd, {
      timeout: 120000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // ── Timetable (M5/M6) — routes mirror app/api/v1/kru/timetable.py ──
  getTimetableBlocks: (classroomId?: string, scheduleId?: string) =>
    postgresApi.get('kru/timetable/blocks', {
      params: {
        ...(classroomId ? { classroom_id: classroomId } : {}),
        ...(scheduleId ? { schedule_id: scheduleId } : {}),
      },
    }),

  createTimetableBlock: (payload: Record<string, unknown>) =>
    postgresApi.post('kru/timetable/blocks', payload),

  deleteTimetableBlock: (blockId: string) =>
    postgresApi.delete(`kru/timetable/blocks/${blockId}`),

  clearTimetableBlocks: (params: { academic_year: string; semester: string }) =>
    postgresApi.post('kru/timetable/blocks/clear', null, { params }),

  importTimetableBlocks: (file: File, academicYear: string, semester: string) => {
    const fd = new FormData();
    fd.append('file', file);
    return postgresApi.post('kru/timetable/blocks/import', fd, {
      params: { academic_year: academicYear, semester },
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  generateTimetable: (payload: {
    academic_year: string;
    semester: string;
    block_ids?: string[] | null;
    schedule_id?: string | null;
    time_limit_seconds?: number;
  }) => postgresApi.post('kru/timetable/generate', payload, { timeout: 120000 }),

  // POC preflight — deterministic feasibility check WITHOUT solving.
  runPreflight: (payload: {
    academic_year: string;
    semester: string;
    schedule_id?: string | null;
    block_ids?: string[] | null;
  }) => postgresApi.post('kru/timetable/preflight', payload),

  validateTimetableMove: (payload: { block_id: string; day: number; period: number }) =>
    postgresApi.post('kru/timetable/validate-move', payload),

  publishTimetable: (payload: {
    academic_year: string;
    semester: string;
    result_status: string;
    schedule_id?: string | null;
    assignments: { block_id: string; day: number; period: number }[];
  }) => postgresApi.post('kru/timetable/publish', payload, { timeout: 60000 }),

  getTimetable: (params: {
    academic_year?: string;
    semester?: string;
    classroom_id?: string;
    teacher_id?: string;
    schedule_id?: string;
  }) =>
    postgresApi.get('kru/timetable', {
      params,
      headers: { 'X-Cache': 'false' },
    }),

  findSubstitutes: (params: { date: string; period: number; subject_area?: string }) =>
    postgresApi.get('kru/timetable/substitutes', { params }),

  requestSubstitute: (payload: {
    timetable_entry_id: string;
    substitute_teacher_id: string;
    date: string;
    period: number;
    reason?: string;
  }) => postgresApi.post('kru/timetable/substitutes', payload),

  getSubstituteLedger: (params: { teacher_id?: string; academic_year?: string; semester?: string }) =>
    postgresApi.get('kru/timetable/substitutes/ledger', { params }),

  approveSubstitute: (logId: string) =>
    postgresApi.post(`kru/timetable/substitutes/${logId}/approve`),

  rejectSubstitute: (logId: string) =>
    postgresApi.post(`kru/timetable/substitutes/${logId}/reject`),

  // ── Timetable Studio — rooms (facilities) ──
  getTimetableRooms: () => postgresApi.get('kru/timetable/rooms'),
  createTimetableRoom: (payload: { name: string; capacity?: number; facility_type?: string }) =>
    postgresApi.post('kru/timetable/rooms', payload),
  deleteTimetableRoom: (roomId: string) =>
    postgresApi.delete(`kru/timetable/rooms/${roomId}`),

  // ── Timetable Studio — variant days (master-safe per-date overrides) ──
  getTimetableVariants: (params?: { academic_year?: string; semester?: string }) =>
    postgresApi.get('kru/timetable/variants', { params }),
  createTimetableVariant: (payload: {
    academic_year: string;
    semester: string;
    variant_date: string;
    label?: string;
    reason?: string;
  }) => postgresApi.post('kru/timetable/variants', payload),
  getTimetableVariant: (variantId: string) =>
    postgresApi.get(`kru/timetable/variants/${variantId}`),
  deleteTimetableVariant: (variantId: string) =>
    postgresApi.delete(`kru/timetable/variants/${variantId}`),
  pinTimetableVariantBlock: (variantId: string, blockId: string, period: number) =>
    postgresApi.post(`kru/timetable/variants/${variantId}/pin`, { block_id: blockId, period }),
  cutTimetableVariantBlock: (variantId: string, blockId: string) =>
    postgresApi.post(`kru/timetable/variants/${variantId}/cut`, { block_id: blockId }),
  revertTimetableVariantBlock: (variantId: string, blockId: string) =>
    postgresApi.post(`kru/timetable/variants/${variantId}/revert`, { block_id: blockId }),
  solveTimetableVariant: (variantId: string, timeLimitSeconds = 10, scheduleId?: string) =>
    postgresApi.post(`kru/timetable/variants/${variantId}/solve`, {
      time_limit_seconds: timeLimitSeconds,
      ...(scheduleId ? { schedule_id: scheduleId } : {}),
    }, { timeout: 120000 }),
  activateTimetableVariant: (variantId: string) =>
    postgresApi.post(`kru/timetable/variants/${variantId}/activate`),
  deactivateTimetableVariant: (variantId: string) =>
    postgresApi.post(`kru/timetable/variants/${variantId}/deactivate`),

  // ── Timetable Studio Phase 2 — teacher workload ──
  getTimetableWorkload: (params: { academic_year: string; semester: string; schedule_id?: string }) =>
    postgresApi.get('kru/timetable/workload', { params }),

  // ── Timetable Studio Phase 2 — public share links ──
  createTimetableShare: (payload: { academic_year: string; semester: string; label?: string }) =>
    postgresApi.post('kru/timetable/share', payload),
  getTimetableShares: () =>
    postgresApi.get('kru/timetable/share'),
  deleteTimetableShare: (linkId: string) =>
    postgresApi.delete(`kru/timetable/share/${linkId}`),

  // ── Public schedule viewer (no-auth — /api/v1/public/*) ──
  getPublicSchedule: (token: string) =>
    publicApi.get(`public/schedules/${token}`),
  getPublicScheduleMeta: (token: string) =>
    publicApi.get(`public/schedules/${token}/meta`),

  // ── Mission Control (M10 core) — routes mirror app/api/v1/kru/calendar.py ──
  getCalendarEvents: (params?: { from_date?: string; to_date?: string }) =>
    postgresApi.get('kru/calendar/events', { params }),

  createCalendarEvent: (payload: Record<string, unknown>) =>
    postgresApi.post('kru/calendar/events', payload),

  deleteCalendarEvent: (eventId: string) =>
    postgresApi.delete(`kru/calendar/events/${eventId}`),

  generateHorizon: (days = 14) =>
    postgresApi.post(`kru/calendar/horizon/generate?days=${days}`),

  getDailySchedule: (params: { date: string; class_id?: string; teacher_id?: string }) =>
    postgresApi.get('kru/calendar/daily', { params }),

  getCalendarTasks: (includeCompleted = false) =>
    postgresApi.get('kru/calendar/tasks', { params: { include_completed: includeCompleted } }),

  completeCalendarTask: (taskId: string) =>
    postgresApi.post(`kru/calendar/tasks/${taskId}/complete`),

  getPacing: (params: { academic_year: string; term: string }) =>
    postgresApi.get('kru/calendar/pacing', { params }),

  makeupSuggest: (horizonDays = 14) =>
    postgresApi.post(`kru/calendar/makeup/suggest?horizon_days=${horizonDays}`),

  makeupConfirm: (payload: { lost_period_id: string; make_up_date: string; make_up_slot_index: number }) =>
    postgresApi.post('kru/calendar/makeup/confirm', payload),

  // ── Notifications (Phase 3 — in-app hub) ──
  getNotifications: (params?: { limit?: number; unread_only?: boolean }) =>
    postgresApi.get('notifications', { params }),

  getNotificationUnreadCount: () =>
    postgresApi.get('notifications/unread-count', { headers: { 'X-Cache': 'false' } }),

  markNotificationRead: (id: string) =>
    postgresApi.post(`notifications/${id}/read`),

  markAllNotificationsRead: () =>
    postgresApi.post('notifications/read-all'),

  // ── GovDoc / SmartDoc (M4) — routes mirror app/api/v1/kru/govdoc.py ──
  extractGovdoc: (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return postgresApi.post('kru/govdoc/extract', fd, {
      timeout: 60000,
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  getGovdocDocuments: (statusFilter?: string) =>
    postgresApi.get('kru/govdoc/documents', {
      params: statusFilter ? { status_filter: statusFilter } : {},
    }),

  getGovdocDocument: (docId: string) =>
    postgresApi.get(`kru/govdoc/documents/${docId}`),

  confirmGovdoc: (docId: string, extractedData?: Record<string, unknown>) =>
    postgresApi.post(`kru/govdoc/documents/${docId}/confirm`, {
      extracted_data: extractedData,
    }),

  signGovdoc: (docId: string, signedFileUrl: string) =>
    postgresApi.post(`kru/govdoc/documents/${docId}/sign`, {
      signed_file_url: signedFileUrl,
    }),

  // ── Staff Directory & Term Assignments (ADR-0020 — ทะเบียนบุคลากรฯ) ──
  // Routes mirror app/api/v1/kru/staff_assignments.py; NO trailing slashes
  // (AGENTS 7) — RBAC: school_admin / academic_head / admin.
  getStaffTeachers: (params?: { q?: string; academic_year?: string; term?: string }) =>
    postgresApi.get("kru/staff/teachers", { params }),

  getStaffAssignments: (params: { academic_year: string; term: string; revision_no?: number | null }) =>
    postgresApi.get("kru/staff/assignments", { params }),

  getStaffTerms: () =>
    postgresApi.get("kru/staff/assignments/terms", { headers: { "X-Cache": "false" } }),

  saveStaffBatch: (payload: {
    academic_year: string;
    term: string;
    rows: Array<Record<string, unknown>>;
  }) => postgresApi.post("kru/staff/assignments/batch-save", payload, { timeout: 60000 }),

  cloneStaffTerm: (payload: {
    source_year: string;
    source_term: string;
    target_year: string;
    target_term: string;
  }) => postgresApi.post("kru/staff/assignments/clone-term", payload),

  saveStaffSingle: (payload: Record<string, unknown>) =>
    postgresApi.post("kru/staff/assignments/single", payload),

  // ── two-tier entry flow: Step 1 profile / Step 2 assignments ──────────────
  saveStaffProfile: (payload: Record<string, unknown>) =>
    postgresApi.post("kru/staff/teachers/profile", payload),

  saveTeacherAssignments: (teacherId: string, payload: Record<string, unknown>) =>
    postgresApi.post(`kru/staff/teachers/${teacherId}/assignments`, payload),

  mergeStaffTeachers: (payload: {
    target_teacher_id: string;
    source_teacher_ids: string[];
  }) => postgresApi.post("kru/staff/teachers/merge", payload),

  deactivateStaffTeacher: (teacherId: string) =>
    postgresApi.post(`kru/staff/teachers/${teacherId}/deactivate`),

  deleteStaffTeacher: (teacherId: string) =>
    postgresApi.delete(`kru/staff/teachers/${teacherId}`),

  // ── ตารางครูเวร (teacher duties — contract v6) ──────────────────────────
  getStaffDuties: (params: { academic_year: string; term: string }) =>
    postgresApi.get("kru/staff/duties", { params }),

  saveStaffDuty: (payload: {
    academic_year: string;
    term: string;
    duty: Record<string, unknown>;
  }) => postgresApi.post("kru/staff/duties", payload),

  bulkCreateStaffDuties: (payload: {
    academic_year: string;
    term: string;
    items: Array<Record<string, unknown>>;
  }) => postgresApi.post("kru/staff/duties/bulk", payload),

  deleteStaffDuty: (dutyId: string) =>
    postgresApi.delete(`kru/staff/duties/${dutyId}`),

  // ── ทะเบียนห้องเรียน (rooms registry → classrooms shared table) ──────────
  getStaffRooms: (params: { academic_year: string; term: string }) =>
    postgresApi.get("kru/staff/rooms", { params }),

  saveStaffRoom: (payload: {
    academic_year: string;
    term: string;
    room: Record<string, unknown>;
  }) => postgresApi.post("kru/staff/rooms", payload),

  deleteStaffRoom: (roomId: string) =>
    postgresApi.delete(`kru/staff/rooms/${roomId}`),

  // ── กิจกรรมพิเศษ & คาบล็อก (school_activities) ──────────────────────────
  getStaffActivities: (params: { academic_year: string; term: string }) =>
    postgresApi.get("kru/staff/activities", { params }),

  saveStaffActivity: (payload: {
    academic_year: string;
    term: string;
    activity: Record<string, unknown>;
  }) => postgresApi.post("kru/staff/activities", payload),

  dedupeStaffActivities: (params: { academic_year: string; term: string }) =>
    postgresApi.post("kru/staff/activities/dedupe", null, { params }),

  clearStaffActivities: (params: { academic_year: string; term: string }) =>
    postgresApi.post("kru/staff/activities/clear", null, { params }),

  clearStaffDuties: (params: { academic_year: string; term: string }) =>
    postgresApi.post("kru/staff/duties/clear", null, { params }),

  clearStaffRooms: (params: { academic_year: string; semester: string }) =>
    postgresApi.post("kru/staff/rooms/clear", null, { params }),

  clearStaffAssignments: (params: { academic_year: string; term: string }) =>
    postgresApi.post("kru/staff/assignments/clear", null, { params }),

  clearStaffTeachers: () =>
    postgresApi.post("kru/staff/teachers/clear", null),

  deleteStaffActivity: (activityId: string) =>
    postgresApi.delete(`kru/staff/activities/${activityId}`),

  // ── Subject Catalog (ทะเบียนวิชาเรียน — หน้าจัดการวิชาเรียน) ──
  // Routes mirror app/api/v1/kru/subjects.py — same "staff-directory" feature.
  getSubjects: (params?: { include_inactive?: boolean }) =>
    postgresApi.get("kru/subjects", { params }),

  createSubject: (payload: {
    name: string;
    subject_code?: string | null;
    subject_area?: string | null;
    grade_levels?: number[];
    teacher_ids?: string[];
    tags?: string[];
  }) => postgresApi.post("kru/subjects", payload),

  updateSubject: (
    subjectId: string,
    payload: {
      name?: string;
      subject_code?: string | null;
      subject_area?: string | null;
      grade_levels?: number[];
      is_active?: boolean;
      auto_created?: boolean;
      teacher_ids?: string[];
      tags?: string[];
    },
  ) => postgresApi.patch(`kru/subjects/${subjectId}`, payload),

  deleteSubject: (subjectId: string) =>
    postgresApi.delete(`kru/subjects/${subjectId}`),

  clearSubjects: () =>
    postgresApi.post("kru/subjects/clear", null),
};
