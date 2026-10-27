"use client";

// TeacherMergeModal — รวมครูที่ซ้ำ (ADR-0020 v3) ใช้เมื่อแก้ชื่อแล้วภาระงานยัง
// ค้างอยู่คนละคน: เลือกครูเป้าหมาย (คนหลักที่เก็บไว้) + รายการต้นทาง → ยืนยัน
// backend จะย้าย/รวม term assignments + children แล้ว soft-delete ต้นทาง
import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, GitMerge, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { MergeTeachersResponse, TeacherRosterItem } from "@/types/staff-assignment";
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

interface TeacherMergeModalProps {
  open: boolean;
  onClose: () => void;
  teachers: TeacherRosterItem[];
  selectedIds: string[];
  onMerged: () => void;
}

export function TeacherMergeModal({ open, onClose, teachers, selectedIds, onMerged }: TeacherMergeModalProps) {
  const selected = useMemo(
    () => teachers.filter((t) => selectedIds.includes(t.id)),
    [teachers, selectedIds]
  );
  const [targetId, setTargetId] = useState<string>("");
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MergeTeachersResponse | null>(null);

  useEffect(() => {
    if (open) {
      setTargetId(selected[0]?.id ?? "");
      setError(null);
      setResult(null);
      setWorking(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  const sources = selected.filter((t) => t.id !== targetId);

  const confirm = async () => {
    if (!targetId || sources.length === 0) return;
    setWorking(true);
    setError(null);
    setResult(null);
    try {
      const res = await kruApi.mergeStaffTeachers({
        target_teacher_id: targetId,
        source_teacher_ids: sources.map((s) => s.id),
      });
      setResult(res.data ?? {});
      onMerged();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "รวมครูไม่สำเร็จ");
    } finally {
      setWorking(false);
    }
  };

  const target = selected.find((t) => t.id === targetId);

  return (
    <Modal open={open} onOpenChange={(v) => !v && onClose()}>
      <ModalContent className="max-w-lg">
        <ModalHeader>
          <ModalTitle className="flex items-center gap-2">
            <GitMerge className="h-5 w-5" /> รวมครูที่ซ้ำ ({selected.length} คน)
          </ModalTitle>
          <ModalDescription>
            เลือกครูคนหลัก (ข้อมูลที่ถูกต้อง) — ภาระงาน/ห้องประจำชั้นของครูต้นทางจะถูก
            ย้าย/รวมมาให้ แล้วครูต้นทางจะถูกปิดใช้งาน
          </ModalDescription>
        </ModalHeader>

        <div className="space-y-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-muted-foreground">
              ครูเป้าหมาย (คนหลัก — เก็บข้อมูลนี้ไว้)
            </label>
            <div className="space-y-1">
              {selected.map((t) => {
                const active = t.id === targetId;
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setTargetId(t.id)}
                    className={cn(
                      "flex w-full items-center justify-between rounded-md border px-3 py-2 text-left text-sm",
                      active
                        ? "border-indigo-400 bg-indigo-50 dark:bg-indigo-950/40"
                        : "border-input hover:bg-accent"
                    )}
                  >
                    <span className="flex items-center gap-2">
                      <span className={cn("h-2 w-2 rounded-full", active ? "bg-indigo-600" : "bg-muted-foreground/50")} />
                      {t.full_name}
                      <span className="font-mono text-xs text-muted-foreground">{t.teacher_code ?? ""}</span>
                    </span>
                    <Badge variant={active ? "default" : "secondary"}>
                      {active ? "เป้าหมาย" : "ต้นทาง"}
                    </Badge>
                  </button>
                );
              })}
            </div>
          </div>

          {target && sources.length > 0 && (
            <p className="text-xs text-muted-foreground">
              จะรวมภาระงานของครูต้นทาง {sources.length} คน ({sources.map((s) => s.full_name).join(", ")})
              ไปที่ <b>{target.full_name}</b> — วิชาที่ซ้ำกันจะถูกข้าม ไม่เพิ่มซ้ำ
            </p>
          )}

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
              <AlertTriangle className="h-4 w-4" /> {error}
            </div>
          )}
          {result && (
            <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4 flex-shrink-0" />
              <span>
                รวมสำเร็จ: ย้าย snapshot {result.moved_snapshots} · รวมวิชา {result.merged_children}
                {result.skipped_children > 0 && ` · ข้ามซ้ำ ${result.skipped_children}`} ·
                ปิดครูต้นทาง {result.deleted_sources} คน
              </span>
            </div>
          )}
        </div>

        <ModalFooter>
          <Button variant="outline" onClick={onClose} disabled={working}>
            ปิด
          </Button>
          <Button
            variant="destructive"
            onClick={confirm}
            disabled={working || !targetId || sources.length === 0 || !!result}
          >
            {working ? <Loader2 className="mr-1.5 h-4 w-4 animate-spin" /> : <GitMerge className="mr-1.5 h-4 w-4" />}
            ยืนยันการรวม
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
