/**
 * Centralized Teacher Identity Utilities for SRO Platform V2 Frontend
 */

/**
 * Consistently resolve authoritative teacher ID across user object, profile, and auth context.
 * Returns teacher_id if available, falling back to user.id or empty string.
 */
export function getEffectiveTeacherId(user: any): string {
  if (!user) {
    if (typeof window !== "undefined") {
      try {
        const raw = localStorage.getItem("sro_user");
        if (raw) {
          const u = JSON.parse(raw);
          return u?.teacher_id || u?.id || "";
        }
      } catch {}
    }
    return "";
  }
  if (typeof user === "string") return user;
  return user.teacher_id || user.id || (user as any).user_id || "";
}
