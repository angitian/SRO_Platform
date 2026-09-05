"use client";

import { AccessibleModal } from "@/components/accessibility/accessible-modal";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: "danger" | "neutral";
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * Custom confirmation dialog built on AccessibleModal (focus trap + ESC +
 * aria-modal). Replaces native `confirm()` for destructive RBAC actions
 * (unlink user, delete assignment) so the flow is keyboard-accessible and
 * visually consistent with the rest of the admin surface.
 */
export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "ยืนยัน",
  cancelLabel = "ยกเลิก",
  tone = "neutral",
  loading = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  return (
    <AccessibleModal
      open={open}
      onOpenChange={(o) => {
        if (!o && !loading) onCancel();
      }}
      title={title}
      description={description}
    >
      <div className="flex justify-end gap-2 mt-2">
        <button
          type="button"
          onClick={onCancel}
          disabled={loading}
          className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted transition-colors disabled:opacity-50"
        >
          {cancelLabel}
        </button>
        <button
          type="button"
          onClick={onConfirm}
          disabled={loading}
          className={`px-4 py-2 text-sm rounded-lg text-white transition-colors disabled:opacity-50 ${
            tone === "danger"
              ? "bg-red-600 hover:bg-red-700"
              : "bg-indigo-600 hover:bg-indigo-700"
          }`}
        >
          {loading ? "กำลังดำเนินการ..." : confirmLabel}
        </button>
      </div>
    </AccessibleModal>
  );
}
