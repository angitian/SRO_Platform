"use client";

import { useState } from "react";
import { SearchableSelect, type SearchableOption } from "@/components/admin/searchable-select";
import { TeacherClassroomAssignmentForm } from "@/components/TeacherClassroomAssignmentForm";
import { AccessibleModal } from "@/components/accessibility/accessible-modal";

// ── Shared types (mirrors SchoolHierarchyPanel) ─────────────────────────────

interface SchoolItem {
  id: string;
  name: string;
  code: string;
  school_mode_enabled: boolean;
  teacher_count: number;
  linked_user_count: number;
}

interface TeacherItem {
  id: string;
  user_id: string | null;
  full_name: string;
  email: string;
  school_id: string | null;
  school_name: string | null;
  username: string | null;
  is_active: boolean;
}

interface UserItem {
  id: string;
  username: string;
  full_name: string;
  email: string;
  role: string;
  school_id: string | null;
  school_name: string | null;
}

// ── Modal shell (wraps AccessibleModal for focus trap + ESC + aria-modal) ───

function ModalShell({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  return (
    <AccessibleModal
      open={true}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={title}
    >
      <div className="max-h-[70vh] overflow-y-auto">{children}</div>
    </AccessibleModal>
  );
}

// ── Link user modal ─────────────────────────────────────────────────────────

export function LinkUserModal({
  teacher,
  users,
  usersLoading,
  onClose,
  onLink,
  loading,
}: {
  teacher: TeacherItem;
  users: UserItem[];
  usersLoading: boolean;
  onClose: () => void;
  onLink: (userId: string) => void;
  loading: boolean;
}) {
  const [selectedUserId, setSelectedUserId] = useState("");

  // Filter: only users with role teacher/viewer who don't already have a school
  const linkableUsers = users.filter(
    (u) => u.role === "teacher" || u.role === "viewer"
  );
  const options: SearchableOption[] = linkableUsers.map((u) => ({
    value: u.id,
    label: u.full_name,
    subLabel: `${u.username} — ${u.email}${u.school_name ? ` (อยู่: ${u.school_name})` : ""}`,
  }));

  return (
    <ModalShell title={`ผูก user ให้ครู: ${teacher.full_name}`} onClose={onClose}>
      <div className="space-y-4">
        <p className="text-sm text-muted-foreground">
          เลือก user ที่จะผูกกับครูท่านนี้ — user ต้องยังไม่มี Teacher profile อื่น
        </p>
        <div>
          <label className="block text-sm font-medium mb-1">User</label>
          <SearchableSelect
            options={options}
            value={selectedUserId}
            onChange={setSelectedUserId}
            placeholder="ค้นหา user (ชื่อ / email)"
            loading={usersLoading}
            emptyText="ไม่พบ user ที่สามารถผูกได้"
            ariaLabel="เลือก user"
          />
        </div>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted transition-colors"
          >
            ยกเลิก
          </button>
          <button
            type="button"
            onClick={() => onLink(selectedUserId)}
            disabled={loading || !selectedUserId}
            className="px-4 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
          >
            {loading ? "กำลังบันทึก..." : "ผูก user"}
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

// ── Move school modal ───────────────────────────────────────────────────────

export function MoveSchoolModal({
  teacher,
  schools,
  onClose,
  onMove,
  loading,
}: {
  teacher: TeacherItem;
  schools: SchoolItem[];
  onClose: () => void;
  onMove: (schoolId: string) => void;
  loading: boolean;
}) {
  const [targetSchoolId, setTargetSchoolId] = useState("");
  const options: SearchableOption[] = schools.map((s) => ({
    value: s.id,
    label: s.name,
    subLabel: `รหัส: ${s.code} · ครู: ${s.teacher_count}`,
  }));

  return (
    <ModalShell title={`ย้ายโรงเรียน: ${teacher.full_name}`} onClose={onClose}>
      <div className="space-y-4">
        <p className="text-sm text-muted-foreground">
          เลือกโรงเรียนปลายทางที่จะย้ายครูท่านนี้ไป
        </p>
        <div>
          <label className="block text-sm font-medium mb-1">โรงเรียนปลายทาง</label>
          <SearchableSelect
            options={options}
            value={targetSchoolId}
            onChange={setTargetSchoolId}
            placeholder="เลือกโรงเรียน"
            loading={false}
            emptyText="ไม่มีโรงเรียนอื่นในระบบ"
            ariaLabel="เลือกโรงเรียนปลายทาง"
          />
        </div>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted transition-colors"
          >
            ยกเลิก
          </button>
          <button
            type="button"
            onClick={() => onMove(targetSchoolId)}
            disabled={loading || !targetSchoolId}
            className="px-4 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
          >
            {loading ? "กำลังย้าย..." : "ย้ายโรงเรียน"}
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

// ── Assign classroom modal ──────────────────────────────────────────────────

export function AssignClassroomModal({
  teacherName,
  onClose,
}: {
  teacherName: string;
  onClose: () => void;
}) {
  return (
    <ModalShell title={`กำหนดห้องเรียน: ${teacherName}`} onClose={onClose}>
      <TeacherClassroomAssignmentForm />
    </ModalShell>
  );
}
