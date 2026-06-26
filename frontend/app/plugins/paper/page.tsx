"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  FileSearch,
  Upload,
  FolderOpen,
  FileText,
  Users,
  BookOpen,
  ChevronRight,
  Loader2,
  TrendingUp,
  CheckCircle,
  Clock,
  ArrowLeft,
  AlertCircle,
} from "lucide-react";
import { useUIStore } from "@/lib/store/ui-store";
import { apiFetch } from "@/lib/api/client";
import { getUser } from "@/lib/auth";
// Shared KRU constants & components — reused for future Paper curriculum alignment
import { SUBJECT_TH, SUBJECT_ICON, GRADE_MAP } from "@/lib/constants/kru-education";
import OBECSelector from "@/components/kru/upload/OBECSelector";

interface UserStats {
  projects_count: number;
  documents_count: number;
  sros_count: number;
}

interface ApiDocument {
  id: string;
  original_filename: string;
  filename: string;
  processing_status: string;
  created_at: string;
}

interface ExtractionRun {
  id: string;
  plugin_type: string;
  status: string;
  completed_at: string | null;
  created_at: string;
}

interface ActivityItem {
  icon: React.ElementType;
  label: string;
  doc: string;
  time: string;
  color: string;
  href?: string;
}

function statusIcon(status: string): { icon: React.ElementType; color: string; label: string } {
  switch (status) {
    case "completed": return { icon: CheckCircle, color: "text-green-600", label: "Completed" };
    case "running": return { icon: Loader2, color: "text-blue-600", label: "Processing" };
    case "pending": return { icon: Clock, color: "text-yellow-600", label: "Pending" };
    case "failed": return { icon: AlertCircle, color: "text-red-600", label: "Failed" };
    default: return { icon: Clock, color: "text-gray-500", label: status };
  }
}

