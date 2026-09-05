"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Upload,
  FolderOpen,
  Settings,
  GraduationCap,
  FileSearch,
  Building2,
  Lock,
  ChevronRight,
  Sparkles,
  Loader2,
} from "lucide-react";
import { useUIStore } from "@/lib/store/ui-store";
import { getUser } from "@/lib/auth";
import { apiFetch } from "@/lib/api/client";

interface PluginSetting {
  plugin_type: "kru" | "paper";
  is_enabled: boolean;
  is_default: boolean;
}

const PLUGIN_CONFIG = {
  kru: {
    label: "KRU Platform",
    subtitle: "ระบบวิเคราะห์การเรียนรู้และวินิจฉัยพฤติกรรมผู้เรียน",
    description:
      "วิเคราะห์แผนการสอน สกัด SRO จากเอกสารการศึกษา และวินิจฉัยพฤติกรรมผู้เรียนด้วย AI สำหรับครูผู้สอน",
    icon: GraduationCap,
    color: "blue",
    href: "/plugins/kru",
    borderClass: "border-blue-200 hover:border-blue-400 dark:border-blue-800 dark:hover:border-blue-600",
    badgeClass: "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800",
    iconBgClass: "bg-blue-50 dark:bg-blue-950/60",
    iconClass: "text-blue-600 dark:text-blue-400",
    glowClass: "hover:shadow-blue-100 dark:hover:shadow-blue-950/20",
    features: ["Lesson Plan Analysis", "SRO Extraction", "Student Behavior Diagnosis", "Academic Context"],
  },
  paper: {
    label: "PAPER Plugin",
    subtitle: "ระบบวิเคราะห์ตรรกะ สมมติฐาน และงานวิจัย",
    description:
      "สกัด SRO จากบทความวิจัย วิเคราะห์ตรรกะและสมมติฐาน สร้าง Knowledge Graph จากงานวิชาการ",
    icon: FileSearch,
    color: "purple",
    href: "/plugins/paper",
    borderClass: "border-purple-200 hover:border-purple-400 dark:border-purple-800 dark:hover:border-purple-600",
    badgeClass: "bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-950/60 dark:text-purple-300 dark:border-purple-800",
    iconBgClass: "bg-purple-50 dark:bg-purple-950/60",
    iconClass: "text-purple-600 dark:text-purple-400",
    glowClass: "hover:shadow-purple-100 dark:hover:shadow-purple-950/20",
    features: ["Research Paper Analysis", "Logic Extraction", "Hypothesis Detection", "Citation Graph"],
  },
};

