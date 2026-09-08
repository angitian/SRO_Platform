export interface KeyRingEntry {
  key: string;      // Base64 encoded key string
  importedAt: string;
}

export interface TeacherKeyRing {
  keys: Record<number, KeyRingEntry>; // Version number -> Entry
  latest_version: number;
}

export class VersionedKeyRing {
  private storageKey = "kru_versioned_keyrings";

  private loadAll(): Record<string, TeacherKeyRing> {
    if (typeof window === "undefined") return {};
    const raw = localStorage.getItem(this.storageKey);
    if (!raw) return {};
    try {
      return JSON.parse(raw);
    } catch {
      return {};
    }
  }

  private saveAll(data: Record<string, TeacherKeyRing>) {
    if (typeof window === "undefined") return;
    localStorage.setItem(this.storageKey, JSON.stringify(data));
  }

  public storeKey(teacherId: string, version: number, keyB64: string) {
    if (!teacherId || teacherId === "current") {
      console.warn("Skipping storeKey: teacherId is invalid or 'current'");
      return;
    }
    const data = this.loadAll();
    if (!data[teacherId]) {
      data[teacherId] = { keys: {}, latest_version: 0 };
    }
    data[teacherId].keys[version] = {
      key: keyB64,
      importedAt: new Date().toISOString()
    };
    if (version > data[teacherId].latest_version) {
      data[teacherId].latest_version = version;
    }
    this.saveAll(data);
  }

  public getKey(teacherId: string, version: number): string | null {
    if (!teacherId || teacherId === "current") return null;
    const data = this.loadAll();
    const ring = data[teacherId];
    if (!ring || !ring.keys[version]) return null;
    return ring.keys[version].key;
  }

  public getLatestKey(teacherId: string): { key: string; version: number } | null {
    const data = this.loadAll();

    // Try the exact teacherId first (authoritative source).
    if (teacherId && teacherId !== "current") {
      const ring = data[teacherId];
      if (ring && ring.latest_version > 0) {
        const key = ring.keys[ring.latest_version]?.key;
        if (key) return { key, version: ring.latest_version };
      }
    }

    // Fallback: search every keyring and return the highest version available.
    // This keeps getLatestKey consistent with hasKeys() and getKeyWithFallback(),
    // which already fall back across keyrings. Without this, a workspace that
    // derives teacherId from User.id (because the backend user payload does not
    // expose teacher_id) would never find a key stored under Teacher.id, causing
    // student uploads to be silently skipped.
    let best: { key: string; version: number } | null = null;
    for (const tid of Object.keys(data)) {
      const ring = data[tid];
      if (!ring) continue;
      const versions = Object.keys(ring.keys)
        .map(Number)
        .sort((a, b) => b - a);
      for (const version of versions) {
        const key = ring.keys[version]?.key;
        if (key && (best === null || version > best.version)) {
          best = { key, version };
        }
      }
    }
    return best;
  }

  /**
   * Lists every key currently stored locally across all keyrings.
   * Used by the key-management page to surface existing keys (with download
   * actions) instead of only offering "create new key".
   *
   * Returns entries sorted by version descending. The raw key is included so
   * the UI can offer a password-protected export; it never leaves the browser.
   */
  public listAvailableKeys(): Array<{
    teacherId: string;
    version: number;
    key: string;
    importedAt: string;
  }> {
    const data = this.loadAll();
    const out: Array<{ teacherId: string; version: number; key: string; importedAt: string }> = [];
    for (const tid of Object.keys(data)) {
      const ring = data[tid];
      if (!ring) continue;
      for (const verStr of Object.keys(ring.keys)) {
        const ver = Number(verStr);
        const entry = ring.keys[ver];
        if (entry && entry.key) {
          out.push({ teacherId: tid, version: ver, key: entry.key, importedAt: entry.importedAt });
        }
      }
    }
    out.sort((a, b) => b.version - a.version);
    return out;
  }

