"use client";

import { useState, useEffect } from "react";
import { BarChart3 } from "lucide-react";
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
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState<ReportCardDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    kruApi.getReportCards(undefined, undefined, courseId || undefined)
      .then((res) => { if (!cancelled) setData((res as any)?.data?.items || []); })
      .catch(() => { if (!cancelled) setData([]); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [courseId]);

  const handleOpenReportDetail = async (reportId: string) => {
    setReportModalOpen(true);
    setDetailLoading(true);
    try {
      const res = await kruApi.getReportCard(reportId);
      setSelectedReport((res as any)?.data?.item || (res as any)?.data || (res as any)?.item || null);
    } catch (err) {
      console.error("Failed to load report detail:", err);
      setSelectedReport(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleDownloadReport = async (reportId: string, format: 'excel' | 'pdf' | 'docx', sections?: string[]) => {
    setDownloading(true);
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
    } catch (err) {
      console.error("Failed to download report:", err);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
      <SectionHeader icon={BarChart3} title="รายงานผลการวิเคราะห์" subtitle="ประวัติรายงานการวิเคราะห์คะแนน" />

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