export default function WorkspaceSelectorClient() {
  const router = useRouter();
  const { setActivePlugin } = useUIStore();
  const [userName, setUserName] = useState("");

  useEffect(() => {
    const user = getUser();
    if (user) {
      setUserName(user.full_name || user.username || "User");
    }
  }, []);

  const [plugins] = useState<PluginSetting[]>([
    { plugin_type: "kru" as const, is_enabled: true, is_default: true },
    { plugin_type: "paper" as const, is_enabled: true, is_default: false },
  ]);
  const pluginsLoading = false;

  const isPluginEnabled = (type: "kru" | "paper") =>
    plugins.find((p) => p.plugin_type === type)?.is_enabled ?? true;

  const handlePluginSelect = (type: "kru" | "paper", href: string) => {
    setActivePlugin(type);
    router.push(href);
  };

  return (
    <div className="min-h-full">
      {/* Welcome Header */}
      <div className="mb-10">
        <div className="flex items-center gap-2 mb-1">
          <Sparkles className="h-5 w-5 text-primary" />
          <span className="text-sm font-medium text-primary">SRO Platform V2</span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight mb-1">
          {userName ? `สวัสดี, ${userName}` : "ยินดีต้อนรับ"}
        </h1>
        <p className="text-muted-foreground">
          เลือก Workspace หรือเข้าถึงฟีเจอร์หลักด้านล่าง
        </p>
      </div>

      {/* ── Section A: Core Features (ฟีเจอร์หลัก) ────────────────────
          Single source of truth for platform-level quick actions.
          Sidebar (home branch) no longer renders these — it shows only
          Plugin Workspaces + Admin. Keep this card set in sync with the
          approved Core Features list: Upload / Documents / Settings. */}
      <section className="mb-10">
        <h2 className="text-xs font-semibold uppercase tracking-widest text-muted-foreground mb-3">
          ฟีเจอร์หลัก <span className="normal-case tracking-normal text-muted-foreground/70">/ Core Features</span>
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {[
            {
              href: "/upload",
              icon: Upload,
              label: "อัปโหลดเอกสาร (Upload Documents)",
              desc: "อัปโหลดเอกสารสำหรับการวิเคราะห์",
              iconColor: "text-emerald-600 dark:text-emerald-400",
              iconBg: "bg-emerald-50 dark:bg-emerald-950/60",
            },
            {
              href: "/documents",
              icon: FolderOpen,
              label: "คลังเอกสาร (Documents Library)",
              desc: "เรียกดูและจัดการเอกสารที่อัปโหลด",
              iconColor: "text-sky-600 dark:text-sky-400",
              iconBg: "bg-sky-50 dark:bg-sky-950/60",
            },
            {
              href: "/settings",
              icon: Settings,
              label: "ตั้งค่าบัญชี (Account Settings)",
              desc: "ตั้งค่าบัญชีและปลั๊กอิน",
              iconColor: "text-orange-600 dark:text-orange-400",
              iconBg: "bg-orange-50 dark:bg-orange-950/60",
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <Link key={item.href} href={item.href}>
                <Card className="group cursor-pointer border hover:border-primary/40 hover:shadow-sm transition-all duration-200 h-full">
                  <CardContent className="flex items-center gap-4 p-4">
                    <div className={`rounded-lg p-2.5 flex-shrink-0 ${item.iconBg}`}>
                      <Icon className={`h-5 w-5 ${item.iconColor}`} />
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium text-sm leading-tight">{item.label}</p>
                      <p className="text-xs text-muted-foreground mt-0.5 leading-tight">{item.desc}</p>
                    </div>
                    <ChevronRight className="h-4 w-4 text-muted-foreground ml-auto flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" />
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      </section>

      {/* ── Section B: Plugin Workspaces ─────────────────────────────── */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
            Plugin Workspaces
          </h2>
          {pluginsLoading && <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {/* KRU & PAPER plugin cards */}
          {(["kru", "paper"] as const).map((type) => {
            const cfg = PLUGIN_CONFIG[type];
            const enabled = isPluginEnabled(type);
            const Icon = cfg.icon;

            return (
              <button
                key={type}
                onClick={() => handlePluginSelect(type, cfg.href)}
                disabled={!enabled}
                className={`group text-left rounded-xl border-2 p-6 transition-all duration-200 shadow-sm
                  ${cfg.borderClass} ${cfg.glowClass} hover:shadow-md
                  ${!enabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer bg-background"}
                `}
              >
                {/* Icon + Badge */}
                <div className="flex items-start justify-between mb-4">
                  <div className={`rounded-xl p-3 ${cfg.iconBgClass}`}>
                    <Icon className={`h-7 w-7 ${cfg.iconClass}`} />
                  </div>
                  <Badge
                    variant="outline"
                    className={`text-xs font-medium ${cfg.badgeClass}`}
                  >
                    {enabled ? "Active" : "Disabled"}
                  </Badge>
                </div>

                {/* Labels */}
                <h3 className="font-bold text-base mb-0.5">{cfg.label}</h3>
                <p className="text-xs text-muted-foreground font-medium mb-2">{cfg.subtitle}</p>
                <p className="text-sm text-muted-foreground leading-relaxed mb-4">{cfg.description}</p>

                {/* Feature tags */}
                <div className="flex flex-wrap gap-1.5">
                  {cfg.features.map((f) => (
                    <span
                      key={f}
                      className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground"
                    >
                      {f}
                    </span>
                  ))}
                </div>

                {/* Enter arrow */}
                <div className="mt-4 flex items-center gap-1 text-xs font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                  <span className={cfg.iconClass}>Enter Workspace</span>
                  <ChevronRight className={`h-3 w-3 ${cfg.iconClass}`} />
                </div>
              </button>
            );
          })}

          {/* SMS Placeholder */}
          <div className="relative rounded-xl border-2 border-dashed border-border p-6 bg-muted/50 opacity-70">
            <div className="flex items-start justify-between mb-4">
              <div className="rounded-xl p-3 bg-muted">
                <Building2 className="h-7 w-7 text-muted-foreground" />
              </div>
              <Badge variant="outline" className="text-xs text-muted-foreground border-border">
                Coming Soon
              </Badge>
            </div>
            <div className="absolute top-4 right-4">
              <Lock className="h-4 w-4 text-muted-foreground" />
            </div>
            <h3 className="font-bold text-base mb-0.5 text-muted-foreground">SMS Module</h3>
            <p className="text-xs text-muted-foreground font-medium mb-2">ระบบบริหารจัดการโรงเรียน</p>
            <p className="text-sm text-muted-foreground leading-relaxed mb-4">
              ระบบบริหารจัดการโรงเรียนครบวงจร รองรับการจัดการข้อมูลนักเรียน ครู และสถานศึกษา
              พร้อม Dashboard สำหรับผู้บริหาร
            </p>
            <div className="flex flex-wrap gap-1.5">
              {["School Management", "Student Records", "Admin Dashboard", "Reports"].map((f) => (
                <span
                  key={f}
                  className="text-xs px-2 py-0.5 rounded-full bg-muted text-muted-foreground"
                >
                  {f}
                </span>
              ))}
            </div>
            <div className="mt-4 text-xs text-muted-foreground">
              กำลังพัฒนา — เร็วๆ นี้
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
