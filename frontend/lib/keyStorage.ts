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

  // Key File Operations
  exportKeyFile(key: string, filename: string) {
    const blob = new Blob([key], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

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
