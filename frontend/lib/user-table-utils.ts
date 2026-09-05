/**
 * Pure sort/filter helpers for the /admin/users table.
 *
 * Extracted from the page component so the logic is testable in isolation
 * (Jest) and reusable if the same table shape appears elsewhere. All
 * functions are side-effect free and operate on a generic user shape so
 * they don't couple to the page's exact `User` interface.
 */

export type SortKey =
  | "full_name"
  | "username"
  | "email"
  | "school_name"
  | "role"
  | "status"
  | null;

export type SortDir = "asc" | "desc";

/** Stable ordering for roles (admin highest). */
export const ROLE_ORDER: Record<string, number> = {
  admin: 0,
  school_admin: 1,
  teacher: 2,
  viewer: 3,
};

export interface UserFilterOptions {
  /** "all" | schoolId */
  schoolFilter: string;
  /** "all" | admin | school_admin | teacher | viewer */
  roleFilter: string;
  /** "all" | "active" | "inactive" */
  statusFilter: string;
  /** trimmed, lowercased multi-field query (empty string = no text filter) */
  query: string;
}

export interface SortState {
  key: SortKey;
  dir: SortDir;
}

/** Minimal user shape required by filter/sort. */
export interface UserLike {
  full_name?: string | null;
  username?: string | null;
  email?: string | null;
  school_id?: string | null;
  school_name?: string | null;
  role: string;
  is_active: boolean;
}

/**
 * Apply AND across school / role / status / query filters.
 * query is OR across full_name, username, email (case-insensitive).
 */
export function filterUsers<T extends UserLike>(
  users: T[],
  opts: UserFilterOptions
): T[] {
  const q = opts.query;
  return users.filter((u) => {
    if (opts.schoolFilter !== "all" && u.school_id !== opts.schoolFilter) {
      return false;
    }
    if (opts.roleFilter !== "all" && u.role !== opts.roleFilter) {
      return false;
    }
    if (opts.statusFilter === "active" && !u.is_active) return false;
    if (opts.statusFilter === "inactive" && u.is_active) return false;
    if (!q) return true;
    return (
      (u.full_name?.toLowerCase().includes(q) ?? false) ||
      (u.username?.toLowerCase().includes(q) ?? false) ||
      (u.email?.toLowerCase().includes(q) ?? false)
    );
  });
}

/**
 * Sort users by the given key/direction.
 * - Text fields use `localeCompare(b, "th")` so Thai ordering is correct.
 * - role uses ROLE_ORDER (admin first).
 * - status sorts active before inactive.
 * - key === null returns the array unchanged (stable).
 */
export function sortUsers<T extends UserLike>(
  users: T[],
  key: SortKey,
  dir: SortDir
): T[] {
  if (key === null) return users;
  const factor = dir === "asc" ? 1 : -1;
  const cmp = (a: T, b: T): number => {
    switch (key) {
      case "full_name":
        return (a.full_name ?? "").localeCompare(b.full_name ?? "", "th") * factor;
      case "username":
        return (a.username ?? "").localeCompare(b.username ?? "", "th") * factor;
      case "email":
        return (a.email ?? "").localeCompare(b.email ?? "", "th") * factor;
      case "school_name":
        return (a.school_name ?? "").localeCompare(b.school_name ?? "", "th") * factor;
      case "role": {
        const ar = ROLE_ORDER[a.role] ?? 99;
        const br = ROLE_ORDER[b.role] ?? 99;
        return (ar - br) * factor;
      }
      case "status": {
        // active (true) first when asc
        const av = a.is_active ? 0 : 1;
        const bv = b.is_active ? 0 : 1;
        return (av - bv) * factor;
      }
      default:
        return 0;
    }
  };
  return [...users].sort(cmp);
}

/**
 * Toggle sort state: clicking the active column flips direction; clicking
 * a new column resets to ascending on that column.
 */
export function toggleSort(
  current: SortState,
  nextKey: Exclude<SortKey, null>
): SortState {
  if (current.key === nextKey) {
    return { key: nextKey, dir: current.dir === "asc" ? "desc" : "asc" };
  }
  return { key: nextKey, dir: "asc" };
}
