"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Activity, FileText, FolderOpen, TrendingUp, AlertCircle, CheckCircle, Clock, Loader2, BarChart3, FolderKanban, ArrowRight, ArrowLeft } from "lucide-react";
import { apiFetch } from "@/lib/api/client";
import { getUser } from "@/lib/auth";
import Link from "next/link";

interface UserStats {
  projects_count: number;
  documents_count: number;
  sros_count: number;
}

export default function DashboardPage() {
  const [userStats, setUserStats] = useState<UserStats>({
    projects_count: 0,
    documents_count: 0,
    sros_count: 0,
  });
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState<string | null>(null);
  const [hasTriedLoad, setHasTriedLoad] = useState(false);

  const [projectStats, setProjectStats] = useState({
    totalSROs: 0,
    accuracy: 94.5,
    processingSpeed: 8.2,
    activeDebates: 0,
  });

  const [activityFeed, setActivityFeed] = useState([
    { id: 1, type: "success", message: "Document processed successfully", document: "report_001.pdf", time: "2 min ago" },
    { id: 2, type: "warning", message: "High token usage detected", document: "contract_003.docx", time: "15 min ago" },
    { id: 3, type: "success", message: "Debate consensus reached", document: "manual_012.pdf", time: "1 hour ago" },
    { id: 4, type: "info", message: "Agent scaling initiated", document: "batch_045", time: "2 hours ago" },
    { id: 5, type: "error", message: "Rate limit exceeded", document: "large_dataset.csv", time: "3 hours ago" },
  ]);

  const [performanceMetrics, setPerformanceMetrics] = useState({
    tpmUsage: 78,
    successRate: 96.2,
    avgLatency: 2.4,
    queueSize: 23,
  });

  const [recentDebates, setRecentDebates] = useState([
    { id: 1, topic: "Contract clause interpretation", status: "completed", rounds: 4, score: 8.5 },
    { id: 2, topic: "Technical specification analysis", status: "in-progress", rounds: 2, score: 7.2 },
    { id: 3, topic: "Legal document review", status: "completed", rounds: 3, score: 9.1 },
    { id: 4, topic: "Policy compliance check", status: "pending", rounds: 0, score: 0 },
  ]);

  useEffect(() => {
    const user = getUser();
    if (!user) return;
    
    // Prevent retry if already tried and failed
    if (hasTriedLoad) return;
    
    setHasTriedLoad(true);
    setStatsLoading(true);
    setStatsError(null);
    
    apiFetch<{ statistics: UserStats }>(`/users/${user.id}/statistics`)
      .then(({ statistics }) => {
        setUserStats(statistics);
        setProjectStats((prev) => ({ ...prev, totalSROs: statistics.sros_count }));
      })
      .catch((err) => {
        console.error("Failed to load user statistics:", err);
        setStatsError("Unable to load statistics");
      })
      .finally(() => setStatsLoading(false));
  }, [hasTriedLoad]);

  const getActivityIcon = (type: string) => {
    switch (type) {
      case "success":
        return <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400" />;
      case "warning":
        return <AlertCircle className="h-4 w-4 text-yellow-600 dark:text-yellow-400" />;
      case "error":
        return <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />;
      default:
        return <Activity className="h-4 w-4 text-blue-600 dark:text-blue-400" />;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return <Badge variant="success">Completed</Badge>;
      case "in-progress":
        return <Badge variant="warning">In Progress</Badge>;
      case "pending":
        return <Badge variant="secondary">Pending</Badge>;
      default:
        return <Badge>{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header with Back Button */}
      <div className="flex items-center gap-4">
        <Link href="/">
          <Button variant="ghost" size="icon" className="h-8 w-8">
            <ArrowLeft className="h-4 w-4" />
          </Button>
        </Link>
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-sm text-muted-foreground">Overview of your projects and activities</p>
        </div>
      </div>

      {/* Quick Navigation */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Link href="/dashboard/analytics">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-blue-50 dark:bg-blue-950/60">
                <BarChart3 className="h-5 w-5 text-blue-600 dark:text-blue-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Analytics Dashboard</p>
                <p className="text-xs text-muted-foreground">View detailed metrics and performance</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
        <Link href="/dashboard/projects">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-purple-50 dark:bg-purple-950/60">
                <FolderKanban className="h-5 w-5 text-purple-600 dark:text-purple-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Projects</p>
                <p className="text-xs text-muted-foreground">Manage your lesson plan projects</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total SROs</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {statsLoading ? <Loader2 className="h-5 w-5 animate-spin" /> : userStats.sros_count}
            </div>
            <p className="text-xs text-muted-foreground">Extracted from documents</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Documents</CardTitle>
            <FolderOpen className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {statsLoading ? <Loader2 className="h-5 w-5 animate-spin" /> : userStats.documents_count}
            </div>
            <p className="text-xs text-muted-foreground">Total uploaded</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Projects</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {statsLoading ? <Loader2 className="h-5 w-5 animate-spin" /> : userStats.projects_count}
            </div>
            <p className="text-xs text-muted-foreground">Active projects</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Accuracy Rate</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{projectStats.accuracy}%</div>
            <p className="text-xs text-muted-foreground">+2.1% improvement</p>
          </CardContent>
        </Card>
      </div>

      {/* Activity Feed & Performance Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Activity Feed */}
        <Card>
          <CardHeader>
            <CardTitle>Activity Feed</CardTitle>
            <CardDescription>Recent system activities</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {activityFeed.map((activity) => (
                <div key={activity.id} className="flex items-start gap-3 border-b pb-3 last:border-0">
                  {getActivityIcon(activity.type)}
                  <div className="flex-1">
                    <p className="text-sm">{activity.message}</p>
                    <p className="text-xs text-muted-foreground">{activity.document}</p>
                  </div>
                  <span className="text-xs text-muted-foreground whitespace-nowrap">{activity.time}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Performance Metrics */}
        <Card>
          <CardHeader>
            <CardTitle>Performance Metrics</CardTitle>
            <CardDescription>Real-time system performance</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span>TPM Usage</span>
                <span>{performanceMetrics.tpmUsage}%</span>
              </div>
              <div className="w-full bg-secondary rounded-full h-2">
                <div
                  className={`h-2 rounded-full transition-all ${
                    performanceMetrics.tpmUsage > 80 ? "bg-destructive" : "bg-primary"
                  }`}
                  style={{ width: `${performanceMetrics.tpmUsage}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-sm mb-2">
                <span>Success Rate</span>
                <span>{performanceMetrics.successRate}%</span>
              </div>
              <div className="w-full bg-secondary rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-green-600 dark:bg-green-500 transition-all"
                  style={{ width: `${performanceMetrics.successRate}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-sm mb-2">
                <span>Average Latency</span>
                <span>{performanceMetrics.avgLatency}s</span>
              </div>
              <div className="w-full bg-secondary rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-blue-600 dark:bg-blue-500 transition-all"
                  style={{ width: `${(performanceMetrics.avgLatency / 5) * 100}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-sm mb-2">
                <span>Queue Size</span>
                <span>{performanceMetrics.queueSize}</span>
              </div>
              <div className="w-full bg-secondary rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-yellow-600 dark:bg-yellow-500 transition-all"
                  style={{ width: `${Math.min(100, (performanceMetrics.queueSize / 50) * 100)}%` }}
                />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Debates Table */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Debates</CardTitle>
          <CardDescription>Latest debate sessions and results</CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Topic</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Rounds</TableHead>
                <TableHead>Score</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {recentDebates.map((debate) => (
                <TableRow key={debate.id}>
                  <TableCell className="font-medium">{debate.topic}</TableCell>
                  <TableCell>{getStatusBadge(debate.status)}</TableCell>
                  <TableCell>{debate.rounds}</TableCell>
                  <TableCell>{debate.score > 0 ? `${debate.score}/10` : "-"}</TableCell>
                  <TableCell>
                    <Button variant="outline" size="sm">
                      View Details
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Quick Insights */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Quick Insight #1</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Debate accuracy increased by 5% after enabling recursive analysis in the last batch.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Quick Insight #2</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Token optimization saved 23% of costs on large document processing this week.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Quick Insight #3</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Agent pool scaling to 12 agents reduced average processing time by 15%.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
