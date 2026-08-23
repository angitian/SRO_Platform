/**
 * Unified Exam Type Constants — Single Source of Truth
 * =====================================================
 * ใช้สำหรับทั้ง TabAssessment และ TabPerformance
 * รวม Pre-test/Post-test ที่จำเป็นสำหรับ Hake normalized-gain analytics
 *
 * Backend AssessmentType enum เป็น item-level enum (ข้อสอบระดับข้อ)
 * ไม่ใช่ upload-level exam-type — ค่านี้เป็น upload-level เท่านั้น
 */

export const EXAM_TYPES = [
  "Pre-test",
  "Post-test",
  "สอบกลางภาค",
  "สอบปลายภาค",
  "สอบย่อย",
  "แบบฝึกหัด",
  "เก็บคะแนน",
  "อื่นๆ",
] as const;

export type ExamType = (typeof EXAM_TYPES)[number];

/** ค่าที่ใช้สำหรับ analytics (Hake normalized-gain) */
export const ANALYTICS_EXAM_TYPES: ExamType[] = ["Pre-test", "Post-test"];

/** ตรวจสอบว่าเป็นค่าที่ใช้กับ analytics ได้ */
export function isAnalyticsExamType(value: string | undefined | null): boolean {
  if (!value) return false;
  return (ANALYTICS_EXAM_TYPES as readonly string[]).includes(value);
}

/** ตรวจสอบว่าเป็น exam type ที่ถูกต้อง */
export function isValidExamType(value: string | undefined | null): boolean {
  if (!value) return false;
  return (EXAM_TYPES as readonly string[]).includes(value as ExamType);
}

/**
 * ดึง exam title แบบ canonical — ใช้ exam_title เป็นหลัก
 * ถ้าไม่มีค่อย fall back ไป examName (legacy) แล้วจึง filename
 * ใช้สำหรับ merge exam_name/exam_title duplicate fields
 */
export function getExamTitle(
  item: { exam_title?: string; examName?: string; exam_name?: string; filename?: string },
  fallback?: string
): string {
  return item.exam_title || item.examName || item.exam_name || fallback || item.filename || "";
}
