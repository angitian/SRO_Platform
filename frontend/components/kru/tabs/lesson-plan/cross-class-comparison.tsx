"use client";

import { cn } from "@/lib/utils";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { Skeleton } from "../../shared";
import { SrcBadge } from "../../shared";
import { useChartFont } from "@/lib/accessibility/chart-font";
import { TooltipHeader } from "./tooltip-header";

interface CrossClassRow {
  classroom: string;
  mean: number;
  sd: number;
  alignmentScore: number;
  passRate: number;
}

interface CrossClassComparisonProps {
  data: CrossClassRow[];
  loading: boolean;
  mounted: boolean;
}

export function CrossClassComparison({ data, loading, mounted }: CrossClassComparisonProps) {
  const { chartFont } = useChartFont();
  const chartData = data.map((r) => ({
    name: r.classroom,
    "ค่าเฉลี่ย": r.mean,
    "Alignment%": r.alignmentScore,
    "ผ่านเกณฑ์%": r.passRate,
  }));

  return (
    <>
      {/* Cross-Class Grade Comparison Chart */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📊 เปรียบเทียบห้องเรียนในสายชั้น</p>
            <p className="text-xs text-muted-foreground mt-0.5">เปรียบเทียบค่าเฉลี่ยคะแนนสอบ, Alignment%, และอัตราผ่านเกณฑ์รายห้องเรียน</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="w-full h-[220px] min-h-[220px] flex items-center justify-center">
          {!mounted || loading ? (
            <div className="h-[220px] pt-4 flex items-end gap-3 animate-pulse w-full">
              <Skeleton className="h-[50%] w-full" />
              <Skeleton className="h-[80%] w-full" />
              <Skeleton className="h-[30%] w-full" />
              <Skeleton className="h-[90%] w-full" />
              <Skeleton className="h-[60%] w-full" />
            </div>
          ) : chartData.length === 0 ? (
            <div className="text-xs text-muted-foreground">ไม่มีข้อมูลเปรียบเทียบห้องเรียน</div>
          ) : (
            <ResponsiveContainer width="99%" height="100%">
              <BarChart data={chartData} barGap={4} barCategoryGap="30%">
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="name" tick={{ fontSize: chartFont(12) }} />
                <YAxis tick={{ fontSize: chartFont(11) }} domain={[0, 100]} />
                <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid hsl(var(--border))", fontSize: chartFont(12) }} />
                <Legend wrapperStyle={{ fontSize: chartFont(12) }} />
                <Bar dataKey="ค่าเฉลี่ย" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Alignment%" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="ผ่านเกณฑ์%" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Cross-Class Standards Detail Table */}
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-foreground">📑 รายละเอียดสถิติรายห้องเรียน</p>
            <p className="text-xs text-muted-foreground mt-0.5">สถิติสรุปผลการเรียนและการครอบคลุมหลักสูตรแยกตามห้องเรียน</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50">
                <th className="text-left px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="ห้องเรียน" tooltip="ชื่อห้องเรียนและสายชั้นที่ทำการประมวลผลสถิติ (เช่น ป.2/1)" align="left" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="ค่าเฉลี่ย" tooltip="คะแนนเฉลี่ยร้อยละของนักเรียนทุกคนในห้องเรียนจากการประเมิน" align="center" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="SD" tooltip="ค่าเบี่ยงเบนมาตรฐาน (Standard Deviation) บอกระดับความกระจายและความเหลื่อมล้ำของคะแนน" align="center" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="Alignment%" tooltip="ดัชนีความสอดคล้องของผลสัมฤทธิ์การเรียนรู้ในห้องเรียนกับมาตรฐานหลักสูตร" align="center" />
                </th>
                <th className="text-center px-3 py-2.5 font-semibold text-muted-foreground text-xs">
                  <TooltipHeader label="ผ่านเกณฑ์%" tooltip="สัดส่วนเปอร์เซ็นต์ของนักเรียนในห้องเรียนที่สอบผ่านเกณฑ์ (คะแนนตั้งแต่ 60% ขึ้นไป)" align="center" />
                </th>
              </tr>
            </thead>
            <tbody>
              {loading && (
                <tr>
                  <td colSpan={5} className="p-3 animate-pulse">
                    <div className="space-y-2">
                      <div className="h-4 bg-muted rounded w-full" />
                      <div className="h-4 bg-muted/70 rounded w-full" />
                      <div className="h-4 bg-muted/70 rounded w-full" />
                    </div>
                  </td>
                </tr>
              )}
              {!loading && data.length === 0 && (
                <tr><td colSpan={5} className="text-center py-6 text-muted-foreground text-sm">ไม่มีข้อมูลสถิติรายห้องเรียน</td></tr>
              )}
              {data.map((row) => (
                <tr key={row.classroom} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                  <td className="px-3 py-2.5 font-semibold text-foreground">{row.classroom}</td>
                  <td className="px-3 py-2.5 text-center font-bold text-indigo-700 dark:text-indigo-400">{row.mean}%</td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{row.sd}</td>
                  <td className={cn(
                    "px-3 py-2.5 text-center font-semibold",
                    row.alignmentScore >= 80 ? "text-green-600 dark:text-green-400" : row.alignmentScore >= 65 ? "text-yellow-600 dark:text-yellow-400" : "text-red-600 dark:text-red-400"
                  )}>
                    {row.alignmentScore}%
                  </td>
                  <td className="px-3 py-2.5 text-center text-muted-foreground">{row.passRate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
