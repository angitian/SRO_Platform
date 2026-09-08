"use client";

import { useState, useEffect } from "react";
import { Download, Activity, AlertTriangle, Eye, EyeOff } from "lucide-react";
import { CardSkeleton, GraphSkeleton } from "../shared";
import { cn } from "@/lib/utils";
import { kruApi } from "@/lib/kru-api";
import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmDecrypt } from "@/lib/encryption";
import { getMapping } from "@/lib/lookup-matrix";
import { useAuthStore } from "@/lib/store/auth-store";
import { resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";
import { ScoreStatCards } from "./score-analytics/score-stat-cards";
import { PerformanceGroupingChart } from "./score-analytics/performance-grouping-chart";
import { AtRiskStudents } from "./score-analytics/at-risk-students";
import { ItemAnalysisTable } from "./score-analytics/item-analysis-table";
import { RawScoresTable } from "./score-analytics/raw-scores-table";

interface TabScoreAnalyticsProps {
  courseId: string;
  filter?: any;
}

export function TabScoreAnalytics({ courseId, filter }: TabScoreAnalyticsProps) {
  const { user } = useAuthStore();
  const [reportCards, setReportCards] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [detail, setDetail] = useState<any>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);
  const [studentNameMap, setStudentNameMap] = useState<Record<string, string>>({});
  const [showStudentNames, setShowStudentNames] = useState<boolean>(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await kruApi.getReportCards();
        setReportCards((res as any)?.data?.items || []);
      } catch (err: any) {
        setError(err?.message || "โหลดข้อมูลไม่สำเร็จ");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [courseId, filter]);

  useEffect(() => {
    if (reportCards.length > 0) {
      const matched = reportCards.find((rc) => {
        // P16-audit (W2.5): match by academic_context_id, course_id, OR
        // classroom_id — courseId may be a classroom.id when the course was
        // created via the /plugins/kru/students flow.
        const matchesContext = rc.academic_context_id === courseId || rc.course_id === courseId || rc.classroom_id === courseId;
        if (!matchesContext) return false;
        if (filter?.classrooms?.length) {
          const selectedCls = filter.classrooms[0];
          return rc.classroom_name === selectedCls || rc.classroom_name?.includes(selectedCls);
        }
        return true;
      }) || reportCards[0];
      if (matched) setSelectedReportId(matched.id);
    } else {
      setSelectedReportId(null);
    }
  }, [reportCards, courseId, filter]);

  useEffect(() => {
    if (!selectedReportId) { setDetail(null); return; }
    let cancelled = false;
    setDetailLoading(true);
    kruApi.getReportCard(selectedReportId)
      .then((res) => { if (!cancelled) setDetail((res as any)?.data ?? null); })
      .catch(() => { if (!cancelled) setDetail(null); })
      .finally(() => { if (!cancelled) setDetailLoading(false); });
    return () => { cancelled = true; };
  }, [selectedReportId]);

  useEffect(() => {
    if (!detail?.records || detail.records.length === 0) { setStudentNameMap({}); return; }
    let cancelled = false;
    async function resolveNames() {
      // Prefer cached authoritative Teacher.id; fall back to user.teacher_id.
      // NEVER fall back to user.id — that is a different identity scope and
      // would cause cross-teacher keyring lookups (audit C1.4).
      let teacherId = getCachedTeacherId();
      if (!teacherId) teacherId = (user as any)?.teacher_id || "";
      if (!teacherId) teacherId = await resolveTeacherProfile();
      const classroomId = detail?.classroom_id;
      const map: Record<string, string> = {};
      if (classroomId) {
        try {
          const res = await kruApi.getStudentsByClassroom(classroomId);
          const items = (res as any)?.data?.items || [];
          for (const s of items) {
            if (s.anonymized_id && s.encrypted_name) {
              try {
                const keyData = keyring.getKeyWithFallback(teacherId, s.encryption_key_version || 1);
                if (keyData?.key) {
                  const cryptoKey = await importAesKey(keyData.key);
                  const decryptedVal = await aesGcmDecrypt(s.encrypted_name, cryptoKey);
                  if (decryptedVal && decryptedVal.trim()) map[s.anonymized_id] = decryptedVal.trim();
                }
              } catch (err) { console.warn("Keyring decryption failed for student", s.anonymized_id, err); }
            }
          }
        } catch (err) { console.warn("Failed to load students for classroom", classroomId, err); }
      }
      for (const r of detail.records) {
        if (r.anonymized_id && !map[r.anonymized_id]) {
          try {
            const mapping = await getMapping(r.anonymized_id);
            if (mapping?.realName) map[r.anonymized_id] = mapping.realName;
          } catch (err) { /* silent */ }
        }
      }
      if (!cancelled) setStudentNameMap(map);
    }
    resolveNames();
    return () => { cancelled = true; };
  }, [detail, user]);

  const handleDownload = async (reportId: string, format: "excel" | "pdf") => {
    setDownloading(true);
    try {
      const res = await kruApi.downloadReportCard(reportId, format);
      const blob = new Blob([res.data as any], {
        type: format === "excel" ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" : "application/pdf",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `score_report_${reportId.slice(0, 8)}.${format === "excel" ? "xlsx" : "pdf"}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err?.message || "ดาวน์โหลดไม่สำเร็จ");
    } finally {
      setDownloading(false);
    }
  };

  if (loading || detailLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <CardSkeleton />
          <CardSkeleton />
        </div>
        <GraphSkeleton />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <AlertTriangle className="w-8 h-8 text-amber-500 mb-3" />
        <p className="text-sm text-amber-700 dark:text-amber-400">{error}</p>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-muted-foreground">
        <Activity className="w-12 h-12 mb-3 opacity-30" />
        <p className="text-sm font-medium">ยังไม่มีสถิติคะแนนสอบสำหรับห้องเรียนนี้</p>
        <p className="text-xs text-muted-foreground mt-1">กรุณาทำการอัปโหลดไฟล์คะแนนสอบในหน้า &quot;เรียกดูข้อมูล&quot; เพื่อเปิดใช้งานการวิเคราะห์</p>
      </div>
    );
  }

  const atRiskStudents = detail.records ? detail.records.filter((r: any) => {
    const pct = r.max_score > 0 ? (r.total_score / r.max_score) * 100 : 0;
    return pct < 60;
  }) : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-lg font-bold text-foreground">📊 แดชบอร์ดวิเคราะห์ผลสัมฤทธิ์คะแนนสอบ</h2>
          <p className="text-xs text-muted-foreground mt-0.5">วิเคราะห์สถิติจำแนกและประสิทธิภาพการจัดการเรียนรู้รายคลาส</p>
        </div>
        <div className="flex gap-2 flex-wrap items-center">
          <button
            onClick={() => setShowStudentNames(!showStudentNames)}
            className={cn(
              "text-xs border rounded-xl px-3 py-2 font-bold flex items-center gap-1.5 transition-colors",
              showStudentNames
                ? "bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800 hover:bg-indigo-100 dark:hover:bg-indigo-900/60"
                : "bg-muted text-muted-foreground border-border hover:bg-muted/80"
            )}
            title={showStudentNames ? "คลิกเพื่อซ่อนชื่อนักเรียน (โหมดแสดงผลสาธารณะ / PDPA Screen Share)" : "คลิกเพื่อแสดงชื่อจริงนักเรียน"}
          >
            {showStudentNames ? (
              <><Eye className="w-3.5 h-3.5" /> แสดงชื่อนักเรียน</>
            ) : (
              <><EyeOff className="w-3.5 h-3.5" /> ซ่อนชื่อนักเรียน (Anonymized)</>
            )}
          </button>
          <button
            onClick={() => handleDownload(detail.id, "excel")}
            disabled={downloading}
            className="text-xs bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 rounded-xl px-4 py-2 hover:bg-emerald-100 dark:hover:bg-emerald-900/60 disabled:opacity-50 font-bold flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Excel
          </button>
          <button
            onClick={() => handleDownload(detail.id, "pdf")}
            disabled={downloading}
            className="text-xs bg-red-50 dark:bg-red-950/60 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800 rounded-xl px-4 py-2 hover:bg-red-100 dark:hover:bg-red-900/60 disabled:opacity-50 font-bold flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> PDF
          </button>
        </div>
      </div>

      {/* Info Context Bar */}
      <div className="bg-muted/50 border border-border rounded-2xl p-4 flex flex-wrap gap-6 text-xs text-muted-foreground justify-between items-center">
        <div className="flex flex-wrap gap-4">
          <span>🏫 ห้องเรียน: <strong className="text-foreground">{detail.classroom_name || "-"}</strong></span>
          <span>📅 ปีการศึกษา: <strong className="text-foreground">{detail.academic_year || "-"}</strong></span>
          <span>👥 นักเรียน: <strong className="text-foreground">{detail.saved_count || 0} คน</strong></span>
        </div>
        <span className="text-xxs text-muted-foreground/70">📎 ไฟล์อัปโหลด: {detail.source_filename}</span>
      </div>

      {/* Statistics Cards */}
      <ScoreStatCards statistics={detail.statistics} />

      {/* Distribution & At-Risk Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <PerformanceGroupingChart grouping={detail.grouping} />
        <AtRiskStudents
          students={atRiskStudents}
          studentNameMap={studentNameMap}
          showStudentNames={showStudentNames}
        />
      </div>

      {/* Item Analysis & Raw Records Table */}
      <div className="grid grid-cols-1 gap-6">
        <ItemAnalysisTable itemAnalysis={detail.item_analysis} />
        <RawScoresTable
          records={detail.records}
          studentNameMap={studentNameMap}
          showStudentNames={showStudentNames}
        />
      </div>
    </div>
  );
}

