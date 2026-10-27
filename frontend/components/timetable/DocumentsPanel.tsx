"use client";

// DocumentsPanel — ขั้นตอน [7] เอกสารตารางสอน: export Excel (xlsx lib) +
// พิมพ์/ดาวน์โหลด PDF (window.print + @media print CSS A4).
// เลือกดูรายห้อง/รายครู แล้ว export หรือพิมพ์ — ใช้ข้อมูล draft/เผยแพร่ปัจจุบัน.

import { useMemo, useState } from "react";
import { ArrowRight, Download, FileSpreadsheet, Printer } from "lucide-react";
import * as XLSX from "xlsx";
import { cn } from "@/lib/utils";
import type { TimetableSlot } from "@/types/timetable";
import { DAY_LABELS, periodLabels } from "@/types/timetable";
import { BlockCard } from "./BlockCard";
import type { StudioMode } from "./TimetableRail";

interface DocumentsPanelProps {
  year: string;
  semester: string;
  entries: TimetableSlot[];
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  onNavigate: (m: StudioMode) => void;
  periodsPerDay?: number;
}

const DAYS_INDEX = { 1: "จันทร์", 2: "อังคาร", 3: "พุธ", 4: "พฤหัส", 5: "ศุกร์" } as const;

export function DocumentsPanel({ year, semester, entries, onNotice, onError, onNavigate, periodsPerDay = 8 }: DocumentsPanelProps) {
  const [viewBy, setViewBy] = useState<"classroom" | "teacher">("classroom");
  const [selected, setSelected] = useState("");

  const classrooms = useMemo(
    () => Array.from(new Set(entries.map((e) => e.classroom_name))).sort((a, b) => a.localeCompare(b, "th")),
    [entries]
  );
  const teachers = useMemo(
    () => Array.from(new Set(entries.map((e) => e.teacher_name))).sort((a, b) => a.localeCompare(b, "th")),
    [entries]
  );

  const options = viewBy === "classroom" ? classrooms : teachers;
  const effective = selected || options[0] || "";

  const rows = useMemo(() => {
    // 5 days × 8 periods grid for the selected classroom/teacher
    const cellMap = new Map<string, TimetableSlot[]>();
    for (const e of entries) {
      const match = viewBy === "classroom" ? e.classroom_name === effective : e.teacher_name === effective;
      if (!match) continue;
      const key = `${e.day}-${e.period}`;
      const list = cellMap.get(key) ?? [];
      list.push(e);
      cellMap.set(key, list);
    }
    return periodLabels(periodsPerDay).map((_, pi) =>
      DAY_LABELS.map((__, di) => cellMap.get(`${di + 1}-${pi + 1}`) ?? [])
    );
  }, [entries, viewBy, effective, periodsPerDay]);

  const exportExcel = () => {
    if (!effective) {
      onError("ยังไม่มีตารางให้ export — จัดตารางและเผยแพร่ก่อน");
      return;
    }
    try {
      const header = ["คาบ", ...DAY_LABELS];
      const aoa: (string | number)[][] = [header];
      rows.forEach((dayCells, pi) => {
        const line: (string | number)[] = [`คาบ ${pi + 1}`];
        dayCells.forEach((cells) => {
          line.push(cells.map((c) => c.subject_area).join(", ") || "");
        });
        aoa.push(line);
      });
      const ws = XLSX.utils.aoa_to_sheet(aoa);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "ตารางสอน");
      const fname = `timetable-${viewBy === "classroom" ? "room" : "teacher"}-${effective}-${year}-${semester}.xlsx`;
      XLSX.writeFile(wb, fname);
      onNotice(`ดาวน์โหลด Excel แล้ว: ${fname}`);
    } catch (e: any) {
      onError(e?.message ?? "export Excel ไม่สำเร็จ");
    }
  };

  const printPdf = () => {
    if (!effective) {
      onError("ยังไม่มีตารางให้พิมพ์ — จัดตารางและเผยแพร่ก่อน");
      return;
    }
    window.print();
  };

  return (
    <div className="w-full space-y-4 p-2">
      <div>
        <h2 className="flex items-center gap-2 text-xl font-bold text-slate-800">
          <FileSpreadsheet className="h-5 w-5 text-violet-600" /> ขั้นตอน 7 — เอกสารตารางสอน
        </h2>
        <p className="text-base text-slate-500">
          สร้างเอกสารตารางสอน ปี {year} · เทอม {semester} — export Excel หรือพิมพ์ PDF (A4) แจกครู/ปิดประกาศ
        </p>
      </div>

      {/* controls */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="grid grid-cols-2 overflow-hidden rounded-lg border text-sm font-medium">
          <button
            onClick={() => { setViewBy("classroom"); setSelected(""); }}
            className={cn("px-3 py-1.5", viewBy === "classroom" ? "bg-slate-800 text-white" : "bg-white text-slate-600")}
          >
            ดูตามห้อง
          </button>
          <button
            onClick={() => { setViewBy("teacher"); setSelected(""); }}
            className={cn("px-3 py-1.5", viewBy === "teacher" ? "bg-slate-800 text-white" : "bg-white text-slate-600")}
          >
            ดูตามครู
          </button>
        </div>
        <select
          value={effective}
          onChange={(e) => setSelected(e.target.value)}
          className="max-w-[240px] rounded border px-2 py-1.5 text-base"
          aria-label={viewBy === "classroom" ? "เลือกห้อง" : "เลือกครู"}
        >
          {options.map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
        <span className="text-sm text-slate-400">{options.length} รายการ</span>

        <div className="ml-auto flex flex-wrap gap-2">
          <button
            onClick={exportExcel}
            disabled={!effective}
            className="flex items-center gap-1.5 rounded-md bg-emerald-600 px-3 py-1.5 text-base text-white hover:bg-emerald-700 disabled:opacity-40"
          >
            <Download className="h-4 w-4" /> Export Excel
          </button>
          <button
            onClick={printPdf}
            disabled={!effective}
            className="flex items-center gap-1.5 rounded-md bg-slate-700 px-3 py-1.5 text-base text-white hover:bg-slate-800 disabled:opacity-40 print:hidden"
          >
            <Printer className="h-4 w-4" /> พิมพ์/PDF
          </button>
          <button
            onClick={() => onNavigate("share")}
            className="flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-base text-slate-600 hover:bg-slate-50"
          >
            <ArrowRight className="h-4 w-4" /> QR แจก
          </button>
        </div>
      </div>

      {/* printable A4 grid */}
      <div className="overflow-x-auto rounded-xl border bg-white p-2 print:border-0 print:p-0">
        <div className="mb-2 hidden print:block">
          <p className="text-center text-xl font-bold">
            ตารางสอน {viewBy === "classroom" ? "ห้อง" : "ครู"} {effective} — ปี {year} เทอม {semester}
          </p>
        </div>
        <table className="w-full min-w-[680px] border-collapse">
          <thead>
            <tr>
              <th className="border-b border-r bg-slate-50 p-2 text-left text-sm text-slate-500">คาบ</th>
              {DAY_LABELS.map((d) => (
                <th key={d} className="border-b border-r bg-slate-50 p-2 text-center text-base font-semibold text-slate-700">
                  {d}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((dayCells, pi) => (
              <tr key={pi} className="align-top">
                <td className="border-b border-r bg-slate-50 p-2 text-center text-sm font-medium text-slate-500">
                  คาบ {pi + 1}
                </td>
                {dayCells.map((cells, di) => {
                  const first = cells[0];
                  const isSecondHalf =
                    first?.is_double_period && pi > 0
                      ? (rows[pi - 1]?.[di] ?? []).some((c) => c.block_id === first.block_id)
                      : false;
                  return (
                    <td key={di} className="h-16 w-[120px] border-b border-r p-1 align-top">
                      {first && !isSecondHalf && (
                        <BlockCard
                          subject={first.subject_area}
                          teacher={viewBy === "classroom" ? first.teacher_name : first.classroom_name}
                          room={first.room_name}
                          isHomeroom={first.is_homeroom}
                          isDoublePeriod={first.is_double_period}
                          isOutdoorPe={first.is_outdoor_pe}
                          isHeavySubject={first.is_heavy_subject}
                          compact
                          className="mb-0.5"
                        />
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {entries.length === 0 && (
        <p className="text-center text-base text-amber-600">
          ยังไม่มีคาบในตารางนี้ — ไปที่ "ตารางหลัก" (ขั้นตอน 6) จัดอัตโนมัติ + เผยแพร่ก่อน
        </p>
      )}
    </div>
  );
}