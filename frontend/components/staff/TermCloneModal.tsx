"use client";

// Term clone confirmation dialog — pick source snapshot + target (year, term),
// preview how many teachers will be copied, then execute clone-term.
import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Copy, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { TermSnapshot } from "@/types/staff-assignment";
import {
  Modal,
  ModalContent,
  ModalDescription,
  ModalFooter,
  ModalHeader,
  ModalTitle,
} from "@/components/ui/modal";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

interface TermCloneModalProps {
  open: boolean;
  onClose: () => void;
  onCloned: () => void;
}

const YEAR_OPTIONS = ["2570", "2569", "2568", "2567"];

export default function TermCloneModal({ open, onClose, onCloned }: TermCloneModalProps) {
  const [terms, setTerms] = useState<TermSnapshot[]>([]);
  const [source, setSource] = useState<{ year: string; term: string } | null>(null);
  const [targetYear, setTargetYear] = useState("2569");
  const [targetTerm, setTargetTerm] = useState("2");
  const [loading, setLoading] = useState(false);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setError(null);
    setDone(null);
    setWorking(false);
    kruApi
      .getStaffTerms()
      .then((res) => {
        const items: TermSnapshot[] = res.data?.items ?? [];
        setTerms(items);
        const first = items[0];
        if (items.length > 0 && first) {
          setSource({ year: first.academic_year, term: first.term });
          // default target = the other term of the same year
          setTargetYear(first.academic_year);
          setTargetTerm(first.term === "1" ? "2" : "1");
        }
      })
      .catch((e) => setError(e?.response?.data?.detail ?? "โหลดรายการเทอมไม่สำเร็จ"));
  }, [open]);

  const sourceSnapshot = useMemo(
    () => terms.find((t) => t.academic_year === source?.year && t.term === source?.term),
    [terms, source]
  );

  const sameTarget = !!(source && source.year === targetYear && source.term === targetTerm);
  const previewText = !sourceSnapshot
    ? "ไม่มีข้อมูลเทอมต้นทาง"
    : sameTarget
      ? "Source และ Target ต้องไม่ใช่เทอมเดียวกัน"
      : `จะคัดลอกภาระงานของครู ${sourceSnapshot.teacher_count} คน ไปยังเทอม ${targetTerm}/${targetYear}`;

  const confirm = async () => {
    if (!source || sameTarget) return;
    setWorking(true);
    setError(null);
    setDone(null);
    try {
      const res = await kruApi.cloneStaffTerm({
        source_year: source.year,
        source_term: source.term,
        target_year: targetYear,
        target_term: targetTerm,
      });
      const d = res.data ?? {};
      setDone(
        `คัดลอกสำเร็จ: ${d.cloned_teachers ?? 0} คน (${d.cloned_assignments ?? 0} รายวิชา)` +
          (d.target_exists ? ` — ข้าม ${d.target_exists} คนที่มีเทอมปลายทางอยู่แล้ว` : "") +
          (d.skipped_inactive ? ` — ข้าม ${d.skipped_inactive} คนที่ปิดใช้งาน` : "")
      );
      onCloned();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "คัดลอกเทอมไม่สำเร็จ");
    } finally {
      setWorking(false);
    }
  };

  return (
    <Modal open={open} onOpenChange={(v) => !v && onClose()}>
      <ModalContent className="max-w-md">
        <ModalHeader>
          <ModalTitle className="flex items-center gap-2">
            <Copy className="h-5 w-5" /> โคลนภาระงานจากเทอมก่อนหน้า
          </ModalTitle>
          <ModalDescription>
            คัดลอกข้อมูลครู + ห้องประจำชั้น + รายวิชา ไปยังเทอมใหม่ (สร้าง snapshot ใหม่ ไม่แก้เทอมเดิม)
          </ModalDescription>
        </ModalHeader>

        <div className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-muted-foreground">Source (เทอมต้นทาง)</label>
            <select
              className="w-full rounded-md border bg-transparent px-3 py-2 text-sm"
              value={source ? `${source.year}-${source.term}` : ""}
              onChange={(e) => {
                const [y = "", t = ""] = e.target.value.split("-");
                if (y && t) setSource({ year: y, term: t });
              }}
              disabled={terms.length === 0}
            >
              {terms.length === 0 && <option value="">ยังไม่มี snapshot</option>}
              {terms.map((t) => (
                <option key={`${t.academic_year}-${t.term}`} value={`${t.academic_year}-${t.term}`}>
                  เทอม {t.term}/{t.academic_year} ({t.teacher_count} คน)
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">Target ปีการศึกษา</label>
              <Input
                list="staff-years"
                value={targetYear}
                onChange={(e) => setTargetYear(e.target.value.replace(/\D/g, "").slice(0, 4))}
              />
              <datalist id="staff-years">
                {YEAR_OPTIONS.map((y) => (
                  <option key={y} value={y} />
                ))}
              </datalist>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">Target เทอม</label>
              <select
                className="w-full rounded-md border bg-transparent px-3 py-2 text-sm"
                value={targetTerm}
                onChange={(e) => setTargetTerm(e.target.value)}
              >
                <option value="1">เทอม 1</option>
                <option value="2">เทอม 2</option>
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2 rounded-md border bg-muted/40 px-3 py-2 text-sm">
            <Badge variant={sameTarget ? "destructive" : "secondary"} className="shrink-0">
              {sameTarget ? <AlertTriangle className="mr-1 h-3 w-3" /> : <CheckCircle2 className="mr-1 h-3 w-3" />}
              Preview
            </Badge>
            <span className="text-muted-foreground">{previewText}</span>
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
              <AlertTriangle className="h-4 w-4" /> {error}
            </div>
          )}
          {done && (
            <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4" /> {done}
            </div>
          )}
        </div>

        <ModalFooter>
          <Button variant="outline" onClick={onClose} disabled={working}>
            ปิด
          </Button>
          <Button onClick={confirm} disabled={working || !sourceSnapshot || sameTarget}>
            {working ? <Loader2 className="mr-1.5 h-4 w-4 animate-spin" /> : <Copy className="mr-1.5 h-4 w-4" />}
            ยืนยันการโคลน
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
