"use client";

import { useEffect, useRef, useState } from "react";
import { LineChart, Line, YAxis, ResponsiveContainer } from "recharts";

/**
 * Sparkline for CPU / RAM / Disk — samples the current value on every
 * refresh tick and keeps a rolling window in localStorage (ring buffer).
 *
 * Why client-side sampling: the backend `/admin/health` endpoint returns
 * a snapshot (no history table), so to show a *trend* we sample here.
 * Trade-off: samples don't persist across machines/sessions — acceptable
 * for MVP (avoids adding a new DB table). Documented in admin/README.md.
 */

const MAX_SAMPLES = 60; // ~30 min at 30s refresh
const STORAGE_KEY = "admin-health-sparkline";

interface Sample {
  t: number;
  cpu: number;
  ram: number;
  disk: number;
}

interface ResourceSparklineProps {
  /** Current snapshot values (0-100). */
  cpu: number;
  ram: number;
  disk: number;
}

function loadSamples(): Sample[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveSamples(samples: Sample[]) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(samples));
  } catch {
    // localStorage full / disabled — silently skip (MVP trade-off).
  }
}

export function ResourceSparkline({ cpu, ram, disk }: ResourceSparklineProps) {
  const [samples, setSamples] = useState<Sample[]>([]);
  const mountedRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    setSamples(loadSamples());
    return () => { mountedRef.current = false; };
  }, []);

  useEffect(() => {
    // Add a new sample whenever the snapshot values change (driven by the
    // parent's auto-refresh). Cap at MAX_SAMPLES (ring buffer).
    const now = Date.now();
    const next = [...samples, { t: now, cpu, ram, disk }].slice(-MAX_SAMPLES);
    setSamples(next);
    saveSamples(next);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cpu, ram, disk]);

  if (samples.length === 0) {
    return (
      <div className="text-xs text-muted-foreground py-4 text-center">
        กำลังเก็บตัวอย่าง... (รอรอบรีเฟรชถัดไป)
      </div>
    );
  }

  return (
    <div className="grid grid-cols-3 gap-3">
      <SparklineCard label="CPU" data={samples} dataKey="cpu" color="#6366f1" current={cpu} />
      <SparklineCard label="RAM" data={samples} dataKey="ram" color="#10b981" current={ram} />
      <SparklineCard label="Disk" data={samples} dataKey="disk" color="#f59e0b" current={disk} />
    </div>
  );
}

function SparklineCard({
  label,
  data,
  dataKey,
  color,
  current,
}: {
  label: string;
  data: Sample[];
  dataKey: keyof Omit<Sample, "t">;
  color: string;
  current: number;
}) {
  return (
    <div className="bg-card border border-border rounded-lg p-3">
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
        <span className="text-sm font-bold text-foreground tabular-nums">
          {current.toFixed(1)}%
        </span>
      </div>
      <ResponsiveContainer width="100%" height={40}>
        <LineChart data={data}>
          <YAxis domain={[0, 100]} hide />
          <Line
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
