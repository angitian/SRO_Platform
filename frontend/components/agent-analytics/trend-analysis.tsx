"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

export interface TrendAnalysisProps {
  trends: {
    metric: string;
    current: number;
    previous: number;
    change: number;
    trend: "up" | "down" | "stable";
    prediction: number;
  }[];
}

export function TrendAnalysis({ trends }: TrendAnalysisProps) {
  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case "up":
        return <TrendingUp className="h-4 w-4 text-green-600" />;
      case "down":
        return <TrendingDown className="h-4 w-4 text-red-600" />;
      default:
        return <Minus className="h-4 w-4 text-muted-foreground" />;
    }
  };

  const getTrendBadge = (trend: string) => {
    switch (trend) {
      case "up":
        return <Badge variant="success">Improving</Badge>;
      case "down":
        return <Badge variant="destructive">Declining</Badge>;
      default:
        return <Badge variant="secondary">Stable</Badge>;
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Trend Analysis</CardTitle>
        <CardDescription>Performance trends and predictions</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {trends.map((trend, index) => (
            <div key={index} className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  {getTrendIcon(trend.trend)}
                  <span className="font-medium">{trend.metric}</span>
                </div>
                {getTrendBadge(trend.trend)}
              </div>
              <div className="grid grid-cols-3 gap-4 text-sm">
                <div>
                  <p className="text-muted-foreground">Current</p>
                  <p className="font-medium">{trend.current}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Previous</p>
                  <p className="font-medium">{trend.previous}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Change</p>
                  <p className={`font-medium ${trend.change >= 0 ? "text-green-600" : "text-red-600"}`}>
                    {trend.change >= 0 ? "+" : ""}{trend.change.toFixed(1)}%
                  </p>
                </div>
              </div>
              <div className="pt-2 border-t">
                <p className="text-xs text-muted-foreground">
                  Predicted: {trend.prediction} ({trend.trend === "up" ? "↑" : trend.trend === "down" ? "↓" : "→"})
                </p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
