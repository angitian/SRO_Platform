"use client";

import { useState, useEffect, useCallback } from "react";
import {
  BookOpen,
  Loader2,
  AlertCircle,
  Download,
  CheckCircle2,
  XCircle,
  MinusCircle,
} from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { postgresApi } from "@/lib/api";
import { loadCoursesWithFallback } from "@/lib/course-source";
import { Button } from "@/components/ui/button";
import { toast } from "@/lib/store/toast-store";

// ── Types ────────────────────────────────────────────────────────────────────
interface AlignmentRow {
  indicatorId: string;
  indicatorText: string;
  strand: string;
  subjectArea: string;
  grade: string;
  courses: Array<{
    courseId: string;
    courseName: string;
    matched: boolean;
    score?: number | null;
  }>;
  coverage: number; // percentage of courses that matched
}

interface OBECAlignmentMatrixProps {
  /** Optional: filter by subject area */
  subjectFilter?: string;
  /** Optional: filter by academic year */
  yearFilter?: string;
}

// ── Component ────────────────────────────────────────────────────────────────
export function OBECAlignmentMatrix({ subjectFilter, yearFilter }: OBECAlignmentMatrixProps) {
  const [rows, setRows] = useState<AlignmentRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Fetch all courses — classrooms first, academic_contexts fallback (audit C2.10)
      const courses = await loadCoursesWithFallback();

      // Filter by subject/year if provided
      const filteredCourses = courses.filter((c) => {
        if (subjectFilter && c.subject_area !== subjectFilter) return false;
        if (yearFilter && c.academic_year !== yearFilter) return false;
        return true;
      });

      if (filteredCourses.length === 0) {
        setRows([]);
        setLoading(false);
        return;
      }

      // 2. Fetch curriculum alignment for each course
      const alignmentResults = await Promise.allSettled(
        filteredCourses.map((c) =>
          kruApi.getCurriculumAlignment(c.id).then((res: any) => ({
            courseId: c.id,
            courseName: c.name,
            subjectArea: c.subject_area,
            grade: c.grade_label || "—",
            alignment: res?.data,
          }))
        )
      );

      // 3. Build matrix: collect all unique OBEC indicators across courses
      const indicatorMap = new Map<string, {
        indicatorId: string;
        indicatorText: string;
        strand: string;
        subjectArea: string;
        grade: string;
        courses: Map<string, { matched: boolean; score: number | null }>;
      }>();

      for (const result of alignmentResults) {
        if (result.status !== "fulfilled") continue;
        const { courseId, courseName, subjectArea, grade, alignment } = result.value;
        const indicators = alignment?.indicators || alignment?.items || [];

        for (const ind of indicators) {
          const id = ind.indicator_id || ind.id || ind.code;
          if (!id) continue;
          if (!indicatorMap.has(id)) {
            indicatorMap.set(id, {
              indicatorId: id,
              indicatorText: ind.text || ind.description || ind.title || "",
              strand: ind.strand || ind.strand_name || "—",
              subjectArea: subjectArea || "—",
              grade: grade || "—",
              courses: new Map(),
            });
          }
          const entry = indicatorMap.get(id)!;
          entry.courses.set(courseId, {
            matched: true,
            score: ind.score ?? ind.confidence ?? null,
          });
        }
      }

      // 4. Build rows with coverage
      const matrixRows: AlignmentRow[] = Array.from(indicatorMap.values()).map((entry) => {
        const courses = filteredCourses.map((c: any) => ({
          courseId: c.id,
          courseName: c.name,
          matched: entry.courses.get(c.id)?.matched ?? false,
          score: entry.courses.get(c.id)?.score ?? null,
        }));
        const matchedCount = courses.filter((c: any) => c.matched).length;
        return {
          indicatorId: entry.indicatorId,
          indicatorText: entry.indicatorText,
          strand: entry.strand,
          subjectArea: entry.subjectArea,
          grade: entry.grade,
          courses,
          coverage: filteredCourses.length > 0
            ? Math.round((matchedCount / filteredCourses.length) * 100)
            : 0,
        };
      });

      // Sort by strand then indicator ID
      matrixRows.sort((a, b) =>
        a.strand.localeCompare(b.strand) || a.indicatorId.localeCompare(b.indicatorId)
      );

      setRows(matrixRows);
    } catch (err: any) {
      setError(err?.message || "โหลดข้อมูล OBEC alignment ไม่สำเร็จ");
    } finally {
      setLoading(false);
    }
  }, [subjectFilter, yearFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // ── Export CSV (anonymized — no student names, only indicator IDs + coverage) ──
  const handleExportCSV = () => {
    if (rows.length === 0) return;
    setExporting(true);
    try {
      const courseNames = rows[0]?.courses.map((c) => c.courseName) || [];
      const header = ["ตัวชี้วัด", "สายการเรียน", "กลุ่มสาระ", "ระดับชั้น", "Coverage (%)", ...courseNames];
      const csvLines = [header.join(",")];

      for (const row of rows) {
        const cells = [
          `"${row.indicatorId}"`,
          `"${row.strand}"`,
          `"${row.subjectArea}"`,
          `"${row.grade}"`,
          row.coverage.toString(),
          ...row.courses.map((c) => (c.matched ? "✓" : "—")),
        ];
        csvLines.push(cells.join(","));
      }

      const csv = "\uFEFF" + csvLines.join("\n"); // BOM for Thai encoding
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `obec-alignment-matrix-${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      toast.success("ส่งออก CSV สำเร็จ", `ดาวน์โหลด ${rows.length} ตัวชี้วัด`);
    } catch (err: any) {
      toast.error("ส่งออก CSV ไม่สำเร็จ", err?.message || "กรุณาลองอีกครั้ง");
    } finally {
      setExporting(false);
    }
  };

  // ── Render ─────────────────────────────────────────────────────────────────
  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-5 h-5 animate-spin text-indigo-600" />
        <span className="ml-2 text-sm text-muted-foreground">กำลังโหลด OBEC alignment...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center gap-2 py-3 px-4 bg-destructive/10 border border-destructive/30 rounded-xl text-destructive text-sm">
        <AlertCircle className="w-4 h-4 shrink-0" /> {error}
      </div>
    );
  }

  if (rows.length === 0) {
    return (
      <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
        ยังไม่มีข้อมูล OBEC alignment — อัปโหลดแผนการสอนแล้วสกัดข้อมูลเพื่อดูตารางเมทริกซ์
      </div>
    );
  }

  const courseNames = rows[0]?.courses.map((c) => c.courseName) || [];

  return (
    <div>
      {/* Toolbar */}
      <div className="flex items-center justify-between mb-3">
        <div className="text-sm text-muted-foreground">
          {rows.length} ตัวชี้วัด × {courseNames.length} วิชา
        </div>
        <Button variant="outline" size="sm" onClick={handleExportCSV} disabled={exporting}>
          <Download className="w-4 h-4 mr-1" />
          {exporting ? "กำลังส่งออก..." : "ส่งออก CSV (anonymized)"}
        </Button>
      </div>

      {/* Matrix table — horizontal scroll on mobile */}
      <div className="bg-card border border-border rounded-xl overflow-x-auto">
        <table className="w-full text-xs" role="table" aria-label="OBEC Alignment Matrix">
          <thead className="bg-muted/50">
            <tr>
              <th scope="col" className="text-left p-2 font-medium text-muted-foreground sticky left-0 bg-muted/50 z-10 min-w-[200px]">
                ตัวชี้วัด
              </th>
              <th scope="col" className="text-left p-2 font-medium text-muted-foreground min-w-[100px]">สายการเรียน</th>
              <th scope="col" className="text-center p-2 font-medium text-muted-foreground">Coverage</th>
              {courseNames.map((name) => (
                <th key={name} scope="col" className="text-center p-2 font-medium text-muted-foreground min-w-[80px]">
                  {name.length > 15 ? name.slice(0, 13) + "..." : name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.indicatorId} className="border-t border-border hover:bg-accent/30">
                <td className="p-2 font-medium text-foreground sticky left-0 bg-card z-10">
                  <div className="text-xs">{row.indicatorId}</div>
                  <div className="text-xxs text-muted-foreground truncate max-w-[200px]">
                    {row.indicatorText}
                  </div>
                </td>
                <td className="p-2 text-foreground">{row.strand}</td>
                <td className="p-2 text-center">
                  <CoverageBadge percentage={row.coverage} />
                </td>
                {row.courses.map((c) => (
                  <td key={c.courseId} className="p-2 text-center">
                    {c.matched ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 mx-auto" aria-label="ตรง" />
                    ) : (
                      <MinusCircle className="w-4 h-4 text-muted-foreground/30 mx-auto" aria-label="ไม่ตรง" />
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ── Coverage Badge ───────────────────────────────────────────────────────────
function CoverageBadge({ percentage }: { percentage: number }) {
  const color =
    percentage >= 75 ? "bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300" :
    percentage >= 50 ? "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300" :
    percentage >= 25 ? "bg-orange-100 dark:bg-orange-950 text-orange-700 dark:text-orange-300" :
    "bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300";

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${color}`}>
      {percentage}%
    </span>
  );
}

export default OBECAlignmentMatrix;
