"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { TrendingUp, TrendingDown, Activity } from "lucide-react";

export interface EfficiencyMetricsProps {
  avgDebateTime: number;
  consensusRate: number;
  tokenEfficiency: number;
  throughput: number;
  costPerExtraction: number;
  benchmark: {
    avgDebateTime: number;
    consensusRate: number;
    tokenEfficiency: number;
  };
}

export function EfficiencyMetrics({
  avgDebateTime,
  consensusRate,
  tokenEfficiency,
  throughput,
  costPerExtraction,
  benchmark,
}: EfficiencyMetricsProps) {
  const getComparison = (value: number, benchmark: number, lowerIsBetter: boolean = false) => {
    const diff = lowerIsBetter
      ? benchmark - value
      : value - benchmark;
    const percentChange = (diff / benchmark) * 100;
    if (percentChange > 5) {
      return (
        <div className="flex items-center gap-1 text-green-600">
          <TrendingUp className="h-4 w-4" />
          <span className="text-sm">+{percentChange.toFixed(1)}%</span>
        </div>
      );
    } else if (percentChange < -5) {
      return (
        <div className="flex items-center gap-1 text-red-600">
          <TrendingDown className="h-4 w-4" />
          <span className="text-sm">{percentChange.toFixed(1)}%</span>
        </div>
      );
    }
    return (
      <div className="flex items-center gap-1 text-muted-foreground">
        <Activity className="h-4 w-4" />
        <span className="text-sm">±{Math.abs(percentChange).toFixed(1)}%</span>
      </div>
    );
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Efficiency Metrics</CardTitle>
        <CardDescription>Performance compared to benchmarks</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
            <div>
              <p className="text-sm font-medium">Avg Debate Time</p>
              <p className="text-xs text-muted-foreground">Benchmark: {benchmark.avgDebateTime}s</p>
            </div>
            <div className="text-right">
              <p className="text-2xl font-bold">{avgDebateTime}s</p>
              {getComparison(avgDebateTime, benchmark.avgDebateTime, true)}
            </div>
          </div>
          <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
            <div>
              <p className="text-sm font-medium">Consensus Rate</p>
              <p className="text-xs text-muted-foreground">Benchmark: {benchmark.consensusRate}%</p>
            </div>
            <div className="text-right">
              <p className="text-2xl font-bold">{consensusRate}%</p>
              {getComparison(consensusRate, benchmark.consensusRate)}
            </div>
          </div>
          <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
            <div>
              <p className="text-sm font-medium">Token Efficiency</p>
              <p className="text-xs text-muted-foreground">Benchmark: {benchmark.tokenEfficiency}%</p>
            </div>
            <div className="text-right">
              <p className="text-2xl font-bold">{tokenEfficiency}%</p>
              {getComparison(tokenEfficiency, benchmark.tokenEfficiency)}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="p-3 bg-muted/50 rounded-lg space-y-1">
              <p className="text-sm text-muted-foreground">Throughput</p>
              <p className="text-xl font-bold">{throughput}/min</p>
            </div>
            <div className="p-3 bg-muted/50 rounded-lg space-y-1">
              <p className="text-sm text-muted-foreground">Cost/Extraction</p>
              <p className="text-xl font-bold">${costPerExtraction.toFixed(3)}</p>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
