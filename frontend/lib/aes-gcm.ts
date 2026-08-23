/**
 * ⚠️ DEPRECATED — AES-GCM Encryption Module
 * ==========================================
 *
 * Phase 4.1: All functionality has been migrated to `@/lib/encryption.ts`.
 * This file is now a thin re-export shim so any lingering imports keep working.
 *
 * New code MUST import from `@/lib/encryption.ts` directly.
 * This file is scheduled for removal in a future release.
 *
 * CRITICAL FORMAT NOTE:
 * - `aesGcmEncrypt` outputs JSON string: `{ ct: base64, nonce: base64 }`
 * - `ClientEncryption.encrypt` outputs object: `{ ciphertext: base64, nonce: base64 }`
 * - Both formats are accepted by `aesGcmDecrypt` for backward compatibility.
 */

export { importAesKey, aesGcmEncrypt, aesGcmDecrypt } from "@/lib/encryption";
