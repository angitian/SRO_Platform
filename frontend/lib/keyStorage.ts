interface StoredKey {
  key: string;
  keyVersion: number;
  importedAt: string;
}

const TEACHER_STORAGE_KEY = 'teacher_encryption_keys';
const SCHOOL_STORAGE_KEY = 'school_encryption_keys';

export class KeyStorage {
  private teacherKeys: Map<string, StoredKey> = new Map();
  private schoolKeys: Map<string, StoredKey> = new Map();

  constructor() {
    if (typeof window !== 'undefined') {
      this.loadFromStorage();
    }
  }

  private loadFromStorage() {
    if (typeof window === 'undefined') return;
    const teacherStored = localStorage.getItem(TEACHER_STORAGE_KEY);
    if (teacherStored) {
      const data = JSON.parse(teacherStored);
      this.teacherKeys = new Map(Object.entries(data));
    }

    const schoolStored = localStorage.getItem(SCHOOL_STORAGE_KEY);
    if (schoolStored) {
      const data = JSON.parse(schoolStored);
      this.schoolKeys = new Map(Object.entries(data));
    }
  }

  private saveToStorage() {
    if (typeof window === 'undefined') return;
    const teacherData = Object.fromEntries(this.teacherKeys);
    localStorage.setItem(TEACHER_STORAGE_KEY, JSON.stringify(teacherData));

    const schoolData = Object.fromEntries(this.schoolKeys);
    localStorage.setItem(SCHOOL_STORAGE_KEY, JSON.stringify(schoolData));
  }

  // Teacher Key Methods
  storeTeacherKey(teacherId: string, key: string, keyVersion: number) {
    this.teacherKeys.set(teacherId, {
      key,
      keyVersion,
      importedAt: new Date().toISOString()
    });
    this.saveToStorage();
  }

  getTeacherKey(teacherId: string): StoredKey | undefined {
    return this.teacherKeys.get(teacherId);
  }

  removeTeacherKey(teacherId: string) {
    this.teacherKeys.delete(teacherId);
    this.saveToStorage();
  }

  // School Key Methods
  storeSchoolKey(schoolId: string, key: string, keyVersion: number) {
    this.schoolKeys.set(schoolId, {
      key,
      keyVersion,
      importedAt: new Date().toISOString()
    });
    this.saveToStorage();
  }

  getSchoolKey(schoolId: string): StoredKey | undefined {
    return this.schoolKeys.get(schoolId);
  }

  removeSchoolKey(schoolId: string) {
    this.schoolKeys.delete(schoolId);
    this.saveToStorage();
  }

  // Key File Operations — Password-Protected (recommended)

