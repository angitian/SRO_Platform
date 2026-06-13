"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { RelationshipType } from "./sro-network";

export interface RelationshipMapProps {
  relationships: {
    type: RelationshipType;
    count: number;
    avgConfidence: number;
  }[];
}

export function RelationshipMap({ relationships }: RelationshipMapProps) {
  const relationshipColors: Record<RelationshipType, string> = {
    [RelationshipType.HAS]: "#3b82f6",
    [RelationshipType.IS_A]: "#10b981",
    [RelationshipType.PART_OF]: "#f59e0b",
    [RelationshipType.RELATED_TO]: "#8b5cf6",
    [RelationshipType.CAUSES]: "#ef4444",
    [RelationshipType.ENABLES]: "#06b6d4",
    [RelationshipType.REQUIRES]: "#ec4899",
    [RelationshipType.PRECEDES]: "#84cc16",
    [RelationshipType.FOLLOWS]: "#14b8a6",
    [RelationshipType.CONTAINS]: "#f97316",
  };

  const maxCount = Math.max(...relationships.map((r) => r.count));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Relationship Map</CardTitle>
        <CardDescription>Mapping of relationship types and frequencies</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {relationships.map((rel) => {
            const width = (rel.count / maxCount) * 100;
            const color = relationshipColors[rel.type];
            return (
              <div key={rel.type} className="space-y-2">
                <div className="flex items-center justify-between">
                  <Badge
                    variant="outline"
                    style={{
                      borderColor: color,
                      color,
                    }}
                  >
                    {rel.type}
                  </Badge>
                  <div className="flex items-center gap-4 text-sm">
                    <span className="text-muted-foreground">{rel.count} triples</span>
                    <span className="text-muted-foreground">
                      {rel.avgConfidence.toFixed(1)}% avg confidence
                    </span>
                  </div>
                </div>
                <div className="w-full bg-secondary rounded-full h-2">
                  <div
                    className="h-2 rounded-full transition-all"
                    style={{ width: `${width}%`, backgroundColor: color }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
