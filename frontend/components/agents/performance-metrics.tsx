"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { TrendingUp, TrendingDown, Activity, Clock, CheckCircle, AlertTriangle } from "lucide-react";

export interface PerformanceMetricsProps {
  avgResponseTime: number;
  successRate: number;
  throughput: number;
  errorRate: number;
  cpuUsage: number;
  memoryUsage: number;
}

export function PerformanceMetrics({
  avgResponseTime,
  successRate,
  throughput,
  errorRate,
  cpuUsage,
  memoryUsage,
}: PerformanceMetricsProps) {
  const getTrendIcon = (value: number, threshold: number) => {
    if (value > threshold) return <TrendingUp className="h-4 w-4 text-green-600" />;
    if (value < threshold * 0.8) return <TrendingDown className="h-4 w-4 text-red-600" />;
    return <Activity className="h-4 w-4 text-yellow-600" />;
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Performance Metrics</CardTitle>
        <CardDescription>Real-time agent performance data</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">Avg Response</p>
            </div>
            <div className="flex items-center gap-2">
              <p className="text-xl font-bold">{avgResponseTime}ms</p>
              {getTrendIcon(100 - avgResponseTime, 50)}
            </div>
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">Success Rate</p>
            </div>
            <div className="flex items-center gap-2">
              <p className="text-xl font-bold">{successRate}%</p>
              {getTrendIcon(successRate, 90)}
            </div>
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">Throughput</p>
            </div>
            <div className="flex items-center gap-2">
              <p className="text-xl font-bold">{throughput}/min</p>
              {getTrendIcon(throughput, 10)}
            </div>
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">Error Rate</p>
            </div>
            <div className="flex items-center gap-2">
              <p className="text-xl font-bold">{errorRate}%</p>
              {getTrendIcon(100 - errorRate, 95)}
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">CPU Usage</p>
            <div className="flex items-center gap-2">
              <p className="text-xl font-bold">{cpuUsage}%</p>
              {getTrendIcon(100 - cpuUsage, 70)}
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Memory Usage</p>
            <div className="flex items-center gap-2">
              <p className="text-xl font-bold">{memoryUsage}%</p>
              {getTrendIcon(100 - memoryUsage, 70)}
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