function timeAgo(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h} hour${h > 1 ? "s" : ""} ago`;
  return `${Math.floor(h / 24)} day(s) ago`;
}

export default function PaperDashboardPage() {
  const { setActivePlugin } = useUIStore();
  const [stats, setStats] = useState<UserStats>({ projects_count: 0, documents_count: 0, sros_count: 0 });
  const [loading, setLoading] = useState(true);
  const [recentActivity, setRecentActivity] = useState<ActivityItem[]>([]);
  const [activityLoading, setActivityLoading] = useState(true);

  // Compile-time verification: shared constants & components are importable
  // OBECSelector is available for future Paper curriculum alignment feature
  const _subjectLabel = SUBJECT_TH["mathematics"];
  const _subjectEmoji = SUBJECT_ICON["mathematics"];
  const _gradeInfo = GRADE_MAP["ป.4"];

  useEffect(() => {
    setActivePlugin("paper");

    const user = getUser();
    if (!user) {
      setLoading(false);
      setActivityLoading(false);
      return;
    }

    apiFetch<{ statistics: UserStats }>(`/users/${user.id}/statistics`)
      .then(({ statistics }) => setStats(statistics))
      .catch(() => {})
      .finally(() => setLoading(false));

    apiFetch<{ documents: ApiDocument[] }>("/documents/?size=5")
      .then(async ({ documents }) => {
        if (!documents || documents.length === 0) {
          setActivityLoading(false);
          return;
        }
        const activities: ActivityItem[] = [];
        for (const doc of documents.slice(0, 3)) {
          try {
            const runsRes = await apiFetch<{ items: ExtractionRun[] }>(`/documents/${doc.id}/runs`);
            const runs = runsRes.items || [];
            const paperRuns = runs.filter((r) => r.plugin_type === "paper");
            const latest = paperRuns.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())[0];
            if (latest) {
              const { icon, color, label } = statusIcon(latest.status);
              activities.push({ icon, color, label, doc: doc.original_filename || doc.filename, time: timeAgo(latest.created_at), href: `/documents/${doc.id}` });
            } else {
              activities.push({ icon: FileText, color: "text-gray-500", label: "Uploaded", doc: doc.original_filename || doc.filename, time: timeAgo(doc.created_at), href: `/documents/${doc.id}` });
            }
          } catch {
            activities.push({ icon: FileText, color: "text-gray-500", label: "Uploaded", doc: doc.original_filename || doc.filename, time: timeAgo(doc.created_at), href: `/documents/${doc.id}` });
          }
        }
        setRecentActivity(activities);
        setActivityLoading(false);
      })
      .catch(() => setActivityLoading(false));
  }, [setActivePlugin]);

  const quickActions = [
    { href: "/upload?plugin=paper", icon: Upload, label: "Upload Research Paper", desc: "อัปโหลดบทความวิจัย", color: "text-purple-600", bg: "bg-purple-50" },
    { href: "/documents", icon: FolderOpen, label: "My Papers", desc: "ดูบทความทั้งหมด", color: "text-emerald-600", bg: "bg-emerald-50" },
    { href: "/analysis/sro", icon: FileText, label: "Logic Analysis", desc: "วิเคราะห์ตรรกะและสมมติฐาน", color: "text-violet-600", bg: "bg-violet-50" },
    { href: "/agents", icon: Users, label: "AI Agents", desc: "ดูสถานะ AI Agents", color: "text-orange-600", bg: "bg-orange-50" },
  ];

  return (
    <div className="space-y-6">
      {/* Back Button */}
      <Link href="/">
        <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
          <ArrowLeft className="h-4 w-4" />
          Back to Workspace
        </Button>
      </Link>

      {/* Plugin Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <div className="rounded-lg p-1.5 bg-purple-50">
              <FileSearch className="h-5 w-5 text-purple-600" />
            </div>
            <Badge variant="outline" className="bg-purple-50 text-purple-700 border-purple-200 text-xs">
              PAPER Plugin Active
            </Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">PAPER Workspace</h1>
          <p className="text-muted-foreground text-sm mt-0.5">
            ระบบวิเคราะห์ตรรกะ สมมติฐาน และงานวิจัยด้วย AI
          </p>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {[
          { label: "Papers", value: stats.documents_count, desc: "บทความที่อัปโหลด", icon: FolderOpen },
          { label: "SROs Extracted", value: stats.sros_count, desc: "ความสัมพันธ์ที่สกัดได้", icon: TrendingUp },
          { label: "Projects", value: stats.projects_count, desc: "โปรเจกต์ที่ใช้งาน", icon: BookOpen },
        ].map((s) => {
          const Icon = s.icon;
          return (
            <Card key={s.label}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">{s.label}</CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {loading ? <Loader2 className="h-5 w-5 animate-spin" /> : s.value}
                </div>
                <p className="text-xs text-muted-foreground">{s.desc}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Quick Actions */}
      <div>
        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-widest mb-3">
          Quick Actions
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {quickActions.map((action) => {
            const Icon = action.icon;
            return (
              <Link key={action.href} href={action.href}>
                <Card className="group cursor-pointer hover:border-purple-300 hover:shadow-sm transition-all duration-200 h-full">
                  <CardContent className="flex items-center gap-3 p-4">
                    <div className={`rounded-lg p-2 flex-shrink-0 ${action.bg}`}>
                      <Icon className={`h-4 w-4 ${action.color}`} />
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium text-sm leading-tight">{action.label}</p>
                      <p className="text-xs text-muted-foreground mt-0.5">{action.desc}</p>
                    </div>
                    <ChevronRight className="h-4 w-4 text-muted-foreground ml-auto flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" />
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Recent Activity + PAPER Info */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent Activity</CardTitle>
            <CardDescription>กิจกรรมล่าสุดใน PAPER Workspace</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {activityLoading ? (
              <div className="flex items-center gap-2 text-sm text-muted-foreground py-4 justify-center">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading activity…
              </div>
            ) : recentActivity.length === 0 ? (
              <p className="text-sm text-muted-foreground text-center py-4">ยังไม่มีกิจกรรม</p>
            ) : (
              recentActivity.map((item, i) => {
                const Icon = item.icon;
                const content = (
                  <div key={i} className="flex items-center gap-3 py-2 border-b last:border-0 hover:bg-muted/30 rounded transition-colors">
                    <Icon className={`h-4 w-4 flex-shrink-0 ${item.color}`} />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium">{item.label}</p>
                      <p className="text-xs text-muted-foreground truncate">{item.doc}</p>
                    </div>
                    <span className="text-xs text-muted-foreground whitespace-nowrap">{item.time}</span>
                  </div>
                );
                return item.href ? <Link key={i} href={item.href}>{content}</Link> : content;
              })
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">PAPER Plugin Capabilities</CardTitle>
            <CardDescription>ความสามารถของปลั๊กอิน PAPER</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {[
              { label: "Research Paper Analysis", desc: "วิเคราะห์งานวิจัยอัตโนมัติ" },
              { label: "Logic Extraction", desc: "สกัดตรรกะและโครงสร้างข้อโต้แย้ง" },
              { label: "Hypothesis Detection", desc: "ตรวจจับสมมติฐานและข้อสรุป" },
              { label: "Citation Graph", desc: "สร้างกราฟการอ้างอิงระหว่างงานวิจัย" },
              { label: "Knowledge Graph", desc: "สร้าง Knowledge Graph จากงานวิชาการ" },
            ].map((cap) => (
              <div key={cap.label} className="flex items-start gap-2 py-1.5 border-b last:border-0">
                <CheckCircle className="h-3.5 w-3.5 text-purple-500 mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-sm font-medium leading-tight">{cap.label}</p>
                  <p className="text-xs text-muted-foreground">{cap.desc}</p>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
