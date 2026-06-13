/**
 * PDPA Anonymization Layer
 * ───────────────────────
 * ระบบแสดงผลชื่อนักเรียนผ่าน localStorage key
 * - ไม่มี key → แสดง STD-001, STD-002 + 🔴 badge
 * - มี key → decrypt ชื่อจริงในหน้าบ้าน (ไม่ส่งขึ้น server)
 */

const KEY_STORAGE = "kru_student_key";

export function hasDecryptionKey(): boolean {
  if (typeof window === "undefined") return false;
  return !!localStorage.getItem(KEY_STORAGE);
}

export function getDecryptionKey(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(KEY_STORAGE);
}

export function setDecryptionKey(key: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(KEY_STORAGE, key);
}

export function clearDecryptionKey(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(KEY_STORAGE);
}

export function getDisplayName(
  anonymizedId: string,
  realName?: string
): string {
  if (hasDecryptionKey() && realName) {
    return realName;
  }
  return anonymizedId;
}

export function isAnonymized(): boolean {
  return !hasDecryptionKey();
}
