"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Lightbulb, TrendingUp, AlertTriangle, Target } from "lucide-react";

export interface Insight {
  id: string;
  type: "opportunity" | "trend" | "anomaly" | "recommendation";
  title: string;
  description: string;
  impact: "high" | "medium" | "low";
  actionable: boolean;
}

export interface InsightExplorerProps {
  insights: Insight[];
}

export function InsightExplorer({ insights }: InsightExplorerProps) {
  const getInsightIcon = (type: string) => {
    switch (type) {
      case "opportunity":
        return <Lightbulb className="h-5 w-5 text-yellow-600" />;
      case "trend":
        return <TrendingUp className="h-5 w-5 text-green-600" />;
      case "anomaly":
        return <AlertTriangle className="h-5 w-5 text-red-600" />;
      case "recommendation":
        return <Target className="h-5 w-5 text-blue-600" />;
      default:
        return <Lightbulb className="h-5 w-5" />;
    }
  };

  const getImpactBadge = (impact: string) => {
    switch (impact) {
      case "high":
        return <Badge variant="destructive">High Impact</Badge>;
      case "medium":
        return <Badge variant="warning">Medium Impact</Badge>;
      case "low":
        return <Badge variant="outline">Low Impact</Badge>;
      default:
        return <Badge>{impact}</Badge>;
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Insight Explorer</CardTitle>
        <CardDescription>Automated insights from SRO analysis</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {insights.map((insight) => (
            <div
              key={insight.id}
              className="p-4 bg-muted/50 rounded-lg space-y-3"
            >
              <div className="flex items-start gap-3">
                <div className="flex-shrink-0 mt-0.5">
                  {getInsightIcon(insight.type)}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <p className="text-sm font-medium">{insight.title}</p>
                    {getImpactBadge(insight.impact)}
                    {insight.actionable && (
                      <Badge variant="success">Actionable</Badge>
                    )}
                  </div>
                  <p className="text-sm text-muted-foreground">
                    {insight.description}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