  /**
   * Export a key to a password-protected file.
   * Uses PBKDF2 key derivation + AES-256-GCM encryption.
   *
   * File format (JSON):
   * {
   *   "version": 1,
   *   "kdf": "PBKDF2",
   *   "kdf_iterations": 100000,
   *   "kdf_salt": "<base64>",
   *   "cipher": "AES-256-GCM",
   *   "iv": "<base64>",
   *   "ciphertext": "<base64>"
   * }
   */
  async exportKeyFileProtected(key: string, filename: string, password: string): Promise<void> {
    if (!password || password.length < 8) {
      throw new Error("Password must be at least 8 characters long");
    }

    const encoder = new TextEncoder();
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const iv = crypto.getRandomValues(new Uint8Array(12));

    // Derive AES key from password using PBKDF2
    const baseKey = await crypto.subtle.importKey(
      "raw",
      encoder.encode(password),
      "PBKDF2",
      false,
      ["deriveKey"]
    );

    const aesKey = await crypto.subtle.deriveKey(
      {
        name: "PBKDF2",
        salt: salt as BufferSource,
        iterations: 100000,
        hash: "SHA-256",
      },
      baseKey,
      { name: "AES-GCM", length: 256 },
      false,
      ["encrypt"]
    );

    // Encrypt the key material
    const ciphertext = await crypto.subtle.encrypt(
      { name: "AES-GCM", iv: iv as BufferSource },
      aesKey,
      encoder.encode(key)
    );

    // Build the protected file payload
    const payload = {
      version: 1,
      kdf: "PBKDF2",
      kdf_iterations: 100000,
      kdf_salt: this._toBase64(salt),
      cipher: "AES-256-GCM",
      iv: this._toBase64(iv),
      ciphertext: this._toBase64(new Uint8Array(ciphertext)),
    };

    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename.endsWith(".json") ? filename : `${filename}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  /**
   * Import a key from a password-protected file.
   * Throws if the password is wrong or the file is tampered (AES-GCM auth tag).
   */
  async importKeyFileProtected(file: File, password: string): Promise<string> {
    const text = await file.text();
    let payload: any;
    try {
      payload = JSON.parse(text);
    } catch {
      throw new Error("Invalid key file format — not valid JSON");
    }

    if (!payload.version || !payload.ciphertext || !payload.iv || !payload.kdf_salt) {
      throw new Error("Invalid key file — missing required fields");
    }

    if (payload.cipher !== "AES-256-GCM") {
      throw new Error(`Unsupported cipher: ${payload.cipher}`);
    }

    const salt = this._fromBase64(payload.kdf_salt);
    const iv = this._fromBase64(payload.iv);
    const ciphertext = this._fromBase64(payload.ciphertext);

    const encoder = new TextEncoder();
    const baseKey = await crypto.subtle.importKey(
      "raw",
      encoder.encode(password),
      "PBKDF2",
      false,
      ["deriveKey"]
    );

    const aesKey = await crypto.subtle.deriveKey(
      {
        name: "PBKDF2",
        salt: salt as BufferSource,
        iterations: payload.kdf_iterations || 100000,
        hash: "SHA-256",
      },
      baseKey,
      { name: "AES-GCM", length: 256 },
      false,
      ["decrypt"]
    );

    try {
      const decrypted = await crypto.subtle.decrypt(
        { name: "AES-GCM", iv: iv as BufferSource },
        aesKey,
        ciphertext as BufferSource
      );
      return new TextDecoder().decode(decrypted);
    } catch {
      throw new Error("Failed to decrypt key file — wrong password or file is corrupted/tampered");
    }
  }

  private _toBase64(bytes: Uint8Array): string {
    let binary = "";
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]!);
    }
    return btoa(binary);
  }

  private _fromBase64(b64: string): Uint8Array {
    const binary = atob(b64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
  }

  // Legacy plaintext export/import — DEPRECATED, use password-protected versions

  /** @deprecated Use exportKeyFileProtected instead */
  exportKeyFile(key: string, filename: string) {
    const blob = new Blob([key], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  /** @deprecated Use importKeyFileProtected instead */
  async importKeyFile(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        resolve(e.target?.result as string);
      };
      reader.onerror = reject;
      reader.readAsText(file);
    });
  }

  clearAll() {
    this.teacherKeys.clear();
    this.schoolKeys.clear();
    localStorage.removeItem(TEACHER_STORAGE_KEY);
    localStorage.removeItem(SCHOOL_STORAGE_KEY);
  }
}

export function hasTeacherEncryptionKey(): boolean {
  if (typeof window === "undefined") return false;
  
  // Check old storage system
  const raw = localStorage.getItem(TEACHER_STORAGE_KEY);
  if (raw) {
    try {
      const obj = JSON.parse(raw);
      if (Object.keys(obj).length > 0) return true;
    } catch {
      // Continue to check new system
    }
  }
  
  // Check new keyring system
  const keyringRaw = localStorage.getItem("kru_versioned_keyrings");
  if (keyringRaw) {
    try {
      const obj = JSON.parse(keyringRaw);
      return Object.keys(obj).length > 0;
    } catch {
      return false;
    }
  }
  
  return false;
}

export const keyStorage = new KeyStorage();
