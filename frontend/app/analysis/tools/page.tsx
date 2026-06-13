"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { QualityMetrics } from "@/components/analysis/quality-metrics";
import { PatternDetector } from "@/components/analysis/pattern-detector";
import { ComparisonTool } from "@/components/analysis/comparison-tool";
import { ReportGenerator } from "@/components/analysis/report-generator";
import { InsightExplorer } from "@/components/analysis/insight-explorer";
import { TrendingUp, AlertTriangle, BarChart, Brain, RefreshCw } from "lucide-react";

export default function AnalysisToolsPage() {
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const [patterns, setPatterns] = useState([
    {
      id: "1",
      type: "recurring" as const,
      description: "Linear equations consistently have slope and y-intercept properties",
      frequency: 12,
      confidence: 0.94,
      entities: ["Linear Equation", "Slope", "Y-Intercept"],
    },
    {
      id: "2",
      type: "hierarchical" as const,
      description: "Functions are part of broader mathematical concepts",
      frequency: 8,
      confidence: 0.89,
      entities: ["Function", "Algebra", "Calculus"],
    },
    {
      id: "3",
      type: "anomaly" as const,
      description: "Inconsistent terminology for gradient vs slope",
      frequency: 3,
      confidence: 0.76,
      entities: ["Slope", "Gradient"],
    },
  ]);

  const [insights, setInsights] = useState([
    {
      id: "1",
      type: "opportunity" as const,
      title: "Standardize Terminology",
      description: "Consider standardizing the use of 'slope' vs 'gradient' across all documents for better consistency",
      impact: "medium" as const,
      actionable: true,
    },
    {
      id: "2",
      type: "trend" as const,
      title: "Increasing Extraction Accuracy",
      description: "SRO extraction accuracy has improved by 12% over the last month",
      impact: "high" as const,
      actionable: false,
    },
    {
      id: "3",
      type: "recommendation" as const,
      title: "Add Domain Examples",
      description: "Include more real-world examples to improve entity recognition",
      impact: "high" as const,
      actionable: true,
    },
    {
      id: "4",
      type: "anomaly" as const,
      title: "Circular Relationship Detected",
      description: "Potential circular relationship in algebra concept hierarchy",
      impact: "low" as const,
      actionable: true,
    },
  ]);

  const handleRunAnalysis = () => {
    setIsAnalyzing(true);
    setTimeout(() => {
      setIsAnalyzing(false);
    }, 2000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">SRO Analysis Tools</h1>
          <p className="text-muted-foreground">
            Advanced analysis and insights for SRO extraction
          </p>
        </div>
        <Button onClick={handleRunAnalysis} disabled={isAnalyzing}>
          <RefreshCw className={`h-4 w-4 mr-2 ${isAnalyzing ? "animate-spin" : ""}`} />
          {isAnalyzing ? "Analyzing..." : "Run Analysis"}
        </Button>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Triples</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">156</p>
            <p className="text-xs text-green-600">+12 from last analysis</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Patterns Found</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{patterns.length}</p>
            <p className="text-xs text-muted-foreground">3 recurring</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Insights</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{insights.length}</p>
            <p className="text-xs text-yellow-600">2 actionable</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Anomalies</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">2</p>
            <p className="text-xs text-red-600">Requires attention</p>
          </CardContent>
        </Card>
      </div>

      {/* Analysis Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Quality Metrics */}
        <QualityMetrics
          totalTriples={156}
          avgConfidence={91.5}
          validTriples={148}
          invalidTriples={8}
          completeness={94.2}
          consistency={91.8}
          accuracy={93.7}
        />

        {/* Pattern Detector */}
        <PatternDetector patterns={patterns} />
      </div>

      {/* Comparison Tool */}
      <ComparisonTool />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Report Generator */}
        <ReportGenerator />

        {/* Insight Explorer */}
        <InsightExplorer insights={insights} />
      </div>

      {/* Statistical Analysis */}
      <Card>
        <CardHeader>
          <CardTitle>Statistical Analysis</CardTitle>
          <CardDescription>Advanced statistics and trends</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-green-600" />
                <p className="text-sm font-medium">Trend Identification</p>
              </div>
              <p className="text-sm text-muted-foreground">
                SRO extraction accuracy has shown a consistent upward trend over the past 30 days, with a 12% improvement in confidence scores.
              </p>
              <Badge variant="success">Positive Trend</Badge>
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-yellow-600" />
                <p className="text-sm font-medium">Anomaly Detection</p>
              </div>
              <p className="text-sm text-muted-foreground">
                2 anomalies detected in recent extractions, primarily related to terminology inconsistencies between documents.
              </p>
              <Badge variant="warning">2 Anomalies</Badge>
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-blue-600" />
                <p className="text-sm font-medium">Predictive Analytics</p>
              </div>
              <p className="text-sm text-muted-foreground">
                Based on current trends, projected accuracy for next week is 94.2% with high confidence.
              </p>
              <Badge variant="outline">94.2% Projected</Badge>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Automated Insights Summary */}
      <Card>
        <CardHeader>
          <CardTitle>Automated Insights Summary</CardTitle>
          <CardDescription>AI-generated insights from analysis</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex items-start gap-3 p-4 bg-green-50 dark:bg-green-950/20 rounded-lg">
              <BarChart className="h-5 w-5 text-green-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-green-900 dark:text-green-100">
                  Quality Improvement
                </p>
                <p className="text-sm text-muted-foreground">
                  Overall SRO quality has improved by 8% since last analysis. Focus on reducing circular relationships.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3 p-4 bg-blue-50 dark:bg-blue-950/20 rounded-lg">
              <Brain className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-blue-900 dark:text-blue-100">
                  Pattern Recognition
                </p>
                <p className="text-sm text-muted-foreground">
                  Recurring patterns in linear equation concepts suggest strong domain understanding. Leverage this for training.
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
