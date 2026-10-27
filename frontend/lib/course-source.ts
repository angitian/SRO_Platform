/**
 * Unified course/classroom source-of-truth helper.
 *
 * Background (audit C2.*):
 *   The primary student-creation flow (`/plugins/kru/students`) writes to the
 *   `classrooms` table, but many older screens read only `academic_contexts`.
 *   In production, `classrooms` has real data while `academic_contexts` is
 *   often empty, so those screens render blank.
 *
 * This helper loads from `classrooms` first and falls back to
 * `academic_contexts` for legacy records, returning a unified shape so
 * callers don't need to care which table the record came from.
 */

import { kruApi } from "@/lib/kru-api";

export interface UnifiedCourse {
  id: string;
  name: string;
  /** Subject area label (e.g. "ภาษาไทย"). Empty string when source has none. */
  subject_area: string;
  /** Grade label (e.g. "ม.1", "ป.2"). Empty string when source has none. */
  grade_label: string;
  /** Numeric grade level (1-12) when known; null otherwise. */
  grade_level: number | null;
  academic_year: string;
  semester: string;
  /** Configured room capacity (classrooms.class_size). 0 when unknown. */
  class_size: number;
  /** Real student count from backend aggregate (classrooms only). Null when
   * backend didn't provide it (legacy / academic_contexts). */
  student_count: number | null;
  /** Project id (academic_contexts only). Undefined for classrooms. */
  project_id?: string;
  /** Academic level code (academic_contexts only). Undefined for classrooms. */
  academic_level?: string;
  /** ทะเบียนวิชาเรียน link (academic_contexts only) — subject catalog row id. */
  subject_id?: string | null;
  /** Source table — useful for debugging / contract drift detection. */
  source: "classrooms" | "academic_contexts";
  /** Raw record from the source table (for callers needing extra fields). */
  raw: any;
}

interface LoadOptions {
  academic_year?: string;
  semester?: string;
  subject_area?: string;
}

/**
 * Load courses from `classrooms` first, then fall back to `academic_contexts`.
 * Returns a unified shape. Errors from the primary source are swallowed only
 * if the fallback succeeds; if both fail, throws the fallback error so the
 * caller can surface it (audit C3.* — no more silent empty state).
 */
export async function loadCoursesWithFallback(
  options?: LoadOptions
): Promise<UnifiedCourse[]> {
  const items: UnifiedCourse[] = [];
  let primaryError: unknown = null;

  // 1) Primary source: classrooms table (current student-creation flow)
  try {
    const res = await kruApi.getClassrooms({
      academic_year: options?.academic_year,
      semester: options?.semester,
    });
    const rawItems = (res as any)?.data?.items || [];
    for (const c of rawItems) {
      if (options?.subject_area && c.subject_area && c.subject_area !== options.subject_area) {
        continue;
      }
      items.push(normalizeClassroom(c));
    }
  } catch (err) {
    primaryError = err;
  }

  // 2) Fallback: academic_contexts (legacy records). Skip if we already have
  //    data from classrooms — avoids duplicate rows when both tables overlap.
  if (items.length === 0) {
    try {
      const acRes = await kruApi.getAcademicContexts({
        academic_year: options?.academic_year,
        semester: options?.semester,
        subject_area: options?.subject_area,
      });
      const acItems = (acRes as any)?.data?.items || [];
      for (const c of acItems) {
        items.push(normalizeAcademicContext(c));
      }
    } catch (fallbackErr) {
      // If primary also failed, throw the primary error (more relevant).
      // Otherwise throw the fallback error so the caller can surface it.
      throw primaryError ?? fallbackErr;
    }
  }

  return items;
}

/**
 * Load a single course by id, checking classrooms first then academic_contexts.
 * Returns null if not found in either source. Throws if both calls fail.
 */
export async function loadCourseByIdWithFallback(
  id: string
): Promise<UnifiedCourse | null> {
  if (!id) return null;

  // 1) classrooms
  try {
    const res = await kruApi.getClassrooms();
    const items = (res as any)?.data?.items || [];
    const found = items.find((c: any) => c.id === id);
    if (found) return normalizeClassroom(found);
  } catch {
    // fall through to academic_contexts
  }

  // 2) academic_contexts
  const acRes = await kruApi.getAcademicContexts();
  const acItems = (acRes as any)?.data?.items || [];
  const acFound = acItems.find((c: any) => c.id === id);
  return acFound ? normalizeAcademicContext(acFound) : null;
}

function normalizeClassroom(c: any): UnifiedCourse {
  return {
    id: c.id,
    name: c.name || c.classroom_name || "",
    subject_area: c.subject_area || "",
    grade_label: c.grade_label || deriveClassroomGradeLabel(c.grade_level),
    grade_level: c.grade_level ?? null,
    academic_year: c.academic_year || "",
    semester: c.semester || "",
    class_size: c.class_size || 0,
    student_count: typeof c.student_count === "number" ? c.student_count : null,
    project_id: undefined,
    academic_level: undefined,
    source: "classrooms",
    raw: c,
  };
}

function normalizeAcademicContext(c: any): UnifiedCourse {
  return {
    id: c.id,
    name: c.name || "",
    subject_area: c.subject_area || "",
    grade_label: c.grade_label || deriveAcademicContextGradeLabel(c.academic_level, c.grade_level),
    grade_level: c.grade_level ?? null,
    academic_year: c.academic_year || "",
    semester: c.semester || "",
    class_size: c.class_size || 0,
    student_count: null,
    project_id: c.project_id,
    academic_level: c.academic_level,
    subject_id: c.subject_id ?? null,
    source: "academic_contexts",
    raw: c,
  };
}

/**
 * Derive a Thai grade label for a `classrooms` row.
 *
 * Classrooms use the **unified picker scale** (matches the students picker
 * `LEVEL_TO_GRADE` map): อ.1-3=1-3, ป.1-6=4-9, ม.1-6=10-15. This is NOT the
 * same as the academic_contexts scale (where primary ป.1-6 = 1-6).
 *
 * Bug history: course-source.ts originally used the academic-contexts scale
 * (1-6→ป.1-ป.6) for both sources, which made a ป.2 classroom (grade_level=5)
 * render as "ป.5" on the dashboard.
 */
export function deriveClassroomGradeLabel(level: number | null | undefined): string {
  if (!level) return "";
  if (level >= 1 && level <= 3) return `อ.${level}`;
  if (level >= 4 && level <= 9) return `ป.${level - 3}`;
  if (level >= 10 && level <= 15) return `ม.${level - 9}`;
  return "";
}

/**
 * Derive a Thai grade label for an `academic_contexts` row.
 *
 * Academic contexts use `academic_level` + `grade_level`:
 *   kindergarten → อ.{grade_level}
 *   primary      → ป.{grade_level}
 *   lower_secondary / upper_secondary → ม.{grade_level - 6}
 */
function deriveAcademicContextGradeLabel(
  academicLevel: string | null | undefined,
  gradeLevel: number | null | undefined,
): string {
  if (!gradeLevel) return "";
  if (academicLevel === "kindergarten") return `อ.${gradeLevel}`;
  if (academicLevel === "primary") return `ป.${gradeLevel}`;
  if (academicLevel === "lower_secondary" || academicLevel === "upper_secondary") {
    return `ม.${gradeLevel - 6}`;
  }
  return `ป.${gradeLevel}`;
}