  public getKeyWithFallback(teacherId: string, targetVersion: number): { key: string; version: number } | null {
    const data = this.loadAll();

    // Try specific teacherId first
    if (teacherId && teacherId !== "current") {
      const ring = data[teacherId];
      if (ring) {
        if (ring.keys[targetVersion]) {
          return { key: ring.keys[targetVersion].key, version: targetVersion };
        }
        const versions = Object.keys(ring.keys)
          .map(Number)
          .sort((a, b) => b - a);
        for (const version of versions) {
          if (ring.keys[version]) {
            return { key: ring.keys[version].key, version };
          }
        }
      }
    }

    // Fallback: search all keyrings (key may be stored under a different ID)
    for (const tid of Object.keys(data)) {
      const ring = data[tid];
      if (!ring) continue;
      if (ring.keys[targetVersion]) {
        return { key: ring.keys[targetVersion].key, version: targetVersion };
      }
    }

    // Last resort: return the first key from any keyring
    for (const tid of Object.keys(data)) {
      const ring = data[tid];
      if (!ring) continue;
      const versions = Object.keys(ring.keys)
        .map(Number)
        .sort((a, b) => b - a);
      for (const version of versions) {
        if (ring.keys[version]) {
          return { key: ring.keys[version].key, version };
        }
      }
    }

    return null;
  }

  public getAllAvailableVersions(teacherId: string): number[] {
    if (!teacherId || teacherId === "current") return [];
    const data = this.loadAll();
    const ring = data[teacherId];
    if (!ring) return [];
    return Object.keys(ring.keys).map(Number).sort((a, b) => b - a);
  }

  public hasKeys(teacherId: string): boolean {
    const data = this.loadAll();
    if (teacherId && teacherId !== "current") {
      const ring = data[teacherId];
      if (ring && Object.keys(ring.keys).length > 0) return true;
    }
    // Fallback: check if any keyring has keys
    for (const tid of Object.keys(data)) {
      const ring = data[tid];
      if (ring && Object.keys(ring.keys).length > 0) return true;
    }
    return false;
  }

  public clearTeacherKeys(teacherId: string) {
    if (!teacherId || teacherId === "current") return;
    const data = this.loadAll();
    delete data[teacherId];
    this.saveAll(data);
  }

  public exportKeyRing(teacherId: string): string | null {
    if (!teacherId || teacherId === "current") return null;
    const data = this.loadAll();
    const ring = data[teacherId];
    if (!ring) return null;
    return JSON.stringify(ring);
  }

  public importKeyRing(teacherId: string, jsonStr: string): boolean {
    if (!teacherId || teacherId === "current") return false;
    try {
      const parsed = JSON.parse(jsonStr);
      if (parsed && typeof parsed === "object" && parsed.keys) {
        const data = this.loadAll();
        if (!data[teacherId]) {
          data[teacherId] = { keys: {}, latest_version: 0 };
        }
        const existingKeys = data[teacherId].keys;
        const incomingKeys = parsed.keys;
        for (const verStr of Object.keys(incomingKeys)) {
          const ver = parseInt(verStr, 10);
          if (!isNaN(ver)) {
            existingKeys[ver] = incomingKeys[verStr];
            if (ver > data[teacherId].latest_version) {
              data[teacherId].latest_version = ver;
            }
          }
        }
        this.saveAll(data);
        return true;
      }
      return false;
    } catch {
      return false;
    }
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

  /**
   * Phase 2.6: Migrate student data from an old key version to a new one.
   *
   * Stores the new key version in the keyring, then invokes the re-encryption
   * pipeline in `lib/reencryption.ts`. The caller is expected to have already
   * generated/obtained the new key (e.g. via the school-mode migration flow).
   */
  async migrateDataToNewVersion(
    teacherId: string,
    oldKeyB64: string,
    newKeyB64: string,
    oldVersion: number,
    newVersion: number,
    onProgress?: (p: import("@/lib/reencryption").ReencryptionProgress) => void
  ): Promise<import("@/lib/reencryption").ReencryptionResult> {
    // Store the new key version before re-encrypting so the keyring is ready
    // even if the caller does not persist it separately.
    this.storeKey(teacherId, newVersion, newKeyB64);

    const { reencryptStudentData } = await import("@/lib/reencryption");
    return reencryptStudentData(
      teacherId,
      oldKeyB64,
      newKeyB64,
      oldVersion,
      newVersion,
      onProgress
    );
  }
}

export const keyring = new VersionedKeyRing();
