"use client";

import { useState, useEffect } from "react";
import { BarChart3, AlertTriangle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { LoadingState, EmptyState, SectionHeader } from "../../shared";
import { DetailedReportModal, type ReportCardDetail } from "../../DetailedReportModal";
import type { FilterContext } from "../../analytics-dashboard";

interface DataReportCardsProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function DataReportCards({ courseId, filter }: DataReportCardsProps) {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState<ReportCardDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    kruApi.getReportCards(undefined, undefined, courseId || undefined)
      .then((res) => { if (!cancelled) setData((res as any)?.data?.items || []); })
      .catch((err) => { if (!cancelled) { setData([]); setError(err?.message || "โหลดข้อมูลรายงานไม่สำเร็จ"); } })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  const handleOpenReportDetail = async (reportId: string) => {
    setReportModalOpen(true);
    setDetailLoading(true);
    setDetailError(null);
    try {
      const res = await kruApi.getReportCard(reportId);
      setSelectedReport((res as any)?.data?.item || (res as any)?.data || (res as any)?.item || null);
    } catch (err: any) {
      console.error("Failed to load report detail:", err);
      setSelectedReport(null);
      setDetailError(err?.message || "โหลดรายละเอียดรายงานไม่สำเร็จ");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleDownloadReport = async (reportId: string, format: 'excel' | 'pdf' | 'docx', sections?: string[]) => {
    setDownloading(true);
    setDownloadError(null);
    try {
      const response = await kruApi.downloadReportCard(reportId, format, sections);
      const contentType = response.headers ? (response.headers['content-type'] as string) : undefined;
      const blob = new Blob([response.data], {
        type: contentType || 'application/octet-stream'
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;

      const contentDisposition = response.headers ? (response.headers['content-disposition'] as string) : undefined;
      let filename = `report_${reportId}.${format === 'excel' ? 'xlsx' : format}`;
      if (contentDisposition && typeof contentDisposition === 'string') {
        const match = contentDisposition.match(/filename\*?=["']?(?:UTF-8'')?([^"';]+)/i);
        if (match && match[1]) {
          filename = decodeURIComponent(match[1]);
        }
      }

      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      console.error("Failed to download report:", err);
      setDownloadError(err?.message || "ดาวน์โหลดรายงานไม่สำเร็จ");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={BarChart3} title="รายงานผลการวิเคราะห์" subtitle="ประวัติรายงานการวิเคราะห์คะแนน" />

      {error && (
        <div className="mb-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {loading ? <LoadingState label="กำลังโหลดรายงาน..." /> :
        data.length === 0 ? <EmptyState label="ไม่มีรายงานในระบบ" /> : (
          <div className="space-y-2">
            {data.map((r: any, i: number) => (
              <div
                key={r.id || i}
                onClick={() => handleOpenReportDetail(r.id)}
                className="border border-border/50 rounded-xl p-3 hover:border-indigo-200 dark:hover:border-indigo-700 hover:bg-muted/30 cursor-pointer transition-all duration-200"
              >
                <div className="flex items-start justify-between flex-wrap gap-2">
                  <div>
                    <p className="text-sm font-semibold text-foreground hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">{r.title || "รายงาน"}</p>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {r.classroom_name || ""} {r.academic_year ? `· ${r.academic_year}` : ""}
                      {r.saved_count ? ` · ${r.saved_count} รายการ` : ""}
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="text-xs text-muted-foreground">
                      {r.created_at ? new Date(r.created_at).toLocaleDateString("th-TH") : ""}
                    </span>
                    <p className="text-xxs text-indigo-500 dark:text-indigo-400 font-medium mt-1">คลิกเพื่อดูรายละเอียด →</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

      {(detailError || downloadError) && (
        <div className="mt-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{detailError || downloadError}</p>
          </div>
        </div>
      )}

      <DetailedReportModal
        open={reportModalOpen}
        onClose={() => setReportModalOpen(false)}
        data={selectedReport}
        loading={detailLoading}
        onDownload={(format, sections) => {
          if (selectedReport?.id) {
            handleDownloadReport(selectedReport.id, format, sections);
          }
        }}
        downloading={downloading}
      />
    </div>
  );
}
