import { keyring } from "@/lib/keyring";

// jest.setup.js provides an in-memory localStorage mock with a real backing
// store. We clear it before each test for isolation.
describe("VersionedKeyRing", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  describe("getLatestKey fallback", () => {
    it("returns the key stored under the exact teacherId", () => {
      keyring.storeKey("teacher-A", 1, "keyA-v1");
      const got = keyring.getLatestKey("teacher-A");
      expect(got).toEqual({ key: "keyA-v1", version: 1 });
    });

    it("falls back across keyrings when the requested teacherId has no key", () => {
      // Reproduces the original bug: workspace only knows user.id, but the
      // key was stored under teacher.id. Without cross-keyring fallback,
      // getLatestKey returned null and student uploads were silently skipped.
      keyring.storeKey("teacher-15b7", 1, "keyTeacher-v1");
      const got = keyring.getLatestKey("user-e1ce");
      expect(got).not.toBeNull();
      expect(got?.key).toBe("keyTeacher-v1");
      expect(got?.version).toBe(1);
    });

    it("returns the highest version across all keyrings when falling back", () => {
      keyring.storeKey("teacher-A", 1, "keyA-v1");
      keyring.storeKey("teacher-B", 3, "keyB-v3");
      keyring.storeKey("teacher-B", 2, "keyB-v2");
      const got = keyring.getLatestKey("user-unknown");
      expect(got).toEqual({ key: "keyB-v3", version: 3 });
    });

    it("prefers the exact teacherId's key over a higher version elsewhere", () => {
      // The exact match is authoritative; fallback is only a last resort.
      keyring.storeKey("teacher-A", 1, "keyA-v1");
      keyring.storeKey("teacher-B", 5, "keyB-v5");
      const got = keyring.getLatestKey("teacher-A");
      expect(got).toEqual({ key: "keyA-v1", version: 1 });
    });

    it("returns null when no keyring has any key", () => {
      expect(keyring.getLatestKey("anyone")).toBeNull();
    });
  });

  describe("hasKeys / getLatestKey invariant", () => {
    it("hasKeys(tid) === true implies getLatestKey(tid) !== null", () => {
      keyring.storeKey("teacher-X", 1, "keyX");
      // Direct match
      expect(keyring.hasKeys("teacher-X")).toBe(true);
      expect(keyring.getLatestKey("teacher-X")).not.toBeNull();
      // Fallback case (different id, key exists elsewhere)
      expect(keyring.hasKeys("user-Y")).toBe(true);
      expect(keyring.getLatestKey("user-Y")).not.toBeNull();
      // No keys at all
      localStorage.clear();
      expect(keyring.hasKeys("user-Y")).toBe(false);
      expect(keyring.getLatestKey("user-Y")).toBeNull();
    });
  });

  describe("listAvailableKeys", () => {
    it("lists every key across all keyrings sorted by version desc", () => {
      keyring.storeKey("teacher-A", 1, "keyA-v1");
      keyring.storeKey("teacher-B", 2, "keyB-v2");
      keyring.storeKey("teacher-B", 5, "keyB-v5");
      const all = keyring.listAvailableKeys();
      expect(all).toHaveLength(3);
      expect(all[0]?.version).toBe(5);
      expect(all[1]?.version).toBe(2);
      expect(all[2]?.version).toBe(1);
      // Each entry carries the raw key + teacherId + importedAt
      expect(all[0]?.key).toBe("keyB-v5");
      expect(all[0]?.teacherId).toBe("teacher-B");
      expect(typeof all[0]?.importedAt).toBe("string");
    });

    it("returns an empty array when nothing is stored", () => {
      expect(keyring.listAvailableKeys()).toEqual([]);
    });
  });
});
