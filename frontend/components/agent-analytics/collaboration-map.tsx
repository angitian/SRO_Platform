"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export interface CollaborationMapProps {
  collaborations: {
    agent1: string;
    agent2: string;
    frequency: number;
    avgConsensus: number;
  }[];
}

export function CollaborationMap({ collaborations }: CollaborationMapProps) {
  const maxFrequency = Math.max(...collaborations.map((c) => c.frequency));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Agent Collaboration Map</CardTitle>
        <CardDescription>Collaboration frequency and consensus between agents</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {collaborations.map((collab, index) => (
            <div key={index} className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Badge variant="outline">{collab.agent1}</Badge>
                  <span className="text-muted-foreground">↔</span>
                  <Badge variant="outline">{collab.agent2}</Badge>
                </div>
                <div className="flex items-center gap-3 text-sm">
                  <span className="text-muted-foreground">{collab.frequency} debates</span>
                  <span className="font-medium">{collab.avgConsensus.toFixed(0)}% consensus</span>
                </div>
              </div>
              <div className="w-full bg-secondary rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-primary"
                  style={{ width: `${(collab.frequency / maxFrequency) * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
