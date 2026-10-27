"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, FileUp, FileText, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { useAdminSchool } from "@/lib/context/admin-school-context";
import { AdminSchoolGate, AdminSchoolSelector } from "@/components/admin/AdminSchoolSelector";

interface GovDoc {
  id: string;
  doc_number?: string | null;
  doc_date?: string | null;
  title: string;
  status: string;
  signed_file_url?: string | null;
  created_at?: string | null;
}

const STATUS_LABELS: Record<string, string> = {
  draft: "ร่าง",
  pending_signature: "รอลงนาม",
  signed: "ลงนามแล้ว",
  archived: "เก็บถาวร",
};

export default function GovDocPage() {
  const { adminSchoolId, needsSchoolSelection } = useAdminSchool();
  const [docs, setDocs] = useState<GovDoc[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [lastExtraction, setLastExtraction] = useState<any>(null);
  const [lastDocId, setLastDocId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await kruApi.getGovdocDocuments();
      setDocs(res.data ?? []);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "โหลดเอกสารไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (needsSchoolSelection) return;
    load();
  }, [load, adminSchoolId, needsSchoolSelection]);

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    setExtracting(true);
    setError(null);
    setNotice(null);
    try {
      const res = await kruApi.extractGovdoc(file);
      setLastExtraction(res.data?.extraction);
      setLastDocId(res.data?.document?.id);
      setNotice(`สกัดสำเร็จ: ${res.data?.document?.title} (${res.data?.document?.status})`);
      await load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "สกัดไม่สำเร็จ");
    } finally {
      setExtracting(false);
    }
  };

  const confirm = async (docId: string) => {
    setError(null);
    try {
      const res = await kruApi.confirmGovdoc(docId, lastExtraction ?? undefined);
      setNotice(
        `แปลงเป็นกิจกรรม ${res.data?.connector?.created_events ?? 0} รายการ · งาน ${res.data?.connector?.created_tasks ?? 0} รายการ`
      );
      await load();
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e?.message ?? "ยืนยันไม่สำเร็จ");
    }
  };

  const sign = async (docId: string) => {
    const url = window.prompt("URL ของไฟล์ PDF ที่ลงนามแล้ว:");
    if (!url) return;
    try {
      await kruApi.signGovdoc(docId, url);
      setNotice("ลงนามแล้ว");
      await load();
    } catch (e: any) {
      setError(e?.message ?? "ลงนามไม่สำเร็จ");
    }
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-800">GovDoc / SmartDoc</h1>
          <p className="text-sm text-slate-500">
            สกัดคำสั่ง/หนังสือเวียน (.docx) → JSON → กิจกรรม/งานครูอัตโนมัติ
          </p>
        </div>
        <div className="flex items-center gap-2">
          <AdminSchoolSelector />
          <label className="cursor-pointer rounded bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700 disabled:opacity-50">
            <FileUp className="mr-1 inline h-4 w-4" />
            {extracting ? "กำลังสกัด..." : "อัปโหลด .docx"}
            <input
              type="file"
              accept=".docx"
              className="hidden"
              disabled={extracting}
              onChange={(e) => handleFile(e.target.files?.[0])}
            />
          </label>
          <button className="rounded border px-2 py-1.5 text-sm text-slate-600 hover:bg-slate-50" onClick={load}>
            <RefreshCw className="mr-1 inline h-4 w-4" /> รีโหลด
          </button>
        </div>
      </div>

      {/* admin must pick a school before the school-bound content loads */}
      <AdminSchoolGate>

      {notice && (
        <div className="flex items-center justify-between rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
          <span>{notice}</span>
          <button onClick={() => setNotice(null)} aria-label="ปิด">×</button>
        </div>
      )}
      {error && (
        <div className="whitespace-pre-wrap rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
      )}

      {lastExtraction && lastDocId && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 p-3">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-sm font-medium text-blue-800">
              สกัดแล้ว — ตรวจสอบก่อน confirm (HITL)
            </span>
            <button className="rounded bg-emerald-600 px-3 py-1 text-xs text-white hover:bg-emerald-700" onClick={() => confirm(lastDocId)}>
              <CheckCircle2 className="mr-1 inline h-3.5 w-3.5" /> ยืนยัน → กิจกรรม/งาน
            </button>
          </div>
          <pre className="max-h-64 overflow-auto rounded bg-white p-2 text-xs text-slate-700">
            {JSON.stringify(lastExtraction, null, 2)}
          </pre>
        </div>
      )}

      <div className="rounded-lg border bg-white p-3">
        <div className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-700">
          <FileText className="h-4 w-4" /> สารบัญเอกสาร
        </div>
        {docs.length === 0 && <p className="text-sm text-slate-400">ยังไม่มีเอกสาร</p>}
        <ul className="space-y-1.5">
          {docs.map((d) => (
            <li key={d.id} className="flex items-center justify-between rounded border px-2 py-1.5 text-sm">
              <div>
                <div className="font-medium text-slate-800">{d.title}</div>
                <div className="text-[10px] text-slate-400">
                  {d.doc_number ?? "—"} · {d.doc_date ?? "—"} · {d.created_at ?? ""}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className={cn("rounded px-1.5 text-[10px]", d.status === "signed" ? "bg-emerald-100 text-emerald-700" : "bg-amber-100 text-amber-700")}>
                  {STATUS_LABELS[d.status] ?? d.status}
                </span>
                {d.status !== "signed" && (
                  <button className="text-xs text-blue-600 hover:underline" onClick={() => confirm(d.id)}>
                    confirm
                  </button>
                )}
                {d.status === "pending_signature" && (
                  <button className="text-xs text-emerald-600 hover:underline" onClick={() => sign(d.id)}>
                    ลงนาม
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </div>

      {loading && <div className="text-sm text-slate-400">กำลังโหลด...</div>}

      </AdminSchoolGate>
    </div>
  );
}
