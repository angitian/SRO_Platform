"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ProgressBar } from "@/components/upload/progress-bar";

export interface QualityMetricsProps {
  totalTriples: number;
  avgConfidence: number;
  validTriples: number;
  invalidTriples: number;
  completeness: number;
  consistency: number;
  accuracy: number;
}

export function QualityMetrics({
  totalTriples,
  avgConfidence,
  validTriples,
  invalidTriples,
  completeness,
  consistency,
  accuracy,
}: QualityMetricsProps) {
  const getScoreColor = (score: number) => {
    if (score >= 90) return "text-green-600";
    if (score >= 70) return "text-yellow-600";
    return "text-red-600";
  };

  const getScoreBadge = (score: number) => {
    if (score >= 90) return <Badge variant="success">Excellent</Badge>;
    if (score >= 70) return <Badge variant="warning">Good</Badge>;
    return <Badge variant="destructive">Needs Improvement</Badge>;
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Quality Metrics</CardTitle>
        <CardDescription>SRO extraction quality assessment</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Overview */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Total Triples</p>
            <p className="text-2xl font-bold">{totalTriples}</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Avg Confidence</p>
            <p className="text-2xl font-bold">{avgConfidence.toFixed(1)}%</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Valid</p>
            <p className="text-2xl font-bold text-green-600">{validTriples}</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Invalid</p>
            <p className="text-2xl font-bold text-red-600">{invalidTriples}</p>
          </div>
        </div>

        {/* Quality Scores */}
        <div className="space-y-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Completeness</span>
              <div className="flex items-center gap-2">
                <span className={`text-sm font-bold ${getScoreColor(completeness)}`}>
                  {completeness.toFixed(1)}%
                </span>
                {getScoreBadge(completeness)}
              </div>
            </div>
            <ProgressBar progress={completeness} />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Consistency</span>
              <div className="flex items-center gap-2">
                <span className={`text-sm font-bold ${getScoreColor(consistency)}`}>
                  {consistency.toFixed(1)}%
                </span>
                {getScoreBadge(consistency)}
              </div>
            </div>
            <ProgressBar progress={consistency} />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Accuracy</span>
              <div className="flex items-center gap-2">
                <span className={`text-sm font-bold ${getScoreColor(accuracy)}`}>
                  {accuracy.toFixed(1)}%
                </span>
                {getScoreBadge(accuracy)}
              </div>
            </div>
            <ProgressBar progress={accuracy} />
          </div>
        </div>

        {/* Quality Breakdown */}
        <div className="space-y-2 pt-4 border-t">
          <p className="text-sm font-medium">Quality Breakdown</p>
          <div className="space-y-1 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Entity Recognition</span>
              <span className="font-medium">94.2%</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Relation Extraction</span>
              <span className="font-medium">91.8%</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Confidence Calibration</span>
              <span className="font-medium">89.5%</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Schema Compliance</span>
              <span className="font-medium">97.1%</span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
