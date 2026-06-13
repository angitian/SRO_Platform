"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MetricCard } from "@/components/charts/metric-card";
import { LineChart } from "@/components/charts/line-chart";
import { BarChart } from "@/components/charts/bar-chart";
import { PieChart } from "@/components/charts/pie-chart";
import { AreaChart } from "@/components/charts/area-chart";
import { Download, FileText, TrendingUp, Zap, Users, CheckCircle } from "lucide-react";

const CurriculumAlignmentSection = ({ courseId }: { courseId: string }) => {
  const [alignment, setAlignment] = useState<any>(null);

  useEffect(() => {
    fetch(`/api/v1/analytics/curriculum-alignment/${courseId}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem("sro_access_token")}` },
    })
      .then(res => res.json())
      .then(data => setAlignment(data))
      .catch(() => setAlignment(null));
  }, [courseId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Curriculum Standards Alignment</CardTitle>
        <CardDescription>Alignment with imported curriculum standards</CardDescription>
      </CardHeader>
      <CardContent>
        {alignment ? (
          <div>
            <div className="text-3xl font-bold text-blue-600 mb-2">
              {alignment.alignment_score}%
            </div>
            <div className="text-sm text-gray-600 mb-4">
              Aligned with {alignment.aligned_standards.length} standards
            </div>
            <div className="space-y-2">
              {alignment.aligned_standards.map((code: string) => (
                <div key={code} className="flex items-center gap-2">
                  <span className="text-green-600">✓</span>
                  <span className="text-sm">{code}</span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="text-sm text-gray-500">
            No alignment data available
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default function AnalyticsPage() {
  const [timeRange, setTimeRange] = useState<"7d" | "30d" | "90d">("30d");
  const [selectedCourseId, setSelectedCourseId] = useState<string>("demo-course-1");

  // Mock data for charts
  const sroExtractionData = [
    { date: "Jan", extracted: 120, accuracy: 92 },
    { date: "Feb", extracted: 145, accuracy: 93 },
    { date: "Mar", extracted: 180, accuracy: 94 },
    { date: "Apr", extracted: 210, accuracy: 95 },
    { date: "May", extracted: 195, accuracy: 94 },
    { date: "Jun", extracted: 230, accuracy: 96 },
  ];

  const performanceData = [
    { date: "Week 1", latency: 2.8, throughput: 85 },
    { date: "Week 2", latency: 2.5, throughput: 92 },
    { date: "Week 3", latency: 2.2, throughput: 98 },
    { date: "Week 4", latency: 2.0, throughput: 105 },
  ];

  const topicDistribution = [
    { name: "Contract Analysis", value: 35, color: "#3b82f6" },
    { name: "Legal Review", value: 25, color: "#10b981" },
    { name: "Technical Specs", value: 20, color: "#f59e0b" },
    { name: "Policy Check", value: 15, color: "#ef4444" },
    { name: "Other", value: 5, color: "#8b5cf6" },
  ];

  const agentPerformanceData = [
    { agent: "Critic Agent", success: 95, avgTime: 2.1 },
    { agent: "Advocate Agent", success: 93, avgTime: 2.3 },
    { agent: "SRO Extractor", success: 97, avgTime: 1.8 },
    { agent: "JSON Repair", success: 99, avgTime: 0.5 },
    { agent: "Validator", success: 96, avgTime: 1.2 },
  ];

  const tpmUsageTrend = [
    { date: "Mon", usage: 65 },
    { date: "Tue", usage: 72 },
    { date: "Wed", usage: 78 },
    { date: "Thu", usage: 85 },
    { date: "Fri", usage: 82 },
    { date: "Sat", usage: 45 },
    { date: "Sun", usage: 38 },
  ];

  const handleExport = (format: "csv" | "json") => {
    console.log(`Exporting data as ${format}`);
    // Implement export functionality
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Analytics Dashboard</h1>
          <p className="text-muted-foreground">SRO extraction metrics and performance analysis</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 border rounded-md p-1">
            {(["7d", "30d", "90d"] as const).map((range) => (
              <Button
                key={range}
                variant={timeRange === range ? "default" : "ghost"}
                size="sm"
                onClick={() => setTimeRange(range)}
              >
                {range === "7d" ? "7 Days" : range === "30d" ? "30 Days" : "90 Days"}
              </Button>
            ))}
          </div>
          <Button variant="outline" onClick={() => handleExport("csv")}>
            <Download className="h-4 w-4 mr-2" />
            Export CSV
          </Button>
          <Button variant="outline" onClick={() => handleExport("json")}>
            <Download className="h-4 w-4 mr-2" />
            Export JSON
          </Button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total SROs Extracted"
          value="1,085"
          change="+23% from last period"
          changeType="positive"
          icon={<FileText className="h-4 w-4 text-muted-foreground" />}
        />
        <MetricCard
          title="Extraction Accuracy"
          value="94.5%"
          change="+2.1% improvement"
          changeType="positive"
          icon={<CheckCircle className="h-4 w-4 text-muted-foreground" />}
        />
        <MetricCard
          title="Avg Processing Time"
          value="2.1s"
          change="-15% faster"
          changeType="positive"
          icon={<Zap className="h-4 w-4 text-muted-foreground" />}
        />
        <MetricCard
          title="Active Agents"
          value="12"
          change="+3 added"
          changeType="neutral"
          icon={<Users className="h-4 w-4 text-muted-foreground" />}
        />
      </div>

      {/* SRO Extraction Trends */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>SRO Extraction Trends</CardTitle>
            <CardDescription>Extraction volume and accuracy over time</CardDescription>
          </CardHeader>
          <CardContent>
            <LineChart
              data={sroExtractionData}
              lines={[
                { dataKey: "extracted", name: "SROs Extracted", color: "#3b82f6" },
                { dataKey: "accuracy", name: "Accuracy %", color: "#10b981" },
              ]}
              xKey="date"
              height={300}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Topic Distribution</CardTitle>
            <CardDescription>SRO extraction by document type</CardDescription>
          </CardHeader>
          <CardContent>
            <PieChart data={topicDistribution} height={300} />
          </CardContent>
        </Card>
      </div>

      {/* Performance Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Performance Metrics</CardTitle>
            <CardDescription>Latency and throughput trends</CardDescription>
          </CardHeader>
          <CardContent>
            <AreaChart
              data={performanceData}
              areas={[
                { dataKey: "latency", name: "Latency (s)", color: "#ef4444" },
                { dataKey: "throughput", name: "Throughput", color: "#3b82f6" },
              ]}
              xKey="date"
              height={300}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>TPM Usage Trend</CardTitle>
            <CardDescription>Token usage over the selected period</CardDescription>
          </CardHeader>
          <CardContent>
            <AreaChart
              data={tpmUsageTrend}
              areas={[{ dataKey: "usage", name: "TPM Usage %", color: "#f59e0b" }]}
              xKey="date"
              height={300}
            />
          </CardContent>
        </Card>
      </div>

      {/* Agent Performance */}
      <Card>
        <CardHeader>
          <CardTitle>Agent Performance</CardTitle>
          <CardDescription>Individual agent success rates and processing times</CardDescription>
        </CardHeader>
        <CardContent>
          <BarChart
            data={agentPerformanceData}
            bars={[
              { dataKey: "success", name: "Success Rate %", color: "#10b981" },
              { dataKey: "avgTime", name: "Avg Time (s)", color: "#3b82f6" },
            ]}
            xKey="agent"
            height={300}
          />
        </CardContent>
      </Card>

      {/* Curriculum Alignment */}
      <CurriculumAlignmentSection courseId={selectedCourseId} />

      {/* Trend Analysis */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Trend Analysis #1</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-sm font-medium">Extraction Volume</p>
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-green-600" />
                <span className="text-sm text-green-600 font-semibold">+18%</span>
                <span className="text-xs text-muted-foreground">vs last period</span>
              </div>
              <p className="text-xs text-muted-foreground">
                Consistent upward trend in SRO extraction volume
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Trend Analysis #2</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-sm font-medium">Accuracy Improvement</p>
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-green-600" />
                <span className="text-sm text-green-600 font-semibold">+5.2%</span>
                <span className="text-xs text-muted-foreground">since optimization</span>
              </div>
              <p className="text-xs text-muted-foreground">
                Debate consensus improvements driving accuracy
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Trend Analysis #3</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-sm font-medium">Cost Efficiency</p>
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-green-600" />
                <span className="text-sm text-green-600 font-semibold">-23%</span>
                <span className="text-xs text-muted-foreground">token costs</span>
              </div>
              <p className="text-xs text-muted-foreground">
                Token optimization reducing operational costs
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Detailed Statistics */}
      <Card>
        <CardHeader>
          <CardTitle>Detailed Statistics</CardTitle>
          <CardDescription>Comprehensive breakdown of extraction metrics</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Total Documents</p>
              <p className="text-2xl font-bold">847</p>
              <Badge variant="secondary">Processed</Badge>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Failed Extractions</p>
              <p className="text-2xl font-bold">12</p>
              <Badge variant="destructive">1.4%</Badge>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Avg SROs/Document</p>
              <p className="text-2xl font-bold">1.3</p>
              <Badge variant="success">High</Badge>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Debate Sessions</p>
              <p className="text-2xl font-bold">156</p>
              <Badge variant="outline">Total</Badge>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
