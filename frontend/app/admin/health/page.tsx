"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Database,
  HardDrive,
  Cpu,
  MemoryStick,
  Cloud,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  RefreshCw,
} from "lucide-react";
import { postgresApi } from "@/lib/api";
import { showApiErrorToast } from "@/lib/store/toast-store";
import { useAuthStore } from "@/lib/store/auth-store";
import { ResourceSparkline } from "@/components/admin/health/ResourceSparkline";
import { QueueDonut } from "@/components/admin/health/QueueDonut";

interface ServiceStatus {
  status: "ok" | "error" | "warning" | string;
  [key: string]: unknown;
}

interface HealthResponse {
  status: string;
  timestamp: string;
  services: {
    database: ServiceStatus;
    storage: ServiceStatus;
    ai_provider: ServiceStatus;
  };
  system: {
    cpu: ServiceStatus;
    ram: ServiceStatus;
    disk: ServiceStatus;
  };
  queues: {
    exam_batches: { pending: number; processing: number; completed: number; failed: number };
    documents: { pending: number; processing: number; completed: number; failed: number };
  };
}

export default function AdminHealthPage() {
  const userRole = useAuthStore((state) => state.user?.role);
  // System-level details (Services + CPU/RAM/Disk) are platform-admin only.
  // school_admin sees only the overall status banner + pipeline queues, which
  // are the only health info relevant to their school's exam/document flows.
  const isPlatformAdmin = userRole === "admin";
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await postgresApi.get("/admin/health");
      setHealth((res as any)?.data || null);
    } catch (err: any) {
      setError(err?.message || "โหลดข้อมูล health ไม่สำเร็จ");
      showApiErrorToast(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHealth();
    const id = setInterval(loadHealth, 30000); // auto-refresh every 30s
    return () => clearInterval(id);
  }, [loadHealth]);

  return (
    <div className="min-h-full bg-background">
      <div className="container mx-auto px-4 py-8 max-w-6xl">
        <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <Activity className="w-6 h-6 text-primary" aria-hidden />
            <div>
              <h1 className="text-2xl font-bold text-foreground">สุขภาพระบบ <span className="text-base font-medium text-muted-foreground">(System Health)</span></h1>
              <p className="text-sm text-muted-foreground">
                {health ? `อัปเดตล่าสุด: ${new Date(health.timestamp).toLocaleString("th-TH")}` : "กำลังโหลด…"}
              </p>
            </div>
          </div>
          <button
            onClick={loadHealth}
            disabled={loading}
            className="inline-flex items-center gap-2 h-9 px-3 rounded-md border border-input bg-background text-sm hover:bg-accent disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} aria-hidden />
            รีเฟรช
          </button>
        </div>

        {error && (
          <div className="mb-6 rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 p-4 text-sm text-red-700 dark:text-red-300">
            {error}
          </div>
        )}

        {loading && !health && (
          <div className="text-center py-12 text-muted-foreground">กำลังโหลดข้อมูล…</div>
        )}

        {health && (
          <>
            {/* Overall status banner */}
            <div className={`mb-6 rounded-xl border p-4 ${
              health.status === "ok"
                ? "border-emerald-300 bg-emerald-50 dark:bg-emerald-950/30"
                : "border-amber-300 bg-amber-50 dark:bg-amber-950/30"
            }`}>
              <div className="flex items-center gap-2">
                {health.status === "ok" ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600" aria-hidden />
                ) : (
                  <AlertTriangle className="w-5 h-5 text-amber-600" aria-hidden />
                )}
                <span className="font-semibold text-foreground">
                  สถานะระบบ: {health.status === "ok" ? "ปกติ" : "มีปัญหา (Degraded)"}
                </span>
              </div>
            </div>

            {/* Services — platform admin only.
                school_admin (ผอ./รอง ผอ./หัวหน้าฝ่ายวิชาการ) does not need
                DB/Storage/AI-provider status and seeing it causes unnecessary
                concern. Backend still authorizes school_admin on /admin/health;
                this is a UI-level scoping decision (see plan B4). */}
            {isPlatformAdmin && (
              <>
                <h2 className="text-lg font-bold text-foreground mb-3">Services</h2>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
                  <ServiceCard
                    icon={Database}
                    title="Database"
                    data={health.services.database}
                  />
                  <ServiceCard
                    icon={Cloud}
                    title="Storage"
                    data={health.services.storage}
                  />
                  <ServiceCard
                    icon={Activity}
                    title="AI Provider"
                    data={health.services.ai_provider}
                  />
                </div>

                {/* System resources — platform admin only */}
                <h2 className="text-lg font-bold text-foreground mb-3">System Resources</h2>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                  <ServiceCard icon={Cpu} title="CPU" data={health.system.cpu} />
                  <ServiceCard icon={MemoryStick} title="RAM" data={health.system.ram} />
                  <ServiceCard icon={HardDrive} title="Disk" data={health.system.disk} />
                </div>
                {/* Resource sparklines (new in Phase 4) — client-side sampling
                    stored in localStorage ring buffer. Trade-off: not durable
                    cross-session; documented in admin/README.md. */}
                <div className="mb-8">
                  <ResourceSparkline
                    cpu={typeof health.system.cpu.value === "number" ? health.system.cpu.value : 0}
                    ram={typeof health.system.ram.value === "number" ? health.system.ram.value : 0}
                    disk={typeof health.system.disk.value === "number" ? health.system.disk.value : 0}
                  />
                </div>
              </>
            )}

            {/* Pipeline queues — donut charts (new in Phase 4).
                Visible to both admin and school_admin: these queues (exam
                batches + documents) are the work the school's own flows depend
                on, so school admins need to see if jobs are stuck/failed. */}
            <h2 className="text-lg font-bold text-foreground mb-3">Pipeline Queues</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <QueueDonut
                title="Exam Batches"
                pending={health.queues.exam_batches.pending}
                processing={health.queues.exam_batches.processing}
                completed={health.queues.exam_batches.completed}
                failed={health.queues.exam_batches.failed}
              />
              <QueueDonut
                title="Documents"
                pending={health.queues.documents.pending}
                processing={health.queues.documents.processing}
                completed={health.queues.documents.completed}
                failed={health.queues.documents.failed}
              />
            </div>
          </>
        )}
      </div>
    </div>
  );
}

function ServiceCard({
  icon: Icon,
  title,
  data,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  data: ServiceStatus;
}) {
  const status = data.status || "unknown";
  const statusColor =
    status === "ok" ? "text-emerald-600" :
    status === "warning" ? "text-amber-600" :
    status === "error" ? "text-red-600" : "text-muted-foreground";
  const StatusIcon = status === "ok" ? CheckCircle2 : status === "error" ? XCircle : AlertTriangle;

  return (
    <div className="bg-card rounded-xl border border-border p-4 shadow-sm">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Icon className="w-4 h-4 text-muted-foreground" aria-hidden />
          <span className="font-medium text-foreground">{title}</span>
        </div>
        <div className={`flex items-center gap-1 text-xs ${statusColor}`}>
          <StatusIcon className="w-3.5 h-3.5" aria-hidden />
          {status}
        </div>
      </div>
      <dl className="text-xs space-y-1">
        {Object.entries(data)
          .filter(([k]) => k !== "status")
          .map(([k, v]) => (
            <div key={k} className="flex justify-between">
              <dt className="text-muted-foreground">{k}</dt>
              <dd className="text-foreground font-mono">
                {typeof v === "number" ? (typeof v === "number" && v > 100 ? v.toLocaleString() : v) : String(v ?? "—")}
              </dd>
            </div>
          ))}
      </dl>
    </div>
  );
}
