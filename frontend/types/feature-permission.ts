// Feature Permission Registry types — mirror app/services/permission_service.py
// + app/api/v1/permissions.py (ADR-0021)

export type FeatureTier = "FREE" | "PRO" | "SCHOOL_LICENSE";

export interface PermissionCell {
  role: string;
  default: boolean;          // built-in default matrix
  global: boolean | null;    // global row (null = inherit default)
  school: boolean | null;    // school override (null = inherit global/default)
  effective: boolean;        // resolved value
}

export interface FeaturePermissionRow {
  feature_key: string;
  name: string;
  tier: FeatureTier;
  category: string;
  default_roles: string[];
  admin_allowed: boolean;    // admin (superuser) always allowed
  cells: PermissionCell[];
}

export interface PermissionMatrix {
  roles: string[];
  features: FeaturePermissionRow[];
  school_id: string | null;  // null = global view
}

export interface EffectivePermission {
  feature_key: string;
  allowed: boolean;
}

/** Tri-state for the per-school editor: inherit global/default / allow / deny */
export type SchoolCellState = "inherit" | "allow" | "deny";

export const TIER_LABELS_PERM: Record<FeatureTier, string> = {
  FREE: "ฟรี",
  PRO: "Pro",
  SCHOOL_LICENSE: "School License",
};

export const CATEGORY_LABELS_PERM: Record<string, string> = {
  TEACHING: "จัดการเรียนรู้",
  TIMETABLE: "ตารางและเวลา",
  ADMIN: "งานบริหาร",
  COMPLIANCE: "เอกสาร/ราชการ",
};

/** Cycle a per-school cell: inherit → allow → deny → inherit */
export function cycleSchoolCell(current: SchoolCellState): SchoolCellState {
  if (current === "inherit") return "allow";
  if (current === "allow") return "deny";
  return "inherit";
}

/**
 * Derive the tri-state + effective view for a per-school cell from the matrix.
 * effective = school ?? global ?? default (mirror of the backend resolver).
 */
export function schoolCellView(
  cell: PermissionCell
): { state: SchoolCellState; effective: boolean; source: "school" | "global" | "default" } {
  if (cell.school !== null) {
    return { state: cell.school ? "allow" : "deny", effective: cell.school, source: "school" };
  }
  if (cell.global !== null) {
    return { state: "inherit", effective: cell.global, source: "global" };
  }
  return { state: "inherit", effective: cell.default, source: "default" };
}
