"use client";

// SubstitutePanel — ขั้นตอน [10] ระบบสอนแทน (ฝังใน workspace):
// หาครูแทนตาม วันที่+คาบ (ว่าง/ไม่ว่าง + วิชาที่สอน + ชั่วโมงสะสม) +
// ตาราง Ledger สอนแทนสะสมรายครู (substitute_logs status=approved).
// Reuse API เดิมจาก M6 — ไม่ต้องแก้ backend.

import { useCallback, useEffect, useState } from "react";
import { CalendarDays, Search, UserCheck } from "lucide-react";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import type { SubstituteCandidate } from "@/types/timetable";
import { periodLabels } from "@/types/timetable";

interface SubstitutePanelProps {
  year: string;
  semester: string;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  periodsPerDay?: number;
}

interface LedgerRow {
  teacher_id: string;
  teacher_name: string;
  approved_hours: number;
}

export function SubstitutePanel({ year, semester, onError, periodsPerDay = 8 }: SubstitutePanelProps) {
  const [date, setDate] = useState(() => {
    const d = new Date();
    let dow = d.getDay();
    while (dow === 0 || dow === 6) {
      d.setDate(d.getDate() + 1);
      dow = d.getDay();
    }
    return d.toISOString().slice(0, 10);
  });
  const [period, setPeriod] = useState(1);
  const [candidates, setCandidates] = useState<SubstituteCandidate[]>([]);
  const [ledger, setLedger] = useState<LedgerRow[]>([]);
  const [searching, setSearching] = useState(false);
  const [loaded, setLoaded] = useState(false);

  const loadLedger = useCallback(async () => {
    try {
      const res = await kruApi.getSubstituteLedger({ academic_year: year, semester });
      setLedger(res.data ?? []);
    } catch {
      /* non-fatal */
    }
  }, [year, semester]);

  useEffect(() => {
    loadLedger();
  }, [loadLedger]);

  const findSubs = async () => {
    setSearching(true);
    try {
      const res = await kruApi.findSubstitutes({ date, period });
      setCandidates(res.data?.candidates ?? []);
      setLoaded(true);
    } catch (e: any) {
      onError(e?.response?.data?.detail ?? e?.message ?? "ค้นหาครูแทนไม่สำเร็จ");
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="w-full space-y-4 p-2">
      <div>
        <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
          <UserCheck className="h-5 w-5 text-violet-600" /> ขั้นตอน 10 — ครูสอนแทน & Ledger
        </h2>
        <p className="text-base text-slate-500">
          หาครูที่ว่างสอนแทนตาม วันที่ + คาบ (ปี {year} · เทอม {semester}) — บันทึกชั่วโมงสะสมเพื่อความยุติธรรม
        </p>
      </div>

      {/* find substitutes */}
      <div className="rounded-xl border bg-white p-4">
        <div className="mb-3 flex items-center gap-2 text-base font-medium text-slate-700">
          <CalendarDays className="h-4 w-4" /> หาครูสอนแทน
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={date}
            onChange={(e) => e.target.value && setDate(e.target.value)}
            className="rounded border px-2 py-1.5 text-base"
            aria-label="วันที่"
          />
          <select
            value={period}
            onChange={(e) => setPeriod(Number(e.target.value))}
            className="rounded border px-2 py-1.5 text-base"
            aria-label="คาบ"
          >
            {periodLabels(periodsPerDay).map((p, i) => (
              <option key={p} value={i + 1}>{p}</option>
            ))}
          </select>
          <button
            onClick={findSubs}
            disabled={searching}
            className="flex items-center gap-1.5 rounded-md bg-slate-700 px-3 py-1.5 text-base text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Search className="h-4 w-4" />
            {searching ? "กำลังค้นหา..." : "ค้นหาครูแทน"}
          </button>
        </div>

        {loaded && (
          <div className="mt-3">
            {candidates.length === 0 ? (
              <p className="text-base text-slate-400">ไม่พบครูที่ว่างในวันที่/คาบนี้</p>
            ) : (
              <ul className="space-y-1">
                {candidates.map((c) => (
                  <li
                    key={c.teacher_id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border px-2.5 py-1.5 text-base"
                  >
                    <span>
                      {c.teacher_name}{" "}
                      <span className="text-xs text-slate-400">
                        {c.subject_areas.join(", ") || "ไม่ระบุวิชา"}
                        {c.ledger_hours > 0 ? ` · สอนแทนสะสม ${c.ledger_hours} คาบ` : ""}
                      </span>
                    </span>
                    <span
                      className={cn(
                        "rounded px-1.5 py-0.5 text-xs font-medium",
                        c.free ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-600"
                      )}
                    >
                      {c.free ? "ว่าง" : "ไม่ว่าง"}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* ledger */}
      <div className="overflow-hidden rounded-xl border bg-white">
        <div className="border-b bg-slate-50 px-3 py-2 text-base font-semibold text-slate-700">
          Ledger สอนแทนสะสม (เทอมนี้)
        </div>
        {ledger.length === 0 ? (
          <p className="p-4 text-base text-slate-400">ยังไม่มีชั่วโมงสอนแทนที่อนุมัติ</p>
        ) : (
          <table className="w-full border-collapse text-base">
            <tbody>
              {ledger.slice(0, 20).map((r) => (
                <tr key={r.teacher_id} className="border-b last:border-0">
                  <td className="p-2.5 text-slate-800">{r.teacher_name}</td>
                  <td className="p-2.5 text-right">
                    <span className="font-semibold text-emerald-700">{r.approved_hours} คาบ</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}