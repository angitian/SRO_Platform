"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Lightbulb, TrendingUp, AlertTriangle, CheckCircle, ArrowRight } from "lucide-react";

export interface RecommendationPanelProps {
  recommendations: {
    id: string;
    type: "optimization" | "warning" | "success" | "action";
    title: string;
    description: string;
    impact: "high" | "medium" | "low";
    priority: number;
  }[];
  onApply?: (id: string) => void;
  onDismiss?: (id: string) => void;
}

export function RecommendationPanel({
  recommendations,
  onApply,
  onDismiss,
}: RecommendationPanelProps) {
  const getIcon = (type: string) => {
    switch (type) {
      case "optimization":
        return <TrendingUp className="h-5 w-5 text-blue-600" />;
      case "warning":
        return <AlertTriangle className="h-5 w-5 text-yellow-600" />;
      case "success":
        return <CheckCircle className="h-5 w-5 text-green-600" />;
      case "action":
        return <Lightbulb className="h-5 w-5 text-purple-600" />;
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

  const sortedRecommendations = [...recommendations].sort((a, b) => a.priority - b.priority);

  return (
    <Card>
      <CardHeader>
        <CardTitle>AI Recommendations</CardTitle>
        <CardDescription>Automated insights and improvement suggestions</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {sortedRecommendations.map((rec) => (
            <div key={rec.id} className="p-4 bg-muted/50 rounded-lg space-y-3">
              <div className="flex items-start gap-3">
                <div className="flex-shrink-0 mt-0.5">{getIcon(rec.type)}</div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <p className="text-sm font-medium">{rec.title}</p>
                    {getImpactBadge(rec.impact)}
                  </div>
                  <p className="text-sm text-muted-foreground">{rec.description}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {rec.type === "action" && onApply && (
                  <Button
                    size="sm"
                    onClick={() => onApply(rec.id)}
                    className="flex-1"
                  >
                    Apply
                    <ArrowRight className="h-4 w-4 ml-2" />
                  </Button>
                )}
                {onDismiss && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => onDismiss(rec.id)}
                  >
                    Dismiss
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
