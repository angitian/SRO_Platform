/**
 * KRU Education Constants — Single Source of Truth
 * =================================================
 * ใช้ร่วมกันระหว่าง KRU Plugin และ Paper Plugin ในอนาคต
 * หากต้องการเพิ่มวิชาใหม่ แก้ไขที่นี่ที่เดียว ไม่ต้องไล่แก้ทุกไฟล์
 */

/** แผนที่รหัสวิชา → ชื่อภาษาไทย */
export const SUBJECT_TH: Record<string, string> = {
  mathematics: "คณิตศาสตร์",
  science: "วิทยาศาสตร์",
  language_arts: "ภาษาไทย",
  social_studies: "สังคมศึกษา",
  physical_education: "พลศึกษา",
  arts: "ศิลปะ",
  music: "ดนตรี",
  technology: "เทคโนโลยี",
  foreign_language: "ภาษาต่างประเทศ",
};

/** แผนที่รหัสวิชา → อิโมจิ */
export const SUBJECT_ICON: Record<string, string> = {
  mathematics: "📘",
  science: "🔬",
  language_arts: "📕",
  social_studies: "🌍",
  physical_education: "⚽",
  arts: "🎨",
  music: "🎵",
  technology: "💻",
  foreign_language: "🌐",
};

/** แผนที่ชื่อระดับชั้น → academic_level + grade_level */
export const GRADE_MAP: Record<string, { academic_level: string; grade_level: number }> = {
  "อ.1": { academic_level: "kindergarten", grade_level: 1 },
  "อ.2": { academic_level: "kindergarten", grade_level: 2 },
  "อ.3": { academic_level: "kindergarten", grade_level: 3 },
  "ป.1": { academic_level: "primary", grade_level: 1 },
  "ป.2": { academic_level: "primary", grade_level: 2 },
  "ป.3": { academic_level: "primary", grade_level: 3 },
  "ป.4": { academic_level: "primary", grade_level: 4 },
  "ป.5": { academic_level: "primary", grade_level: 5 },
  "ป.6": { academic_level: "primary", grade_level: 6 },
  "ม.1": { academic_level: "lower_secondary", grade_level: 7 },
  "ม.2": { academic_level: "lower_secondary", grade_level: 8 },
  "ม.3": { academic_level: "lower_secondary", grade_level: 9 },
  "ม.4": { academic_level: "upper_secondary", grade_level: 10 },
  "ม.5": { academic_level: "upper_secondary", grade_level: 11 },
  "ม.6": { academic_level: "upper_secondary", grade_level: 12 },
};

/** ทักษะย่อยตามสาระวิชา (Domain Micro-Skills) */
export const MICRO_SKILLS_BY_SUBJECT: Record<string, string[]> = {
  language_arts:      ["การอ่าน", "การเขียน", "การฟัง", "การพูด", "คำศัพท์", "ไวยากรณ์", "วรรณคดี"],
  foreign_language:   ["Vocabulary", "Grammar", "Reading", "Listening", "Writing", "Speaking"],
  mathematics:        ["การคำนวณ", "แก้โจทย์ปัญหา", "ใช้เหตุผล", "การแสดงแทน", "เรขาคณิต", "สถิติ"],
  science:            ["การสังเกต", "การทดลอง", "ตั้งสมมติฐาน", "แปลผลข้อมูล", "สรุปผล", "กระบวนการสืบเสาะ"],
  social_studies:     ["คิดเชิงประวัติศาสตร์", "ทักษะภูมิศาสตร์", "วิเคราะห์สังคม", "ทักษะพลเมือง", "เศรษฐศาสตร์"],
  technology:         ["Computational Thinking", "Programming", "แก้ปัญหา", "ความปลอดภัยดิจิทัล"],
  arts:               ["ความคิดสร้างสรรค์", "วิจารณ์งาน", "เทคนิค", "การแสดงออก"],
  music:              ["ความคิดสร้างสรรค์", "ทฤษฎีดนตรี", "การแสดง", "การอ่านโน้ต"],
  physical_education: ["ทักษะการเคลื่อนไหว", "สมรรถภาพทางกาย", "กีฬา", "สุขภาพ"],
};

/** ปีการศึกษาปัจจุบัน (พ.ศ.) */
export const THIS_YEAR_BE = (new Date().getFullYear() + 543).toString();

/** รายการปีการศึกษาให้เลือก (ปัจจุบัน + 4 ปีที่แล้ว) */
export const YEAR_OPTIONS = Array.from({ length: 5 }, (_, i) =>
  (parseInt(THIS_YEAR_BE) - i).toString()
);
