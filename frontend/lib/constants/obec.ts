/**
 * OBEC Canonical Standards — Single Source of Truth
 * ==================================================
 * สาระการเรียนรู้กลุ่มหลัก 8 สาระ ตามหลักสูตรแกนกลางการศึกษาขั้นพื้นฐาน
 * ของสำนักงานคณะกรรมการการศึกษาขั้นพื้นฐาน (สพฐ.)
 *
 * ใช้ร่วมกับ normalizeSubjectName() เพื่อแปลงชื่อวิชาแบบเดิม/ย่อ
 * ให้เป็นชื่อ canonical ที่สอดคล้องกับมาตรฐาน OBEC
 */

/** 8 สาระการเรียนรู้กลุ่มหลักตามหลักสูตรแกนกลาง (OBEC Canonical) + 2 วิชาเพิ่มเติม */
export const OBEC_CANONICAL_SUBJECTS = {
  THAI: "ภาษาไทย",
  MATH: "คณิตศาสตร์",
  SCIENCE_TECH: "วิทยาศาสตร์และเทคโนโลยี",
  SOCIAL_STUDIES: "สังคมศึกษา ศาสนา และวัฒนธรรม",
  HEALTH_PHYSICAL: "สุขศึกษาและพลศึกษา",
  ARTS: "ศิลปะ",
  CAREER: "การงานอาชีพ",
  FOREIGN_LANGUAGES: "ภาษาต่างประเทศ",
  // วิชาเพิ่มเติม (queryable แยกจาก core 8)
  GEOGRAPHY: "ภูมิศาสตร์",
  ADDITIONAL_SCIENCE: "วิทยาศาสตร์เพิ่มเติม",
} as const;

/** รายการ canonical ทั้งหมด (สำหรับใช้ใน dropdown) */
export const OBEC_CANONICAL_SUBJECT_LIST: string[] = Object.values(
  OBEC_CANONICAL_SUBJECTS,
);

/** รหัสภาษาอังกฤษ → ชื่อ canonical ภาษาไทย */
export const OBEC_SUBJECT_CODE_TO_CANONICAL: Record<string, string> = {
  thai: OBEC_CANONICAL_SUBJECTS.THAI,
  language_arts: OBEC_CANONICAL_SUBJECTS.THAI,
  mathematics: OBEC_CANONICAL_SUBJECTS.MATH,
  math: OBEC_CANONICAL_SUBJECTS.MATH,
  science: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  science_tech: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  technology: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  social_studies: OBEC_CANONICAL_SUBJECTS.SOCIAL_STUDIES,
  social: OBEC_CANONICAL_SUBJECTS.SOCIAL_STUDIES,
  health_physical: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  physical_education: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  arts: OBEC_CANONICAL_SUBJECTS.ARTS,
  music: OBEC_CANONICAL_SUBJECTS.ARTS,
  career: OBEC_CANONICAL_SUBJECTS.CAREER,
  career_technology: OBEC_CANONICAL_SUBJECTS.CAREER,
  foreign_language: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  foreign_languages: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  geography: OBEC_CANONICAL_SUBJECTS.GEOGRAPHY,
  geo: OBEC_CANONICAL_SUBJECTS.GEOGRAPHY,
  additional_science: OBEC_CANONICAL_SUBJECTS.ADDITIONAL_SCIENCE,
  science_additional: OBEC_CANONICAL_SUBJECTS.ADDITIONAL_SCIENCE,
};

/**
 * แผนที่ชื่อเดิม/ย่อ → ชื่อ canonical
 * ใช้สำหรับ normalize ค่าที่อาจเก็บในรูปแบบเดิมใน DB หรือจาก LLM extraction
 */
