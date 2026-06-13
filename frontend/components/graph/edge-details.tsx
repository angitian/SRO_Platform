"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export interface EdgeDetailsProps {
  edge?: {
    id: string;
    source: string;
    target: string;
    relation: string;
    weight: number;
    confidence: number;
    sourceDoc: string;
  };
}

export function EdgeDetails({ edge }: EdgeDetailsProps) {
  if (!edge) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Edge Details</CardTitle>
          <CardDescription>Select an edge to view details</CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground text-center py-8">
            Click on an edge in the graph to see its details
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Edge Details</CardTitle>
        <CardDescription>Relationship information</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <p className="text-sm font-medium">Relationship</p>
          <div className="flex items-center gap-2">
            <span className="font-medium text-blue-600">{edge.source}</span>
            <span className="text-muted-foreground">→</span>
            <Badge variant="outline">{edge.relation}</Badge>
            <span className="text-muted-foreground">→</span>
            <span className="font-medium text-purple-600">{edge.target}</span>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Weight</p>
            <p className="font-medium">{edge.weight.toFixed(2)}</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Confidence</p>
            <p className="font-medium">{(edge.confidence * 100).toFixed(1)}%</p>
          </div>
        </div>
        <div className="space-y-1">
          <p className="text-sm text-muted-foreground">Source Document</p>
          <Badge variant="secondary">{edge.sourceDoc}</Badge>
        </div>
      </CardContent>
    </Card>
  );
}
