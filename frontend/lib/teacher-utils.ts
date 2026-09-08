/**
 * Centralized Teacher Identity Utilities for SRO Platform V2 Frontend
 *
 * Identity model:
 *   - User.id  = auth user identity (login account)
 *   - Teacher.id = KRU teacher identity (from POST /kru/teacher-profile)
 * Keyring / encryption MUST use Teacher.id — never User.id.
 *
 * Resolution strategy (preferred → fallback):
 *   1. Cached Teacher.id in localStorage `kru_teacher_profile` (set by resolveTeacherProfile)
 *   2. user.teacher_id (if backend already attached it to the user object)
 *   3. "" (empty) — caller MUST call resolveTeacherProfile() to fetch authoritative ID
 *
 * NOTE: We deliberately do NOT fall back to user.id — that is a different identity
 * scope and caused cross-teacher keyring lookups in production (see audit C1.* / W1.*).
 */

import { postgresApi } from "@/lib/api";

const TEACHER_PROFILE_CACHE_KEY = "kru_teacher_profile";

interface CachedTeacherProfile {
  id: string;
  cachedAt: number;
}

/**
 * Read the cached authoritative Teacher.id from localStorage without any I/O.
 * Returns "" if not yet resolved — callers should then call resolveTeacherProfile().
 */
export function getCachedTeacherId(): string {
  if (typeof window === "undefined") return "";
  try {
    const raw = localStorage.getItem(TEACHER_PROFILE_CACHE_KEY);
    if (!raw) return "";
    const parsed = JSON.parse(raw) as CachedTeacherProfile;
    if (parsed?.id && typeof parsed.id === "string") return parsed.id;
  } catch {}
  return "";
}

/**
 * Synchronously resolve the best available teacher ID.
 *
 * Order: cached Teacher.id → user.teacher_id → "" (empty).
 * Returns "" when nothing is available so the caller can decide to fetch
 * the authoritative ID via resolveTeacherProfile().
 *
 * @deprecated for cryptographic/keyring use — prefer resolveTeacherProfile()
 *             which guarantees an authoritative Teacher.id. Kept for
 *             non-cryptographic UI hints (e.g. showing a teacher name).
 */
export function getEffectiveTeacherId(user: any): string {
  // 1. Authoritative cached Teacher.id (set by resolveTeacherProfile)
  const cached = getCachedTeacherId();
  if (cached) return cached;

  // 2. user-supplied teacher_id (some auth flows attach it)
  if (user) {
    if (typeof user === "string") return user;
    if (user.teacher_id && typeof user.teacher_id === "string") return user.teacher_id;
  }

  // 3. Legacy localStorage fallback (sro_user) — only honor teacher_id, NOT id
  if (typeof window !== "undefined") {
    try {
      const raw = localStorage.getItem("sro_user");
      if (raw) {
        const u = JSON.parse(raw);
        if (u?.teacher_id && typeof u.teacher_id === "string") return u.teacher_id;
      }
    } catch {}
  }

  // 4. Empty — caller must resolve via resolveTeacherProfile() before
  //    performing keyring / decryption / permission operations.
  return "";
}

/**
 * Resolve the authoritative KRU Teacher.id via POST /kru/teacher-profile.
 * Caches the result in localStorage (`kru_teacher_profile`) so subsequent
 * synchronous calls to getEffectiveTeacherId() / getCachedTeacherId() work.
 *
 * @returns Teacher.id string, or "" if resolution failed.
 */
export async function resolveTeacherProfile(): Promise<string> {
  // 1. Return cached value if present (avoid redundant network calls)
  const cached = getCachedTeacherId();
  if (cached) return cached;

  if (typeof window === "undefined") return "";

  try {
    const res = await postgresApi.post("/kru/teacher-profile");
    const id = res?.data?.id;
    if (id && typeof id === "string") {
      const entry: CachedTeacherProfile = { id, cachedAt: Date.now() };
      try {
        localStorage.setItem(TEACHER_PROFILE_CACHE_KEY, JSON.stringify(entry));
      } catch {}
      return id;
    }
  } catch (err) {
    // Surface failure to caller via empty string; callers should set an
    // error banner instead of silently rendering empty data.
    if (typeof console !== "undefined") {
      console.warn("[teacher-utils] resolveTeacherProfile failed:", err);
    }
  }
  return "";
}

/**
 * Clear the cached Teacher.id (e.g. on logout / profile switch).
 */
export function clearCachedTeacherProfile(): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(TEACHER_PROFILE_CACHE_KEY);
  } catch {}
}
