export interface EncryptedData {
  ciphertext: string;
  nonce: string;
}

export class ClientEncryption {
  private key: Uint8Array | null = null;
  private keyVersion: number | null = null;

  async generateKey(): Promise<Uint8Array> {
    return crypto.getRandomValues(new Uint8Array(32));
  }

  async importKey(base64Key: string): Promise<Uint8Array> {
    const binaryString = atob(base64Key);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    this.key = bytes;
    return bytes;
  }

  exportKey(key: Uint8Array): string {
    return btoa(String.fromCharCode(...key));
  }

  async encrypt(plaintext: string, key: Uint8Array, aad?: Uint8Array): Promise<EncryptedData> {
    const nonce = crypto.getRandomValues(new Uint8Array(12));
    const encoder = new TextEncoder();
    const data = encoder.encode(plaintext);

    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key as BufferSource,
      { name: 'AES-GCM' },
      false,
      ['encrypt']
    );

    const encrypted = await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: nonce, additionalData: aad as BufferSource | undefined },
      cryptoKey,
      data as BufferSource
    );

    return {
      ciphertext: btoa(String.fromCharCode(...new Uint8Array(encrypted))),
      nonce: btoa(String.fromCharCode(...nonce))
    };
  }

  async decrypt(encrypted: EncryptedData, key: Uint8Array, aad?: Uint8Array): Promise<string> {
    const ciphertext = Uint8Array.from(atob(encrypted.ciphertext), c => c.charCodeAt(0));
    const nonce = Uint8Array.from(atob(encrypted.nonce), c => c.charCodeAt(0));

    // Pass the view directly: Node's webcrypto rejects a bare ArrayBuffer
    // (browsers accept both) — a Uint8Array works everywhere.
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key as BufferSource,
      { name: 'AES-GCM' },
      false,
      ['decrypt']
    );

    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: nonce, additionalData: aad as BufferSource | undefined },
      cryptoKey,
      ciphertext
    );

    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  }

  /**
   * Phase 4.2: Build the standard AAD payload: `key_version|student_id`.
   * Binds each encrypted student field to its key version and student identity.
   */
  static buildAad(keyVersion: number, studentId: string): Uint8Array {
    return new TextEncoder().encode(`${keyVersion}|${studentId}`);
  }

  async generateAnonymizedId(studentId: string, key: Uint8Array): Promise<string> {
    const encoder = new TextEncoder();
    const data = encoder.encode(studentId);
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key as BufferSource,
      { name: 'HMAC', hash: 'SHA-256' },
      false,
      ['sign']
    );
    
    const signature = await crypto.subtle.sign('HMAC', cryptoKey, data as BufferSource);
    const hash = new Uint8Array(signature);
    const bytes = hash.slice(0, 10);
    return this.base32Encode(bytes);
  }

  private base32Encode(bytes: Uint8Array): string {
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
    let result = '';
    let bits = 0;
    let value = 0;
    
    for (const byte of bytes) {
      value = (value << 8) | byte;
      bits += 8;
      
      while (bits >= 5) {
        result += alphabet[(value >>> (bits - 5)) & 31];
        bits -= 5;
      }
    }
    
    if (bits > 0) {
      result += alphabet[(value << (5 - bits)) & 31];
    }
    
    return result;
  }

  setKey(key: Uint8Array, version: number) {
    this.key = key;
    this.keyVersion = version;
  }

  getKey(): { key: Uint8Array; version: number } | null {
    if (!this.key) return null;
    return { key: this.key, version: this.keyVersion! };
  }

  clearKey() {
    this.key = null;
    this.keyVersion = null;
  }
}

export const encryption = new ClientEncryption();

// ── Phase 4.6: Versioned ciphertext format helpers ──────────────────────────
//
// Standard format: `v1:{ciphertext_b64}:{nonce_b64}`
// The version prefix enables future format migrations. The legacy JSON format
// `{ct, nonce}` is still accepted by `decryptVersioned` for backward compat.

export const CIPHERTEXT_VERSION = "v1";

export function encodeVersionedCiphertext(data: EncryptedData): string {
  return `${CIPHERTEXT_VERSION}:${data.ciphertext}:${data.nonce}`;
}

export function isVersionedCiphertext(s: string): boolean {
  return s.startsWith(`${CIPHERTEXT_VERSION}:`);
}

export function parseVersionedCiphertext(s: string): EncryptedData {
  const parts = s.split(":");
  if (parts.length !== 3 || parts[0] !== CIPHERTEXT_VERSION) {
    throw new Error("Invalid versioned ciphertext format");
  }
  return { ciphertext: parts[1] ?? "", nonce: parts[2] ?? "" };
}

