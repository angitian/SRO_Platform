"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { PerformanceChart } from "@/components/agent-analytics/performance-chart";
import { CollaborationMap } from "@/components/agent-analytics/collaboration-map";
import { EfficiencyMetrics } from "@/components/agent-analytics/efficiency-metrics";
import { TrendAnalysis } from "@/components/agent-analytics/trend-analysis";
import { RecommendationPanel } from "@/components/agent-analytics/recommendation-panel";
import { Download, RefreshCw, AlertTriangle, TrendingUp, Activity } from "lucide-react";

export default function AgentAnalyticsPage() {
  const [performanceData] = useState([
    { timestamp: "10:00", agentA: 85, agentB: 78, agentC: 92, agentD: 88 },
    { timestamp: "10:15", agentA: 87, agentB: 80, agentC: 90, agentD: 86 },
    { timestamp: "10:30", agentA: 89, agentB: 82, agentC: 88, agentD: 90 },
    { timestamp: "10:45", agentA: 91, agentB: 85, agentC: 86, agentD: 92 },
    { timestamp: "11:00", agentA: 93, agentB: 88, agentC: 84, agentD: 94 },
    { timestamp: "11:15", agentA: 94, agentB: 90, agentC: 82, agentD: 95 },
  ]);

  const [collaborations] = useState([
    { agent1: "Agent A", agent2: "Agent B", frequency: 45, avgConsensus: 92 },
    { agent1: "Agent A", agent2: "Agent C", frequency: 38, avgConsensus: 88 },
    { agent1: "Agent B", agent2: "Agent C", frequency: 42, avgConsensus: 90 },
    { agent1: "Agent C", agent2: "Agent D", frequency: 35, avgConsensus: 85 },
    { agent1: "Agent A", agent2: "Agent D", frequency: 28, avgConsensus: 87 },
  ]);

  const [trends] = useState([
    { metric: "Success Rate", current: 94.5, previous: 91.2, change: 3.3, trend: "up" as const, prediction: 96.0 },
    { metric: "Avg Response Time", current: 125, previous: 135, change: -7.4, trend: "up" as const, prediction: 118 },
    { metric: "Throughput", current: 12.3, previous: 11.5, change: 7.0, trend: "up" as const, prediction: 13.5 },
    { metric: "Error Rate", current: 1.2, previous: 2.1, change: -42.9, trend: "up" as const, prediction: 0.8 },
  ]);

  const [recommendations] = useState([
    {
      id: "1",
      type: "optimization" as const,
      title: "Optimize Agent C Configuration",
      description: "Agent C is showing lower performance. Consider adjusting timeout and retry parameters.",
      impact: "medium" as const,
      priority: 2,
    },
    {
      id: "2",
      type: "warning" as const,
      title: "Memory Usage Alert",
      description: "Agent D memory usage is approaching threshold (85%). Consider scaling or optimization.",
      impact: "high" as const,
      priority: 1,
    },
    {
      id: "3",
      type: "success" as const,
      title: "Excellent Consensus Rate",
      description: "Agent A and B collaboration achieving 92% consensus. Consider using as benchmark.",
      impact: "low" as const,
      priority: 3,
    },
    {
      id: "4",
      type: "action" as const,
      title: "Enable Auto-Scaling",
      description: "Enable auto-scaling for Agent A to handle peak loads during high-traffic periods.",
      impact: "high" as const,
      priority: 2,
    },
  ]);

  const handleApplyRecommendation = (id: string) => {
    console.log("Applying recommendation:", id);
  };

  const handleDismissRecommendation = (id: string) => {
    console.log("Dismissing recommendation:", id);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Agent Analytics Dashboard</h1>
          <p className="text-muted-foreground">
            Comprehensive agent performance analysis
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export Report
          </Button>
        </div>
      </div>

      {/* Overview Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Avg Performance</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">91.2%</p>
            <p className="text-xs text-green-600">+3.3% from last week</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Debates</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">1,247</p>
            <p className="text-xs text-green-600">+12% increase</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Avg Consensus</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">88.5%</p>
            <p className="text-xs text-muted-foreground">Stable</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Anomalies</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">3</p>
            <p className="text-xs text-yellow-600">Requires attention</p>
          </CardContent>
        </Card>
      </div>

      {/* Performance Chart */}
      <PerformanceChart data={performanceData} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Efficiency Metrics */}
        <EfficiencyMetrics
          avgDebateTime={125}
          consensusRate={88.5}
          tokenEfficiency={92.3}
          throughput={12.3}
          costPerExtraction={0.023}
          benchmark={{
            avgDebateTime: 135,
            consensusRate: 85,
            tokenEfficiency: 90,
          }}
        />

        {/* Collaboration Map */}
        <CollaborationMap collaborations={collaborations} />
      </div>

      {/* Trend Analysis */}
      <TrendAnalysis trends={trends} />

      {/* Recommendations */}
      <RecommendationPanel
        recommendations={recommendations}
        onApply={handleApplyRecommendation}
        onDismiss={handleDismissRecommendation}
      />

      {/* Benchmarking Tools */}
      <Card>
        <CardHeader>
          <CardTitle>Benchmarking Tools</CardTitle>
          <CardDescription>Compare agent performance against industry standards</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-blue-600" />
                <p className="font-medium">Performance Benchmark</p>
              </div>
              <p className="text-sm text-muted-foreground">
                Compare against industry standards for SRO extraction agents
              </p>
              <Button variant="outline" size="sm" className="w-full">
                Run Benchmark
              </Button>
            </div>
            <div className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-green-600" />
                <p className="font-medium">Predictive Analytics</p>
              </div>
              <p className="text-sm text-muted-foreground">
                ML-based performance prediction and capacity planning
              </p>
              <Button variant="outline" size="sm" className="w-full">
                View Predictions
              </Button>
            </div>
            <div className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-yellow-600" />
                <p className="font-medium">Anomaly Detection</p>
              </div>
              <p className="text-sm text-muted-foreground">
                Automated detection of performance anomalies and outliers
              </p>
              <Button variant="outline" size="sm" className="w-full">
                Check Anomalies
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Automated Reporting */}
      <Card>
        <CardHeader>
          <CardTitle>Automated Reporting</CardTitle>
          <CardDescription>Schedule and generate automated analytics reports</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
              <div>
                <p className="font-medium">Daily Performance Report</p>
                <p className="text-xs text-muted-foreground">Generated at 6:00 PM daily</p>
              </div>
              <Badge variant="success">Active</Badge>
            </div>
            <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
              <div>
                <p className="font-medium">Weekly Summary Report</p>
                <p className="text-xs text-muted-foreground">Generated every Sunday at 9:00 AM</p>
              </div>
              <Badge variant="success">Active</Badge>
            </div>
            <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
              <div>
                <p className="font-medium">Monthly Trend Analysis</p>
                <p className="text-xs text-muted-foreground">Generated on the 1st of each month</p>
              </div>
              <Badge variant="outline">Scheduled</Badge>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
