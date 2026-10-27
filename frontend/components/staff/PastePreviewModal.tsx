"use client";

// Paste/upload preview — แสดงสรุปก่อนเพิ่มแถวจาก Clipboard หรือไฟล์ Excel
// (ADR-0020 v2): จำนวนที่อ่านได้, แถวไม่ครบ (validateStaffRow), แถวซ้ำ
// (teacher_code+subject_code มีใน grid แล้ว) — ยืนยันแล้วค่อย append.
import { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronRight, ClipboardPaste, FileSpreadsheet, Layers } from "lucide-react";
import { validateStaffRow } from "@/lib/staff-tsv";
import { StaffGridRow, WORKLOAD_LABELS } from "@/types/staff-assignment";
import { groupRowsByTeacher, workloadStatusFor } from "@/lib/staff-assignments";
import {
  Modal,
  ModalContent,
  ModalDescription,
  ModalFooter,
  ModalHeader,
  ModalTitle,
} from "@/components/ui/modal";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface PastePreviewModalProps {
  open: boolean;
  onClose: () => void;
  rows: StaffGridRow[];
  source: string; // "Clipboard" | ชื่อไฟล์ Excel
  existingRows: StaffGridRow[];
  onConfirm: (accepted: StaffGridRow[]) => void;
}

function rowKey(row: StaffGridRow): string | null {
  if (!row.teacher_code && !row.subject_code) return null;
  return `${row.teacher_code ?? ""}|${row.subject_code ?? ""}`;
}

