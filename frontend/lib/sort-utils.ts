/**
 * Generic sort helpers for admin tables.
 *
 * Unlike `lib/user-table-utils.ts` (which is page-specific), these helpers
 * are field-agnostic: callers pass an accessor function so the same logic
 * works for any row shape. Thai text uses `localeCompare("th")`.
 */

export type SortDir = "asc" | "desc";

export interface SortState<K extends string> {
  key: K | null;
  dir: SortDir;
}

/**
 * Compare two values with Thai-locale string ordering, nulls last.
 * - string → `localeCompare(b, "th")`
 * - number → numeric diff
 * - boolean → false < true (so inactive sorts first when asc)
 * - null/undefined → always sorts last
 */
export function compareValues<T>(
  a: T,
  b: T,
  dir: SortDir = "asc"
): number {
  const factor = dir === "asc" ? 1 : -1;
  const aIsNull = a === null || a === undefined;
  const bIsNull = b === null || b === undefined;
  if (aIsNull && bIsNull) return 0;
  if (aIsNull) return 1; // nulls always last regardless of dir
  if (bIsNull) return -1;

  if (typeof a === "string" && typeof b === "string") {
    return a.localeCompare(b, "th") * factor;
  }
  if (typeof a === "number" && typeof b === "number") {
    return (a - b) * factor;
  }
  if (typeof a === "boolean" && typeof b === "boolean") {
    return (Number(a) - Number(b)) * factor;
  }
  // Fallback: stringify
  return String(a).localeCompare(String(b), "th") * factor;
}

/**
 * Sort rows by an accessor. Returns a new array (does not mutate input).
 * `key === null` returns the array unchanged.
 */
export function sortRows<T, K extends string>(
  rows: T[],
  key: K | null,
  dir: SortDir,
  accessors: Record<K, (row: T) => string | number | boolean | null | undefined>
): T[] {
  if (key === null) return rows;
  const accessor = accessors[key];
  if (!accessor) return rows;
  return [...rows].sort((a, b) => compareValues(accessor(a), accessor(b), dir));
}

/**
 * Toggle sort state: clicking the active column flips direction; clicking
 * a new column resets to ascending on that column.
 */
export function toggleSortState<K extends string>(
  current: SortState<K>,
  nextKey: K
): SortState<K> {
  if (current.key === nextKey) {
    return { key: nextKey, dir: current.dir === "asc" ? "desc" : "asc" };
  }
  return { key: nextKey, dir: "asc" };
}
