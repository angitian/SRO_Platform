"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { LineChart } from "@/components/charts/line-chart";

export interface PerformanceChartProps {
  data: {
    timestamp: string;
    agentA: number;
    agentB: number;
    agentC: number;
    agentD: number;
  }[];
}

export function PerformanceChart({ data }: PerformanceChartProps) {
  const chartData = data.map((d) => ({
    name: d.timestamp,
    "Agent A": d.agentA,
    "Agent B": d.agentB,
    "Agent C": d.agentC,
    "Agent D": d.agentD,
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Agent Performance Over Time</CardTitle>
        <CardDescription>Performance metrics across all agents</CardDescription>
      </CardHeader>
      <CardContent>
        <LineChart
          data={chartData}
          lines={[
            { dataKey: "Agent A", name: "Agent A", color: "#3b82f6" },
            { dataKey: "Agent B", name: "Agent B", color: "#10b981" },
            { dataKey: "Agent C", name: "Agent C", color: "#f59e0b" },
            { dataKey: "Agent D", name: "Agent D", color: "#8b5cf6" },
          ]}
          xKey="name"
        />
      </CardContent>
    </Card>
  );
}
