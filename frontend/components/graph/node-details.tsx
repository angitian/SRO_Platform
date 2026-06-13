"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export interface NodeDetailsProps {
  node?: {
    id: string;
    label: string;
    type: string;
    connections: number;
    degree: number;
    betweenness: number;
    pagerank: number;
    cluster: string;
  };
}

export function NodeDetails({ node }: NodeDetailsProps) {
  if (!node) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Node Details</CardTitle>
          <CardDescription>Select a node to view details</CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground text-center py-8">
            Click on a node in the graph to see its details
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{node.label}</CardTitle>
        <CardDescription>Node information and metrics</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Type</p>
            <Badge variant="outline">{node.type}</Badge>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Cluster</p>
            <Badge variant="secondary">{node.cluster}</Badge>
          </div>
        </div>
        <div className="space-y-2">
          <p className="text-sm font-medium">Graph Metrics</p>
          <div className="space-y-1 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Connections</span>
              <span className="font-medium">{node.connections}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Degree</span>
              <span className="font-medium">{node.degree}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Betweenness</span>
              <span className="font-medium">{node.betweenness.toFixed(3)}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">PageRank</span>
              <span className="font-medium">{node.pagerank.toFixed(3)}</span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
