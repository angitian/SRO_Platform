/**
 * ⚠️ DEPRECATED — AES-GCM Encryption Module
 * ==========================================
 * This module is kept for backward compatibility with existing encrypted data.
 * New code should use `ClientEncryption` from `lib/encryption.ts` instead.
 *
 * CRITICAL FORMAT DIFFERENCE:
 * - This module outputs JSON string: `{ ct: base64, nonce: base64 }`
 * - ClientEncryption outputs object: `{ ciphertext: base64, nonce: base64 }`
 * Do NOT mix formats without explicit conversion.
 *
 * TODO: Migrate students/page.tsx (only consumer) to ClientEncryption
 *       after validating backward compat with existing encrypted student data.
 */

const NONCE_LENGTH = 12;

/** @deprecated Use ClientEncryption.importKey() from lib/encryption.ts instead. */
export async function importAesKey(keyB64: string): Promise<CryptoKey> {
  const binary = atob(keyB64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return crypto.subtle.importKey(
    "raw",
    bytes,
    { name: "AES-GCM" },
    false,
    ["encrypt", "decrypt"]
  );
}

/** @deprecated Use ClientEncryption.encrypt() from lib/encryption.ts instead. */
export async function aesGcmEncrypt(plaintext: string, cryptoKey: CryptoKey): Promise<string> {
  const nonce = crypto.getRandomValues(new Uint8Array(NONCE_LENGTH));
  const data = new TextEncoder().encode(plaintext);

  const ciphertext = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv: nonce },
    cryptoKey,
    data
  );

  return JSON.stringify({
    ct: arrayBufferToBase64(ciphertext),
    nonce: arrayBufferToBase64(nonce),
  });
}

function arrayBufferToBase64(buffer: ArrayBuffer | Uint8Array): string {
  let bytes: Uint8Array;
  if (buffer instanceof Uint8Array) {
    bytes = buffer;
  } else {
    bytes = new Uint8Array(buffer);
  }
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i] ?? 0);
  }
  return btoa(binary);
}

function base64ToArrayBuffer(base64: string): ArrayBuffer {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

/** @deprecated Use ClientEncryption.decrypt() from lib/encryption.ts instead. */
export async function aesGcmDecrypt(ciphertextJson: string, cryptoKey: CryptoKey): Promise<string> {
  const payload = JSON.parse(ciphertextJson);
  const ct = payload.ct ?? payload.ciphertext;
  const nonce = payload.nonce ?? payload.iv;
  if (!ct || !nonce) throw new Error("Invalid encrypted payload format");

  const ciphertext = base64ToArrayBuffer(ct);
  const nonceBytes = new Uint8Array(base64ToArrayBuffer(nonce));

  const decrypted = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: nonceBytes },
    cryptoKey,
    ciphertext
  );

  return new TextDecoder().decode(decrypted);
}
