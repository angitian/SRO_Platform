"use client";

import { cn } from "@/lib/utils";
import { AlertTriangle } from "lucide-react";
import { SrcBadge, StatusBadge } from "../../shared";
import { TooltipHeader } from "./tooltip-header";

interface CurriculumStandard {
  code: string;
  name: string;
  body: string;
  covered: number;
  total: number;
  score: number;
  status: "pass" | "warn" | "fail";
}

interface AlignmentTableProps {
  standards: CurriculumStandard[];
  loading: boolean;
  hasTriedLoad: boolean;
}

export function AlignmentTable({ standards, loading, hasTriedLoad }: AlignmentTableProps) {
  const hasDiscrepancy = standards.some((s) => s.status === "fail");
  const failedStandards = standards.filter((s) => s.status === "fail");

  return (
    <>
      {hasDiscrepancy && (
        <div className="bg-gradient-to-r from-amber-50 to-orange-50 dark:from-amber-950/40 dark:to-orange-950/40 border border-amber-300 dark:border-amber-800 rounded-2xl p-4">
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 bg-gradient-to-r from-amber-500 to-orange-500 rounded-lg flex items-center justify-center shrink-0">
              <AlertTriangle className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2 mb-1 flex-wrap">
                <p className="text-sm font-semibold text-amber-800 dark:text-amber-300">⚠️ Discrepancy Alert — พบมาตรฐานที่ไม่ผ่านเกณฑ์</p>
                <SrcBadge type="db" />
              </div>
              <p className="text-sm text-amber-700 dark:text-amber-400">
                มาตรฐาน <strong>{failedStandards.map((s) => s.code).join(", ")}</strong>{" "}
                มี Alignment Score ต่ำกว่า 60% แสดงว่าแผนการสอนไม่ครอบคลุมวัตถุประสงค์หลักสูตรบางข้อ
                แนะนำให้ครูตรวจสอบและปรับแผนการสอนให้สอดคล้องมากขึ้น
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="bg-card border border-border rounded-xl p-5 shadow-sm text-card-foreground">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground flex items-center gap-1.5">📋 คะแนน Curriculum Alignment Score</p>
            <p className="text-xs text-muted-foreground mt-0.5">วัดความสอดคล้องระหว่างวัตถุประสงค์การเรียนรู้ (LO) กับมาตรฐานหลักสูตร สพฐ.</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-muted/40 border-b border-border">
                <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs rounded-tl-xl">
                  <TooltipHeader label="รหัสมาตรฐาน" tooltip="รหัสอ้างอิงมาตรฐานหลักสูตรแกนกลาง สพฐ. (เช่น ต 1.1, ค 1.1)" align="left" />
                </th>
                <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="ชื่อมาตรฐาน" tooltip="คำอธิบายสาระสำคัญและมาตรฐานการเรียนรู้ตามหลักสูตร" align="left" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="หน่วยงาน" tooltip="องค์กรหรือหลักสูตรที่อ้างอิง (เช่น OBEC = สพฐ.)" align="center" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="LO ครอบคลุม" tooltip="จำนวนวัตถุประสงค์การเรียนรู้ (Learning Objectives) ที่ครอบคลุมมาตรฐานนี้" align="center" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="Score%" tooltip="คะแนนความสอดคล้องร้อยละของแผนการสอนกับมาตรฐานหลักสูตร (LO ครอบคลุม ÷ LO รวม × 100)" align="center" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs rounded-tr-xl">
                  <TooltipHeader label="สถานะ" tooltip="ระดับความสอดคล้อง: ผ่าน (≥80%), ต้องปรับปรุง (65-79%), ไม่ผ่าน (<65%)" align="center" />
                </th>
              </tr>
            </thead>
            <tbody>
              {loading && !hasTriedLoad && (
                <tr>
                  <td colSpan={6} className="p-3 animate-pulse">
                    <div className="space-y-2">
                      <div className="h-4 bg-muted rounded w-full" />
                      <div className="h-4 bg-muted/70 rounded w-full" />
                      <div className="h-4 bg-muted/70 rounded w-full" />
                    </div>
                  </td>
                </tr>
              )}
              {!loading && standards.length === 0 && (
                <tr><td colSpan={6} className="text-center py-6 text-muted-foreground text-sm">ไม่มีข้อมูลมาตรฐานหลักสูตร</td></tr>
              )}
              {standards.map((s, i) => (
                <tr key={s.code} className={cn("border-t border-border/50", i % 2 === 1 && "bg-muted/20")}>
                  <td className="px-3 py-2.5 font-bold text-indigo-700 dark:text-indigo-400">{s.code}</td>
                  <td className="px-3 py-2.5 text-foreground">{s.name}</td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{s.body}</td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{s.covered}/{s.total}</td>
                  <td className={cn(
                    "px-3 py-2.5 text-center font-bold",
                    s.score >= 80 ? "text-green-700 dark:text-green-400" : s.score >= 65 ? "text-yellow-600 dark:text-yellow-400" : "text-red-600 dark:text-red-400"
                  )}>
                    {s.score}%
                    <div className="w-full bg-muted rounded-full h-1 mt-1">
                      <div
                        className={cn("h-1 rounded-full", s.score >= 80 ? "bg-green-500" : s.score >= 65 ? "bg-yellow-400" : "bg-red-500")}
                        style={{ width: `${s.score}%` }}
                      />
                    </div>
                  </td>
                  <td className="px-3 py-2.5 text-center"><StatusBadge status={s.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-muted-foreground mt-3">* ≥80% = ผ่าน · 65–79% = ต้องปรับปรุง · &lt;65% = ไม่ผ่าน</p>
      </div>
    </>
  );
}
