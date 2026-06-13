"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export interface Pattern {
  id: string;
  type: "recurring" | "hierarchical" | "circular" | "anomaly";
  description: string;
  frequency: number;
  confidence: number;
  entities: string[];
}

export interface PatternDetectorProps {
  patterns: Pattern[];
}

export function PatternDetector({ patterns }: PatternDetectorProps) {
  const getPatternBadge = (type: string) => {
    switch (type) {
      case "recurring":
        return <Badge variant="success">Recurring</Badge>;
      case "hierarchical":
        return <Badge variant="warning">Hierarchical</Badge>;
      case "circular":
        return <Badge variant="destructive">Circular</Badge>;
      case "anomaly":
        return <Badge variant="outline">Anomaly</Badge>;
      default:
        return <Badge>{type}</Badge>;
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Pattern Detection</CardTitle>
        <CardDescription>Identified patterns in SRO extraction</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {patterns.map((pattern) => (
            <div
              key={pattern.id}
              className="p-4 bg-muted/50 rounded-lg space-y-2"
            >
              <div className="flex items-center justify-between">
                {getPatternBadge(pattern.type)}
                <div className="flex items-center gap-3 text-sm">
                  <span className="text-muted-foreground">
                    Frequency: {pattern.frequency}
                  </span>
                  <span className="text-muted-foreground">
                    {(pattern.confidence * 100).toFixed(0)}% confidence
                  </span>
                </div>
              </div>
              <p className="text-sm">{pattern.description}</p>
              <div className="flex flex-wrap gap-1">
                {pattern.entities.map((entity) => (
                  <Badge key={entity} variant="outline" className="text-xs">
                    {entity}
                  </Badge>
                ))}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
