"use client";

// SharePanel — สร้าง/ปิดลิงก์สาธารณะของตารางสอนประจำเทอม (time_table.md §6.2/6.3).
// Public viewer เปิดได้โดยไม่ต้อง login — แสดงเฉพาะห้อง/วิชา/ครู/คาบ
// (ไม่มีชื่อนักเรียน — PDPA, ADR-0023) · QR code + พิมพ์/ดาวน์โหลด PDF (A4).

import { useCallback, useEffect, useState } from "react";
import QRCode from "react-qr-code";
import { Check, Copy, Loader2, Link2, Printer, ShieldCheck, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { ShareLink } from "@/types/timetable";

interface SharePanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
}

/** Absolute public URL for a share token (browser-side — server has no host). */
function publicUrl(token: string): string {
  if (typeof window === "undefined") return `/s/${token}`;
  return `${window.location.origin}/s/${token}`;
}

export function SharePanel({ year, semester, onNotice, onError }: SharePanelProps) {
  const [links, setLinks] = useState<ShareLink[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [label, setLabel] = useState("");
  const [copied, setCopied] = useState(false);
  const [activeUrl, setActiveUrl] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await kruApi.getTimetableShares();
      setLinks(res.data ?? []);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "โหลดลิงก์ไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [onError]);

  useEffect(() => {
    load();
  }, [load]);

  const createLink = async () => {
    setCreating(true);
    try {
      const res = await kruApi.createTimetableShare({
        academic_year: year,
        semester,
        label: label || undefined,
      });
      onNotice(`สร้างลิงก์แจกตารางเทอม ${semester} แล้ว — เปิดได้โดยไม่ต้อง login`);
      setLabel("");
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "สร้างลิงก์ไม่สำเร็จ");
    } finally {
      setCreating(false);
    }
  };

  const revokeLink = async (link: ShareLink) => {
    if (!window.confirm(`ปิดลิงก์นี้? ผู้ที่ถือลิงก์จะเปิดดูตารางไม่ได้อีก (ตารางหลักไม่ถูกเปลี่ยน)`)) return;
    try {
      await kruApi.deleteTimetableShare(link.id);
      onNotice(`ปิดลิงก์แล้ว — ยกเลิกการแชร์`);
      if (activeUrl === publicUrl(link.token)) setActiveUrl(null);
      await load();
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ปิดลิงก์ไม่สำเร็จ");
    }
  };

  const copyUrl = async (url: string) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      onNotice("คัดลอกลิงก์แล้ว — แจกให้ครู/นักเรียนได้เลย");
    } catch {
      onError("คัดลอกไม่สำเร็จ — กดเลือก URL แล้วคัดลอกเอง");
    }
  };

  const termLinks = links.filter((l) => l.academic_year === year && l.semester === semester);
  const currentLink = termLinks.find((l) => l.is_active) ?? null;

  return (
    <div className="w-full space-y-4 p-2">
      <div>
        <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
          <Link2 className="h-5 w-5 text-violet-600" /> แจกลิงก์ตารางสอน
        </h2>
        <p className="text-base text-slate-500">
          ลิงก์สาธารณะสำหรับดูตาราง ปี {year} · เทอม {semester} — เปิดได้ **ไม่ต้อง login**
        </p>
        <div className="mt-2 flex items-start gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            แสดงเฉพาะ ห้อง · วิชา · ครู · คาบ — <b>ไม่มีชื่อนักเรียนหรือข้อมูลส่วนตัว</b> (PDPA) ลิงก์เป็นรหัสสุ่ม เปิด/ปิดได้ตลอด
          </span>
        </div>
      </div>

      {loading ? (
        <div className="py-10 text-center text-base text-muted-foreground">กำลังโหลด...</div>
      ) : !currentLink ? (
        <div className="rounded-xl border border-dashed p-6 text-center">
          <p className="text-base text-slate-500">ยังไม่มีลิงก์แจกตารางสำหรับเทอมนี้</p>
          <div className="mx-auto mt-3 flex max-w-sm gap-2">
            <input
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              placeholder="ชื่อลิงก์ เช่น 'แจกผู้ปกครอง 2569 เทอม 1' (ไม่บังคับ)"
              className="flex-1 rounded border px-2 py-1.5 text-base"
            />
            <button
              onClick={createLink}
              disabled={creating}
              className="flex items-center gap-1 rounded-md bg-violet-600 px-3 py-1.5 text-base text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Link2 className="h-4 w-4" />}
              สร้างลิงก์
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border bg-white p-4">
            <div className="mb-2 flex items-center justify-between">
              <div className="text-base font-semibold text-slate-800">
                {currentLink.label ?? `ตารางสอน ${year} เทอม ${semester}`}
              </div>
              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-sm font-medium text-emerald-700">
                กำลังเปิดใช้งาน
              </span>
            </div>
            <div className="flex items-center gap-2">
              <input
                readOnly
                value={publicUrl(currentLink.token)}
                onFocus={(e) => e.target.select()}
                className="min-w-0 flex-1 rounded border bg-slate-50 px-2 py-1.5 font-mono text-sm text-slate-600"
              />
              <button
                onClick={() => copyUrl(publicUrl(currentLink.token))}
                className="flex items-center gap-1 rounded-md bg-slate-700 px-2.5 py-1.5 text-sm text-white hover:bg-slate-800"
              >
                {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? "คัดลอกแล้ว" : "คัดลอก"}
              </button>
              <button
                onClick={() => setActiveUrl(activeUrl ? null : publicUrl(currentLink.token))}
                className="flex items-center gap-1 rounded-md border px-2.5 py-1.5 text-sm text-slate-600 hover:bg-slate-50"
              >
                {activeUrl ? "ซ่อน QR" : "QR code"}
              </button>
              <button
                onClick={() => window.print()}
                className="flex items-center gap-1 rounded-md border px-2.5 py-1.5 text-sm text-slate-600 hover:bg-slate-50 print:hidden"
              >
                <Printer className="h-3.5 w-3.5" /> พิมพ์/PDF
              </button>
              <button
                onClick={() => revokeLink(currentLink)}
                className="flex items-center gap-1 rounded-md border border-red-200 px-2.5 py-1.5 text-sm text-red-600 hover:bg-red-50"
              >
                <Trash2 className="h-3.5 w-3.5" /> ปิดลิงก์
              </button>
            </div>
            <p className="mt-1.5 text-xs text-slate-400">
              ลิงก์นี้แชร์ได้ทั้งครูและนักเรียน — ผู้ที่เปิดจะเห็นตาราง 5×8 ตามห้อง/ครู
            </p>
          </div>

          {activeUrl && (
            <div className="flex flex-col items-center gap-2 rounded-xl border bg-white p-5">
              <QRCode value={activeUrl} size={160} />
              <p className="text-sm text-slate-500">สแกนเพื่อเปิดตารางบนมือถือ</p>
            </div>
          )}

          {/* print hint — only visible on print (A4) */}
          <div className="hidden print:block">
            <p className="mb-2 text-center text-xl font-bold">
              ตารางสอน {year} เทอม {semester} — {currentLink.label ?? ""}
            </p>
            <p className="mb-3 text-center text-sm text-slate-500">
              เปิดจากลิงก์: {publicUrl(currentLink.token)}
            </p>
          </div>
        </div>
      )}

      {links.length > 0 && (
        <div className="rounded-xl border bg-white">
          <div className="border-b px-3 py-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
            ลิงก์ทั้งหมดของโรงเรียน
          </div>
          {links.map((l) => (
            <div key={l.id} className="flex items-center justify-between gap-2 border-b px-3 py-2 text-base last:border-0">
              <div className="min-w-0">
                <div className={cn("truncate font-medium", l.is_active ? "text-slate-800" : "text-slate-400 line-through")}>
                  {l.label ?? `ตารางสอน ${l.academic_year} เทอม ${l.semester}`}
                </div>
                <div className="text-sm text-slate-400">
                  ปี {l.academic_year} · เทอม {l.semester} · {l.is_active ? "เปิดใช้" : "ปิดแล้ว"}
                </div>
              </div>
              <button
                onClick={() => revokeLink(l)}
                className="flex shrink-0 items-center gap-1 rounded border border-red-200 px-2 py-1 text-sm text-red-600 hover:bg-red-50"
              >
                <Trash2 className="h-3 w-3" /> ปิด
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}