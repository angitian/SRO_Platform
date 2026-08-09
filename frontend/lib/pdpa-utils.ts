/**
 * PDPA Anonymization Layer (v2)
 * ─────────────────────────────
 * จัดการ Decryption Key ของครูแบบ Versioned Keyring
 *
 * หลักการ:
 * - ชื่อนักเรียนเข้ารหัสด้วย AES-GCM และเก็บใน DB
 * - Key ถูกจัดเก็บใน localStorage ด้วย VersionedKeyRing (kru_versioned_keyrings)
 * - แสดง STD-001, STD-002 + 🔴 badge เมื่อไม่มี Key
 * - ถอดรหัสชื่อจริงในหน้าบ้านเท่านั้น (ไม่ส่งขึ้น server)
 *
 * Migration Note:
 * - Key เก่า ("kru_student_key") ถูก deprecated และจะไม่ใช้อีก
 * - ใช้ keyring.hasKeys(teacherId) แทน hasDecryptionKey()
 */

import { keyring } from "@/lib/keyring";

// ─── Legacy Key (kept only for migration read) ────────────────────────────────
const LEGACY_KEY_STORAGE = "kru_student_key";

/**
 * ตรวจสอบว่ามี Key ในระบบ Keyring ของครู (teacherId) หรือไม่
 * รองรับ Legacy Key เก่าสำหรับ backward compat
 */
export function hasDecryptionKey(teacherId?: string | null): boolean {
  if (typeof window === "undefined") return false;

  // ✅ ใหม่: ตรวจ Versioned Keyring ก่อนเสมอ
  if (teacherId && keyring.hasKeys(teacherId)) return true;

  // 🔄 Fallback: ตรวจ Legacy Key เก่า (สำหรับการอ่านค่าเก่าที่ยังไม่ migrate)
  return !!localStorage.getItem(LEGACY_KEY_STORAGE);
}

/**
 * อ่าน Key จาก Versioned Keyring ของครู (version ล่าสุด)
 * @returns { key: string (base64), version: number } | null
 */
export function getDecryptionKeyEntry(
  teacherId: string
): { key: string; version: number } | null {
  if (typeof window === "undefined") return null;
  if (!teacherId) {
    return keyring.getKeyWithFallback("", 1);
  }
  return keyring.getLatestKey(teacherId) || keyring.getKeyWithFallback("", 1);
}

/**
 * อ่าน Key version ที่ตรงกับข้อมูลนักเรียน (พร้อม fallback ไป version อื่น)
 */
export function getKeyForVersion(
  teacherId: string,
  targetVersion: number
): { key: string; version: number } | null {
  if (typeof window === "undefined") return null;
  return keyring.getKeyWithFallback(teacherId, targetVersion);
}

/**
 * @deprecated ใช้ keyring.hasKeys(teacherId) แทน
 * เก็บไว้เพื่อ backward compat กับโค้ดเก่าที่ไม่ผ่าน teacherId
 */
export function setDecryptionKey(key: string): void {
  if (typeof window === "undefined") return;
  // Warn แต่ยังคงเขียนค่าเก่าไว้เพื่อไม่ให้ระบบอื่นพัง
  console.warn(
    "[pdpa-utils] setDecryptionKey() is deprecated. Use keyring.storeKey(teacherId, version, key) instead."
  );
  localStorage.setItem(LEGACY_KEY_STORAGE, key);
}

/**
 * @deprecated ใช้ keyring.clearTeacherKeys(teacherId) แทน
 */
export function clearDecryptionKey(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(LEGACY_KEY_STORAGE);
}

/**
 * แสดงชื่อนักเรียน:
 * - hasKey + realName → คืนชื่อจริง
 * - ไม่มี Key → คืน anonymizedId (STD-xxx)
 */
export function getDisplayName(
  anonymizedId: string,
  realName?: string,
  teacherId?: string | null
): string {
  if (hasDecryptionKey(teacherId) && realName) {
    return realName;
  }
  return anonymizedId;
}

/**
 * ตรวจสอบว่าข้อมูลอยู่ในโหมด Anonymized หรือไม่
 * (กล่าวคือ ไม่มี Key ที่ถอดรหัสได้)
 */
export function isAnonymized(teacherId?: string | null): boolean {
  return !hasDecryptionKey(teacherId);
}

/**
 * อ่าน Legacy Key เก่า (kru_student_key) สำหรับ migration เท่านั้น
 * หลังจาก migrate แล้วควรลบออก
 */
export function getLegacyKey(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(LEGACY_KEY_STORAGE);
}