export const SUBJECT_LEGACY_TO_CANONICAL: Record<string, string> = {
  // รูปแบบย่อ
  วิทยาศาสตร์: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  สังคมศึกษา: OBEC_CANONICAL_SUBJECTS.SOCIAL_STUDIES,
  สังคม: OBEC_CANONICAL_SUBJECTS.SOCIAL_STUDIES,
  พลศึกษา: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  สุขศึกษา: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  พละ: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  พลศึกษาและสุขศึกษา: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  การงาน: OBEC_CANONICAL_SUBJECTS.CAREER,
  ภาษาต่างประเทศ: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  ภาษาอังกฤษ: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  ภาษาฝรั่งเศส: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  ภาษาจีน: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  ภาษาญี่ปุ่น: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  // รหัสอังกฤษ (legacy codes)
  mathematics: OBEC_CANONICAL_SUBJECTS.MATH,
  science: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  language_arts: OBEC_CANONICAL_SUBJECTS.THAI,
  social_studies: OBEC_CANONICAL_SUBJECTS.SOCIAL_STUDIES,
  physical_education: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
  arts: OBEC_CANONICAL_SUBJECTS.ARTS,
  foreign_language: OBEC_CANONICAL_SUBJECTS.FOREIGN_LANGUAGES,
  // Legacy ที่แยก/รวมไม่ตรง canonical
  music: OBEC_CANONICAL_SUBJECTS.ARTS,
  technology: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  career_technology: OBEC_CANONICAL_SUBJECTS.CAREER,
  // วิชาเสริมที่มีข้อมูลแยกใน OBEC DB (queryable แยกจาก core 8)
  วิทยาศาสตร์เพิ่มเติม: OBEC_CANONICAL_SUBJECTS.ADDITIONAL_SCIENCE,
  ภูมิศาสตร์: OBEC_CANONICAL_SUBJECTS.GEOGRAPHY,
  ประวัติศาสตร์: OBEC_CANONICAL_SUBJECTS.SOCIAL_STUDIES,
  ดนตรี: OBEC_CANONICAL_SUBJECTS.ARTS,
  นาฏศิลป์: OBEC_CANONICAL_SUBJECTS.ARTS,
  ทัศนศิลป์: OBEC_CANONICAL_SUBJECTS.ARTS,
  เทคโนโลยี: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  คอมพิวเตอร์: OBEC_CANONICAL_SUBJECTS.SCIENCE_TECH,
  การงานอาชีพและเทคโนโลยี: OBEC_CANONICAL_SUBJECTS.CAREER,
  สุขศึกษาและพลศึกษา: OBEC_CANONICAL_SUBJECTS.HEALTH_PHYSICAL,
};

/**
 * Normalize ชื่อสาระการเรียนรู้ให้เป็น canonical OBEC
 *
 * @param input ชื่อวิชาในรูปแบบใดก็ได้ (canonical, ย่อ, legacy code, ภาษาอังกฤษ)
 * @returns ชื่อ canonical ภาษาไทย ตามมาตรฐาน OBEC 8 สาระ
 */
export function normalizeSubjectName(input: string): string {
  if (!input) return input;
  const trimmed = input.trim();

  // 1. Canonical ตรงตัว
  for (const canon of Object.values(OBEC_CANONICAL_SUBJECTS)) {
    if (canon === trimmed) return canon;
  }

  // 2. Legacy map lookup (exact match)
  if (SUBJECT_LEGACY_TO_CANONICAL[trimmed]) {
    return SUBJECT_LEGACY_TO_CANONICAL[trimmed];
  }

  // 3. Case-insensitive English code lookup
  const lower = trimmed.toLowerCase();
  if (OBEC_SUBJECT_CODE_TO_CANONICAL[lower]) {
    return OBEC_SUBJECT_CODE_TO_CANONICAL[lower];
  }

  // 4. Fuzzy: ตรวจสอบว่า input มี key ของ legacy อยู่ หรือกลับกัน
  for (const [legacy, canon] of Object.entries(SUBJECT_LEGACY_TO_CANONICAL)) {
    if (trimmed.includes(legacy) || legacy.includes(trimmed)) {
      return canon;
    }
  }

  // 5. ไม่พบ — คืนค่าเดิม (ผู้ใช้อาจเป็นวิชาเสริมที่ไม่อยู่ใน OBEC core)
  return trimmed;
}

/**
 * ตรวจสอบว่าชื่อวิชาเป็น canonical OBEC หรือไม่
 */
export function isCanonicalObecSubject(name: string): boolean {
  return Object.values(OBEC_CANONICAL_SUBJECTS).includes(name as never);
}

/**
 * รูปแบบรหัสตัวชี้วัด OBEC อย่างเป็นทางการ
 * ตัวอย่าง: "ต 1.1 ป.3/2", "ค 1.1 ม.4-6/2"
 */
export const OBEC_INDICATOR_REGEX = /^[ก-ฮ]\s?\d\.\d\s?(ป|ม)\.(\d|\d-\d)\/\d+$/;

/**
 * ตรวจสอบรูปแบบรหัสตัวชี้วัด OBEC
 */
export function isValidObecIndicatorCode(code: string): boolean {
  if (!code) return false;
  return OBEC_INDICATOR_REGEX.test(code.trim());
}
