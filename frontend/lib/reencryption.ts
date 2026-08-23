/**
 * Client-side key re-encryption pipeline (Phase 2.6).
 *
 * Allows rotating the encryption key version for student data. The browser
 * fetches encrypted student records, decrypts them with the old key, encrypts
 * them with the new key, and pushes the updated ciphertext + new key version
 * back to the backend.
 *
 * Security: all decryption/re-encryption happens in the browser via Web Crypto.
 * The backend never sees plaintext student names/IDs (zero-knowledge preserved).
 */

import { postgresApi } from "@/lib/api";

export interface ReencryptionProgress {
  total: number;
  processed: number;
  succeeded: number;
  failed: number;
  errors: Array<{ studentId: string; error: string }>;
}

export interface ReencryptionResult {
  ok: boolean;
  migrated: number;
  failed: number;
  errors: Array<{ studentId: string; error: string }>;
  newVersion: number;
}

// ── Web Crypto helpers ───────────────────────────────────────────────────────

async function importAesKey(b64Key: string): Promise<CryptoKey> {
  const raw = Uint8Array.from(atob(b64Key), (c) => c.charCodeAt(0));
  return crypto.subtle.importKey("raw", raw, { name: "AES-GCM" }, false, [
    "decrypt",
    "encrypt",
  ]);
}

function base64ToArrayBuffer(b64: string): ArrayBuffer {
  const bin = atob(b64);
  const buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return buf.buffer;
}

function arrayBufferToBase64(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf);
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i] ?? 0);
  return btoa(bin);
}

async function decryptField(
  key: CryptoKey,
  ciphertextB64: string,
  ivB64: string
): Promise<string> {
  const iv = new Uint8Array(base64ToArrayBuffer(ivB64));
  const ciphertext = base64ToArrayBuffer(ciphertextB64);
  const plain = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv },
    key,
    ciphertext
  );
  return new TextDecoder().decode(plain);
}

async function encryptField(
  key: CryptoKey,
  plaintext: string
): Promise<{ ciphertext: string; iv: string }> {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const enc = new TextEncoder().encode(plaintext);
  const cipher = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    enc
  );
  return {
    ciphertext: arrayBufferToBase64(cipher),
    iv: arrayBufferToBase64(iv.buffer),
  };
}

// ── Main pipeline ────────────────────────────────────────────────────────────

/**
 * Re-encrypt student records from `oldVersion` to `newVersion`.
 *
 * @param teacherId       Teacher UUID
 * @param oldKeyB64       Base64 AES key for the old version
 * @param newKeyB64       Base64 AES key for the new version
 * @param oldVersion      Current encryption_key_version of the records
 * @param newVersion      Target encryption_key_version
 * @param onProgress      Optional progress callback
 */
export async function reencryptStudentData(
  teacherId: string,
  oldKeyB64: string,
  newKeyB64: string,
  oldVersion: number,
  newVersion: number,
  onProgress?: (p: ReencryptionProgress) => void
): Promise<ReencryptionResult> {
  const oldKey = await importAesKey(oldKeyB64);
  const newKey = await importAesKey(newKeyB64);

  // 1. Fetch all students still on the old key version.
  const listRes = await postgresApi.get("/students", {
    params: { teacher_id: teacherId, encryption_key_version: oldVersion, limit: 500 },
  });
  const students: Array<Record<string, any>> = listRes.data?.items || listRes.data || [];
  const total = students.length;

  const progress: ReencryptionProgress = {
    total,
    processed: 0,
    succeeded: 0,
    failed: 0,
    errors: [],
  };

  for (const student of students) {
    const studentId = student.id;
    try {
      const updates: Record<string, any> = {
        encryption_key_version: newVersion,
      };

      // Re-encrypt encrypted_name if present
      if (student.encrypted_name && student.encrypted_name_iv) {
        const plainName = await decryptField(
          oldKey,
          student.encrypted_name,
          student.encrypted_name_iv
        );
        const re = await encryptField(newKey, plainName);
        updates.encrypted_name = re.ciphertext;
        updates.encrypted_name_iv = re.iv;
      }

      // Re-encrypt encrypted_student_id if present
      if (student.encrypted_student_id && student.encrypted_student_id_iv) {
        const plainId = await decryptField(
          oldKey,
          student.encrypted_student_id,
          student.encrypted_student_id_iv
        );
        const re = await encryptField(newKey, plainId);
        updates.encrypted_student_id = re.ciphertext;
        updates.encrypted_student_id_iv = re.iv;
      }

      await postgresApi.patch(`/students/${studentId}`, updates);
      progress.succeeded += 1;
    } catch (err: any) {
      progress.failed += 1;
      progress.errors.push({
        studentId,
        error: err?.message || String(err),
      });
    }
    progress.processed += 1;
    onProgress?.({ ...progress });
  }

  return {
    ok: progress.failed === 0,
    migrated: progress.succeeded,
    failed: progress.failed,
    errors: progress.errors,
    newVersion,
  };
}
