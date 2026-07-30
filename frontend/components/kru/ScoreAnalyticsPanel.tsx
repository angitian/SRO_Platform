"use client";

import { useState } from "react";
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import {
  TrendingUp,
  TrendingDown,
  Activity,
  Award,
  Download,
  Loader2,
  Users,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useChartFont } from "@/lib/accessibility/chart-font";

export interface ScoreAnalyticsData {
  statistics: {
    mean: number;
    sd: number;
    max: number;
    min: number;
    pass_rate: number;
    count: number;
  };
  grouping: {
    high: { count: number; pct: number };
    medium: { count: number; pct: number };
    low: { count: number; pct: number };
    total: number;
  };
  item_analysis?: Array<{
    item_no: number;
    difficulty_p: number;
    discrimination_r: number;
    mean_score: number;
    flag: string | null;
  }>;
}

interface ScoreAnalyticsPanelProps {
  data: ScoreAnalyticsData | null;
  loading?: boolean;
  onDownload?: (format: "excel" | "pdf") => void;
  downloading?: boolean;
  compact?: boolean;
}

const DONUT_COLORS = {
  high: "#10b981",
  medium: "#f59e0b",
  low: "#ef4444",
};

function MetricCard({
  icon: Icon,
  label,
  value,
  unit,
  color,
}: {
  icon: any;
  label: string;
  value: string | number;
  unit?: string;
  color: string;
}) {
  return (
    <div className="bg-muted/30 rounded-xl p-3 text-center">
      <div className={cn("w-8 h-8 rounded-lg flex items-center justify-center mx-auto mb-1.5", color)}>
        <Icon className="w-4 h-4 text-white" />
      </div>
      <p className="text-xs text-muted-foreground mb-0.5">{label}</p>
      <p className="text-lg font-bold text-foreground">
        {value}
        {unit && <span className="text-xs font-normal text-muted-foreground ml-0.5">{unit}</span>}
      </p>
    </div>
  );
}

export function ScoreAnalyticsPanel({
  data,
  loading,
  onDownload,
  downloading,
  compact,
}: ScoreAnalyticsPanelProps) {
  const [showDownloadMenu, setShowDownloadMenu] = useState(false);
  const { chartFont } = useChartFont();

  if (loading) {
    return (
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <div className="flex flex-col items-center justify-center py-12">
          <Loader2 className="w-6 h-6 text-indigo-500 dark:text-indigo-400 animate-spin mb-2" />
          <p className="text-xs text-muted-foreground">กำลังคำนวณสถิติ...</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
        <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-4">📊 สถิติคะแนนสอบ</p>
        <div className="flex flex-col items-center justify-center py-12 text-muted-foreground/50">
          <Activity className="w-10 h-10 mb-2" />
          <p className="text-xs text-muted-foreground">ยังไม่มีข้อมูลคะแนนสอบ</p>
          <p className="text-xs text-muted-foreground/50 mt-0.5">อัปโหลดไฟล์คะแนนเพื่อดูสถิติ</p>
        </div>
      </div>
    );
  }

  const { statistics: stats, grouping } = data;

  const donutData = [
    { name: "กลุ่มเก่ง (≥80%)", value: grouping.high.count, color: DONUT_COLORS.high },
    { name: "กลุ่มกลาง (50-79%)", value: grouping.medium.count, color: DONUT_COLORS.medium },
    { name: "กลุ่มอ่อน (<50%)", value: grouping.low.count, color: DONUT_COLORS.low },
  ].filter((d) => d.value > 0);

  return (
    <div className="bg-card border border-border rounded-2xl p-5 shadow-sm space-y-4">
      <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider">📊 สถิติคะแนนสอบ</p>

      {/* Metrics Cards */}
      <div className={cn("grid gap-3", compact ? "grid-cols-3" : "grid-cols-2 md:grid-cols-5")}>
        <MetricCard
          icon={TrendingUp}
          label="ค่าเฉลี่ย"
          value={stats.mean}
          unit="%"
          color="bg-indigo-500"
        />
        <MetricCard
          icon={Activity}
          label="SD"
          value={stats.sd}
          color="bg-gray-500"
        />
        <MetricCard
          icon={Award}
          label="สูงสุด"
          value={stats.max}
          color="bg-emerald-500"
        />
        <MetricCard
          icon={TrendingDown}
          label="ต่ำสุด"
          value={stats.min}
          color="bg-amber-500"
        />
        <MetricCard
          icon={Award}
          label="ผ่านเกณฑ์"
          value={stats.pass_rate}
          unit="%"
          color="bg-green-600"
        />
      </div>

      {/* Donut Chart */}
      <div className="border border-border rounded-xl p-4">
        <p className="text-xs font-semibold text-muted-foreground mb-3">กลุ่มผลสัมฤทธิ์</p>
        <div className="relative" style={{ height: compact ? 160 : 200 }}>
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={donutData}
                cx="50%"
                cy="50%"
                innerRadius={compact ? 40 : 50}
                outerRadius={compact ? 65 : 80}
                paddingAngle={2}
                dataKey="value"
                animationDuration={600}
              >
                {donutData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ borderRadius: 12, fontSize: chartFont(12), border: "none" }}
                formatter={(value: number, name: string) => [`${value} คน`, name]}
              />
            </PieChart>
          </ResponsiveContainer>
          {/* Center label */}
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
            <Users className="w-4 h-4 text-muted-foreground/50 mb-0.5" />
            <span className="text-xl font-bold text-foreground">{grouping.total}</span>
            <span className="text-xs text-muted-foreground">คน</span>
          </div>
        </div>
        {/* Legend */}
        <div className="flex items-center justify-center gap-4 mt-2 flex-wrap">
          {donutData.map((d) => (
            <div key={d.name} className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: d.color }}
              />
              <span className="text-xs text-muted-foreground">
                {d.name}: <span className="font-bold">{d.value}</span> ({d.value > 0 ? ((d.value / grouping.total) * 100).toFixed(1) : 0}%)
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Download Button */}
      {onDownload && (
        <div className="relative">
          <button
            onClick={() => setShowDownloadMenu((v) => !v)}
            disabled={downloading}
            className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:opacity-50 text-white font-semibold text-sm py-2.5 rounded-xl transition-all shadow-md flex items-center justify-center gap-2"
          >
            {downloading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                กำลังสร้างรายงาน...
              </>
            ) : (
              <>
                <Download className="w-4 h-4" />
                📥 ออกรายงานผลสัมฤทธิ์ วPA
              </>
            )}
          </button>
          {showDownloadMenu && !downloading && (
            <div className="absolute bottom-full mb-1 left-0 right-0 bg-popover border border-border rounded-xl shadow-lg overflow-hidden z-10">
              <button
                onClick={() => {
                  setShowDownloadMenu(false);
                  onDownload("excel");
                }}
                className="w-full px-4 py-2.5 text-sm text-left hover:bg-emerald-50 dark:hover:bg-emerald-950/30 transition-colors flex items-center gap-2"
              >
                <span className="text-emerald-600 dark:text-emerald-400">📊</span> Excel (.xlsx)
              </button>
              <button
                onClick={() => {
                  setShowDownloadMenu(false);
                  onDownload("pdf");
                }}
                className="w-full px-4 py-2.5 text-sm text-left hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors flex items-center gap-2 border-t border-border"
              >
                <span className="text-red-600">📄</span> PDF (.pdf)
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