export function PastePreviewModal({ open, onClose, rows, source, existingRows, onConfirm }: PastePreviewModalProps) {
  const [openTeachers, setOpenTeachers] = useState<Set<string>>(new Set());

  const existingKeys = useMemo(() => {
    const set = new Set<string>();
    for (const r of existingRows) {
      const k = rowKey(r);
      if (k) set.add(k);
    }
    return set;
  }, [existingRows]);

  const { accepted, invalid, duplicates } = useMemo(() => {
    const acceptedList: StaffGridRow[] = [];
    const invalidList: Array<{ row: StaffGridRow; msg: string }> = [];
    const dupList: StaffGridRow[] = [];
    const seen = new Set<string>();
    rows.forEach((r, i) => {
      const errs = validateStaffRow(r, i + 1);
      if (errs.length > 0) {
        invalidList.push({ row: r, msg: errs[0] ?? "ข้อมูลไม่ครบ" });
        return;
      }
      const k = rowKey(r);
      if (k && (existingKeys.has(k) || seen.has(k))) {
        dupList.push(r);
        return;
      }
      if (k) seen.add(k);
      acceptedList.push(r);
    });
    return { accepted: acceptedList, invalid: invalidList, duplicates: dupList };
  }, [rows, existingKeys]);

  // Excel remains flat server-side — preview groups accepted rows by teacher
  // (accordion) so it reads like the assignment drawer.
  const groups = useMemo(() => groupRowsByTeacher(accepted), [accepted]);

  const summary = (n: number, label: string, color: string) => (
    <div className="flex items-center gap-2 rounded-md border px-3 py-2 text-sm">
      <span className={cn("h-2 w-2 rounded-full", color)} />
      <span className="font-semibold tabular-nums">{n}</span>
      <span className="text-muted-foreground">{label}</span>
    </div>
  );

  return (
    <Modal open={open} onOpenChange={(v) => !v && onClose()}>
      <ModalContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <ModalHeader>
          <ModalTitle className="flex items-center gap-2">
            {source === "Clipboard" ? (
              <ClipboardPaste className="h-5 w-5" />
            ) : (
              <FileSpreadsheet className="h-5 w-5" />
            )}
            ตรวจสอบก่อนเพิ่ม ({source === "Clipboard" ? "Clipboard" : source})
          </ModalTitle>
          <ModalDescription>
            ระบบอ่านข้อมูลได้ {rows.length} แถว — ตรวจสอบรายการด้านล่างก่อนยืนยัน
          </ModalDescription>
        </ModalHeader>

        <div className="grid grid-cols-2 gap-2">
          {summary(accepted.length, "แถวที่จะเพิ่ม", "bg-emerald-500")}
          {summary(invalid.length, "แถวข้อมูลไม่ครบ", "bg-red-500")}
          {summary(duplicates.length, "แถวซ้ำในตาราง", "bg-amber-500")}
          <div className="flex items-center gap-2 rounded-md border px-3 py-2 text-sm">
            <Layers className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">ตารางปัจจุบัน {existingRows.length} แถว</span>
          </div>
        </div>

        {(invalid.length > 0 || duplicates.length > 0) && (
          <div className="space-y-1.5 rounded-md border border-amber-200 bg-amber-50/60 px-3 py-2 text-xs text-amber-800">
            {invalid.slice(0, 4).map((it, i) => (
              <div key={`inv-${i}`} className="flex items-start gap-1.5">
                <AlertTriangle className="mt-0.5 h-3 w-3 flex-shrink-0" />
                <span>
                  {it.row.teacher_code ?? it.row.first_name} — {it.msg}
                </span>
              </div>
            ))}
            {duplicates.slice(0, 4).map((d, i) => (
              <div key={`dup-${i}`} className="flex items-start gap-1.5">
                <AlertTriangle className="mt-0.5 h-3 w-3 flex-shrink-0" />
                <span>
                  แถวซ้ำ: {d.teacher_code ?? "—"} / {d.subject_code ?? "—"} — ข้าม (ไม่เพิ่มซ้ำ)
                </span>
              </div>
            ))}
            {(invalid.length > 4 || duplicates.length > 4) && (
              <Badge variant="secondary">+ อีก {invalid.length + duplicates.length - 8} รายการ...</Badge>
            )}
          </div>
        )}

        {accepted.length === 0 && (
          <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
            <AlertTriangle className="h-4 w-4" /> ไม่มีแถวที่เพิ่มได้ — แก้ข้อมูลแล้วลองใหม่
          </div>
        )}

        {groups.length > 0 && (
          <div className="max-h-72 space-y-1.5 overflow-y-auto rounded-md border p-2">
            {groups.map((g) => {
              const open = openTeachers.has(g.key);
              const status = workloadStatusFor(g.total_periods);
              return (
                <div key={g.key} className="rounded-md border bg-card">
                  <button
                    onClick={() =>
                      setOpenTeachers((prev) => {
                        const next = new Set(prev);
                        if (next.has(g.key)) next.delete(g.key);
                        else next.add(g.key);
                        return next;
                      })
                    }
                    className="flex w-full flex-wrap items-center gap-2 px-3 py-2 text-left text-sm hover:bg-muted/30"
                  >
                    {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
                    <span className="font-medium">{g.teacher_name || "—"}</span>
                    {g.teacher_code && (
                      <Badge variant="outline" className="font-mono text-[10px]">
                        {g.teacher_code}
                      </Badge>
                    )}
                    {g.department && (
                      <span className="text-xs text-muted-foreground">{g.department}</span>
                    )}
                    {g.homeroom_classrooms.map((h) => (
                      <Badge key={h} variant="secondary" className="text-[10px]">
                        ประจำชั้น {h}
                      </Badge>
                    ))}
                    <Badge
                      variant={status === "OVERLOAD" ? "destructive" : "secondary"}
                      className="ml-auto tabular-nums text-[10px]"
                    >
                      {g.total_periods} คาบ — {WORKLOAD_LABELS[status]}
                    </Badge>
                  </button>
                  {open && (
                    <div className="space-y-1 border-t px-3 py-2">
                      {g.subjects.map((s, i) => (
                        <div key={i} className="flex flex-wrap items-center gap-2 text-xs">
                          <span className="font-mono text-muted-foreground">
                            {s.subject_code || "—"}
                          </span>
                          <span>{s.subject_name || "—"}</span>
                          {s.classroom_name && (
                            <Badge variant="outline" className="text-[10px]">
                              {s.classroom_name}
                            </Badge>
                          )}
                          <span className="text-muted-foreground tabular-nums">
                            {s.periods_per_week} คาบ
                          </span>
                          {s.secondary_teacher_code && (
                            <span className="text-muted-foreground">
                              ร่วมสอน: {s.secondary_teacher_code}
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        <ModalFooter>
          <Button variant="outline" onClick={onClose}>
            ยกเลิก
          </Button>
          <Button variant="kru" disabled={accepted.length === 0} onClick={() => onConfirm(accepted)}>
            <CheckCircle2 className="mr-1.5 h-4 w-4" /> เพิ่ม {accepted.length} แถว
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