// ── Phase 4.1: Compatibility wrappers for deprecated @/lib/aes-gcm.ts ───────
//
// These functions preserve the JSON string format `{ ct, nonce }` used by
// existing encrypted student data. New code should prefer the `ClientEncryption`
// class methods above, but these wrappers allow all consumers to import from
// a single module without breaking backward compatibility with stored data.

const _NONCE_LENGTH = 12;

function _arrayBufferToBase64(buffer: ArrayBuffer | Uint8Array): string {
  const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i] ?? 0);
  }
  return btoa(binary);
}

function _base64ToArrayBuffer(base64: string): ArrayBuffer {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

/** Import a base64-encoded AES key. Compatible with deprecated aes-gcm.ts. */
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

/**
 * Encrypt plaintext and return JSON string `{ ct, nonce }` (base64).
 * Compatible with deprecated aes-gcm.ts format.
 */
export async function aesGcmEncrypt(plaintext: string, cryptoKey: CryptoKey): Promise<string> {
  const nonce = crypto.getRandomValues(new Uint8Array(_NONCE_LENGTH));
  const data = new TextEncoder().encode(plaintext);

  const ciphertext = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv: nonce },
    cryptoKey,
    data
  );

  return JSON.stringify({
    ct: _arrayBufferToBase64(ciphertext),
    nonce: _arrayBufferToBase64(nonce),
  });
}

/**
 * Decrypt a versioned string `v1:{ct}:{nonce}`, JSON string `{ ct, nonce }`,
 * or `{ ciphertext, nonce }` (base64).
 * Compatible with deprecated aes-gcm.ts format, ClientEncryption output,
 * and Phase 4.6 versioned format.
 */
async function _decryptVersioned(
  ciphertextJson: string,
  cryptoKey: CryptoKey
): Promise<string> {
  // Canonical order is v1:{ciphertext}:{nonce}; an earlier convention wrote
  // v1:{nonce}:{ciphertext}. GCM auth uniquely identifies the correct order —
  // try canonical first, then the swapped interpretation.
  const parsed = parseVersionedCiphertext(ciphertextJson);
  const attempts: Array<{ ciphertext: string; nonce: string }> = [
    { ciphertext: parsed.ciphertext, nonce: parsed.nonce },
    { ciphertext: parsed.nonce, nonce: parsed.ciphertext },
  ];
  let lastError: unknown;
  for (const attempt of attempts) {
    try {
      // Wrap in Uint8Array: browsers accept a bare ArrayBuffer, but Node's
      // webcrypto (used in Jest/CI) rejects it ("3rd argument is not instance
      // of ArrayBuffer, Buffer, TypedArray, or DataView"). A typed view works
      // in both.
      const ciphertext = new Uint8Array(_base64ToArrayBuffer(attempt.ciphertext));
      const nonceBytes = new Uint8Array(_base64ToArrayBuffer(attempt.nonce));
      const decrypted = await crypto.subtle.decrypt(
        { name: "AES-GCM", iv: nonceBytes },
        cryptoKey,
        ciphertext
      );
      return new TextDecoder().decode(decrypted);
    } catch (e) {
      lastError = e;
    }
  }
  // DOMException is not `instanceof Error` in jsdom — surface the real reason.
  throw lastError instanceof Error
    ? lastError
    : new Error(`AES-GCM decryption failed: ${String(lastError)}`);
}

export async function aesGcmDecrypt(ciphertextJson: string, cryptoKey: CryptoKey): Promise<string> {
  // Phase 4.6: versioned format `v1:{ct_b64}:{nonce_b64}` (either field order)
  if (isVersionedCiphertext(ciphertextJson)) {
    return _decryptVersioned(ciphertextJson, cryptoKey);
  }

  // Legacy JSON format
  const payload = JSON.parse(ciphertextJson);
  const ct = payload.ct ?? payload.ciphertext;
  const nonce = payload.nonce ?? payload.iv;
  if (!ct || !nonce) throw new Error("Invalid encrypted payload format");

  // Uint8Array view (see _decryptVersioned — Node webcrypto rejects bare
  // ArrayBuffer; browsers accept both).
  const ciphertext = new Uint8Array(_base64ToArrayBuffer(ct));
  const nonceBytes = new Uint8Array(_base64ToArrayBuffer(nonce));

  const decrypted = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: nonceBytes },
    cryptoKey,
    ciphertext
  );

  return new TextDecoder().decode(decrypted);
}
