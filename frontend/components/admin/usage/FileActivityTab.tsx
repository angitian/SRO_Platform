"use client";

import { Button } from "@/components/ui/button";
import type { FileActivityResponse } from "./types";
import type { FileActivitySummaryResponse } from "@/components/admin/overview/types";
import { FileActivityCharts } from "./FileActivityCharts";

interface FileActivityTabProps {
  fileActivity: FileActivityResponse | null;
  fileActionFilter: string;
  setFileActionFilter: (v: string) => void;
  setFilePage: (updater: (p: number) => number) => void;
  filePage: number;
  /** New in Phase 3: aggregated chart data (by_date + by_action). */
  fileSummary: FileActivitySummaryResponse | null;
}

export function FileActivityTab({
  fileActivity,
  fileActionFilter,
  setFileActionFilter,
  setFilePage,
  filePage,
  fileSummary,
}: FileActivityTabProps) {
  return (
    <>
      {/* L1 — Charts (new in Phase 3) */}
      <FileActivityCharts fileSummary={fileSummary} />

      {/* L3 — Raw table (preserved) */}
      <section className="mb-8">
      <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
        <h2 className="text-lg font-bold text-foreground">File Activity</h2>
        <select
          value={fileActionFilter}
          onChange={(e) => {
            setFileActionFilter(e.target.value);
            setFilePage(() => 1);
          }}
          className="h-8 px-2 rounded-md border border-input bg-background text-sm"
          aria-label="กรองตาม action"
        >
          <option value="">ทุก action</option>
          <option value="file_upload">file_upload</option>
          <option value="template_download">template_download</option>
          <option value="score_save">score_save</option>
          <option value="report_export">report_export</option>
        </select>
      </div>
      {(!fileActivity || fileActivity.items.length === 0) ? (
        <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
          ยังไม่มีประวัติ file activity
        </div>
      ) : (
        <>
          <div className="bg-card border border-border rounded-xl overflow-hidden">
            <table className="w-full text-sm" role="table">
              <thead className="bg-muted/50">
                <tr>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">เวลา</th>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">Action</th>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">Filename</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Rows</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Size</th>
                </tr>
              </thead>
              <tbody>
                {fileActivity.items.map((log) => (
                  <tr key={log.id} className="border-t border-border">
                    <td className="p-3 text-muted-foreground">
                      {log.created_at ? new Date(log.created_at).toLocaleString("th-TH") : "—"}
                    </td>
                    <td className="p-3 font-medium text-foreground">{log.action}</td>
                    <td className="p-3 text-foreground truncate max-w-xs">{log.filename || "—"}</td>
                    <td className="p-3 text-right text-foreground">{log.row_count?.toLocaleString() ?? "—"}</td>
                    <td className="p-3 text-right text-muted-foreground">
                      {log.file_size ? `${(log.file_size / 1024).toFixed(1)} KB` : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {fileActivity.total > fileActivity.size && (
            <div className="flex items-center justify-between mt-3 text-sm">
              <span className="text-muted-foreground">
                หน้า {fileActivity.page} จาก {Math.ceil(fileActivity.total / fileActivity.size)} (ทั้งหมด {fileActivity.total.toLocaleString()})
              </span>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" disabled={filePage <= 1} onClick={() => setFilePage((p) => Math.max(1, p - 1))}>
                  ก่อนหน้า
                </Button>
                <Button variant="outline" size="sm" disabled={filePage * fileActivity.size >= fileActivity.total} onClick={() => setFilePage((p) => p + 1)}>
                  ถัดไป
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </section>
    </>
  );
}
