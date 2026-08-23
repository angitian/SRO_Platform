/**
 * Centralized Student Name Decryption Helper for SRO Platform V2 Frontend
 */

import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmDecrypt } from "@/lib/encryption";
import { getMapping, getAllMappings } from "@/lib/lookup-matrix";
import {
  extractCanonicalStudentHash,
  matchStudentTokens,
  formatStudentFallbackLabel,
} from "@/lib/token-utils";
import { ClientEncryption } from "@/lib/encryption";

export interface StudentEntity {
  id?: string;
  student_id?: string;
  anonymized_id?: string;
  raw_student_id?: string;
  encrypted_name?: string | null;
  encryption_key_version?: number;
}

/**
 * Unwrap/normalize encrypted_name string (JSON string, v1: prefix, or object)
 * into a valid JSON string payload { ct, nonce } expected by aesGcmDecrypt,
 * or { ciphertext, nonce } expected by ClientEncryption.
 */
export function unwrapEncryptedName(encryptedName: any): {
  ct: string;
  nonce: string;
  jsonStr: string;
} | null {
  if (!encryptedName) return null;

  try {
    let parsed: any;
    if (typeof encryptedName === "string") {
      if (encryptedName.startsWith("v1:")) {
        const parts = encryptedName.substring(3).split(":");
        if (parts.length >= 2) {
          const nonce = parts[0] ?? "";
          const ct = parts[1] ?? "";
          return {
            ct,
            nonce,
            jsonStr: JSON.stringify({ ct, nonce }),
          };
        }
      }
      if (encryptedName.startsWith("{")) {
        parsed = JSON.parse(encryptedName);
      } else {
        return null;
      }
    } else if (typeof encryptedName === "object") {
      parsed = encryptedName;
    }

    if (parsed) {
      const ct = parsed.ct || parsed.ciphertext || "";
      const nonce = parsed.nonce || parsed.iv || "";
      if (ct) {
        return {
          ct,
          nonce,
          jsonStr: JSON.stringify({ ct, nonce }),
        };
      }
    }
  } catch (e) {}

  return null;
}

/**
 * Single authoritative pipeline to resolve and decrypt student name:
 * 1. Web Crypto AES-256 GCM using teacher keyring & version matching.
 * 2. IndexedDB lookup matrix (exact and flexible bidirectional hash matching).
 * 3. Graceful fallback to clean formatted label: นักเรียน (<HexHash>).
 */
export async function resolveStudentName(
  student: StudentEntity,
  teacherId: string
): Promise<{ realName: string; isDecrypted: boolean; displayName: string }> {
  let realName = "";
  let isDecrypted = false;

  const targetId = student.anonymized_id || student.student_id || student.id || "";

  // 1. Try Keyring AES-256 GCM Decryption
  if (student.encrypted_name) {
    try {
      const version = student.encryption_key_version ?? 1;
      const keyData = keyring.getKeyWithFallback(teacherId || "", version);
      if (keyData?.key) {
        const unwrapped = unwrapEncryptedName(student.encrypted_name);
        if (unwrapped) {
          // Try aesGcmDecrypt (JSON string)
          try {
            const cryptoKey = await importAesKey(keyData.key);
            const decryptedVal = await aesGcmDecrypt(unwrapped.jsonStr, cryptoKey);
            if (decryptedVal && decryptedVal.trim()) {
              realName = decryptedVal.trim();
              isDecrypted = true;
            }
          } catch (e1) {
            // Fallback: try ClientEncryption.decrypt
            try {
              const clientEncryption = new ClientEncryption();
              const keyBytes = await clientEncryption.importKey(keyData.key);
              const decryptedVal = await clientEncryption.decrypt(
                { ciphertext: unwrapped.ct, nonce: unwrapped.nonce },
                keyBytes
              );
              if (decryptedVal && decryptedVal.trim()) {
                realName = decryptedVal.trim();
                isDecrypted = true;
              }
            } catch (e2) {}
          }
        }
      }
    } catch {}
  }

  // 2. Try IndexedDB Lookup Matrix (exact + flexible bidirectional hash match)
  if (!isDecrypted && targetId) {
    try {
      const exactMapping = await getMapping(targetId);
      if (exactMapping?.realName) {
        realName = exactMapping.realName;
        isDecrypted = true;
      } else {
        const allMappings = await getAllMappings();
        const targetHash = extractCanonicalStudentHash(targetId);
        if (targetHash) {
          const match = allMappings.find((m) => {
            const sid = m.compositeToken || m.masterToken || "";
            return matchStudentTokens(sid, targetId);
          });
          if (match?.realName) {
            realName = match.realName;
            isDecrypted = true;
          }
        }
      }
    } catch {}
  }

  const displayName = isDecrypted ? realName : formatStudentFallbackLabel(targetId);
  return { realName, isDecrypted, displayName };
}
