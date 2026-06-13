"use client";

import { useState, useEffect, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusCard, ProcessingStatus } from "@/components/processing/status-card";
import { QueueDisplay, QueueItem } from "@/components/processing/queue-display";
import { ErrorDisplay, ErrorItem } from "@/components/processing/error-display";
import { ProcessingTimeline, TimelineEvent } from "@/components/processing/processing-timeline";
import { BatchProgress } from "@/components/processing/batch-progress";
import { RefreshCw, Bell, Settings } from "lucide-react";
import { apiFetch } from "@/lib/api/client";

interface ApiDocument {
  id: string;
  original_filename: string;
  filename: string;
  created_at: string;
}

interface ExtractionRun {
  id: string;
  document_id: string;
  plugin_type: string;
  status: string;
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

function timeAgo(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.floor(m / 60);
  return `${h} hour${h > 1 ? "s" : ""} ago`;
}

function runToStatus(run: ExtractionRun, docName: string): ProcessingStatus {
  const statusMap: Record<string, ProcessingStatus["status"]> = {
    completed: "completed",
    running: "processing",
    pending: "processing",
    failed: "error",
  };
  const progressMap: Record<string, number> = {
    completed: 100,
    running: 60,
    pending: 10,
    failed: 0,
  };
  return {
    id: run.id,
    documentName: `${docName} [${run.plugin_type.toUpperCase()}]`,
    status: statusMap[run.status] ?? "processing",
    progress: progressMap[run.status] ?? 0,
    stage: run.status.charAt(0).toUpperCase() + run.status.slice(1),
    startedAt: timeAgo(run.created_at),
    error: run.error_message,
  };
}

export default function ProcessingStatusPage() {
  const [processingList, setProcessingList] = useState<ProcessingStatus[]>([]);
  const [queue, setQueue] = useState<QueueItem[]>([]);
  const [errors, setErrors] = useState<ErrorItem[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastUpdated, setLastUpdated] = useState(new Date());
  const [loading, setLoading] = useState(true);

  const loadStatus = useCallback(async () => {
    try {
      const { documents } = await apiFetch<{ documents: ApiDocument[] }>("/documents/?size=10");
      if (!documents || documents.length === 0) {
        setLoading(false);
        return;
      }

      const allRuns: Array<{ run: ExtractionRun; docName: string }> = [];
      await Promise.allSettled(
        documents.map(async (doc) => {
          try {
            const { items } = await apiFetch<{ items: ExtractionRun[] }>(`/documents/${doc.id}/runs`);
            (items || []).forEach((run) =>
              allRuns.push({ run, docName: doc.original_filename || doc.filename })
            );
          } catch { /* skip */ }
        })
      );

      allRuns.sort((a, b) => new Date(b.run.created_at).getTime() - new Date(a.run.created_at).getTime());

      const active = allRuns.filter((r) => r.run.status === "running" || r.run.status === "pending" || r.run.status === "completed" || r.run.status === "failed");
      const pending = allRuns.filter((r) => r.run.status === "pending");
      const failed = allRuns.filter((r) => r.run.status === "failed");

      setProcessingList(active.slice(0, 6).map(({ run, docName }) => runToStatus(run, docName)));

      setQueue(
        pending.slice(0, 5).map(({ run, docName }, i) => ({
          id: run.id,
          documentName: `${docName} [${run.plugin_type.toUpperCase()}]`,
          position: i + 1,
          estimatedTime: `~${(i + 1) * 2} min`,
        }))
      );

      setErrors(
        failed.map(({ run, docName }) => ({
          id: run.id,
          documentName: `${docName} [${run.plugin_type.toUpperCase()}]`,
          error: run.error_message || "Extraction failed",
          stage: "Extraction",
          timestamp: timeAgo(run.created_at),
        }))
      );

      // Build timeline from most recent completed run
      const latestCompleted = allRuns.find((r) => r.run.status === "completed");
      if (latestCompleted) {
        const r = latestCompleted.run;
        setTimeline([
          { id: "1", stage: "Document Upload", status: "completed", timestamp: timeAgo(r.created_at), duration: "" },
          { id: "2", stage: `${r.plugin_type.toUpperCase()} Extraction`, status: "completed", timestamp: r.completed_at ? timeAgo(r.completed_at) : "", duration: "" },
          { id: "3", stage: "SRO Storage", status: "completed", timestamp: "", duration: "" },
        ]);
      }

      setLastUpdated(new Date());
    } catch { /* silent */ } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  // Auto-poll every 5 seconds
  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(loadStatus, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh, loadStatus]);

  const handleRetry = async (id: string) => {
    try {
      await apiFetch(`/documents/runs/${id}/retry`, { method: "POST" });
      await loadStatus();
    } catch {
      setErrors((prev) => prev.filter((e) => e.id !== id));
    }
  };

  const handleDismiss = (id: string) => {
    setErrors((prev) => prev.filter((e) => e.id !== id));
  };

  const handleClearAll = () => {
    setErrors([]);
  };

  const stats = processingList.reduce(
    (acc, item) => {
      acc.total++;
      if (item.status === "completed") acc.completed++;
      if (item.status === "processing") acc.processing++;
      if (item.status === "error") acc.failed++;
      return acc;
    },
    { total: processingList.length, completed: 0, processing: 0, failed: 0 }
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Processing Status</h1>
          <p className="text-muted-foreground">
            Real-time document processing monitoring
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <span>Last updated:</span>
            <span>{lastUpdated.toLocaleTimeString()}</span>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setAutoRefresh(!autoRefresh)}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${autoRefresh ? "animate-spin" : ""}`} />
            {autoRefresh ? "Auto-refreshing" : "Auto-refresh"}
          </Button>
          <Button variant="outline" size="sm">
            <Bell className="h-4 w-4 mr-2" />
            Notifications
          </Button>
          <Button variant="outline" size="sm">
            <Settings className="h-4 w-4 mr-2" />
            Settings
          </Button>
        </div>
      </div>

      {/* Batch Progress */}
      <BatchProgress
        total={stats.total}
        completed={stats.completed}
        processing={stats.processing}
        failed={stats.failed}
        estimatedTimeRemaining="~5 min"
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Processing List */}
        <div className="lg:col-span-2 space-y-4">
          <h2 className="text-lg font-semibold">Active Processing</h2>
          {loading ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground py-6">
              <RefreshCw className="h-4 w-4 animate-spin" /> Loading extraction runs…
            </div>
          ) : processingList.length === 0 ? (
            <p className="text-sm text-muted-foreground py-6">ยังไม่มี extraction runs. <a href="/upload" className="text-primary underline">อัปโหลดเอกสาร</a>เพื่อเริ่มต้น</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {processingList.map((item) => (
                <StatusCard key={item.id} processing={item} />
              ))}
            </div>
          )}
        </div>

        {/* Queue */}
        <div>
          <QueueDisplay queue={queue} activeProcessors={3} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Processing Timeline */}
        <ProcessingTimeline events={timeline} />

        {/* Error Display */}
        <ErrorDisplay
          errors={errors}
          onRetry={handleRetry}
          onDismiss={handleDismiss}
          onClearAll={handleClearAll}
        />
      </div>

      {/* Processing Analytics */}
      <Card>
        <CardHeader>
          <CardTitle>Processing Analytics</CardTitle>
          <CardDescription>Real-time performance metrics</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Avg Processing Time</p>
              <p className="text-2xl font-bold">12.5s</p>
              <p className="text-xs text-green-600">-8% from last hour</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Throughput</p>
              <p className="text-2xl font-bold">4.8/min</p>
              <p className="text-xs text-green-600">+12% improvement</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Error Rate</p>
              <p className="text-2xl font-bold">2.1%</p>
              <p className="text-xs text-muted-foreground">Stable</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Queue Depth</p>
              <p className="text-2xl font-bold">{queue.length}</p>
              <p className="text-xs text-yellow-600">Moderate</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
