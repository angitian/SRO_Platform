"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export enum RelationshipType {
  HAS = "has",
  IS_A = "is_a",
  PART_OF = "part_of",
  RELATED_TO = "related_to",
  CAUSES = "causes",
  ENABLES = "enables",
  REQUIRES = "requires",
  PRECEDES = "precedes",
  FOLLOWS = "follows",
  CONTAINS = "contains",
}

export interface SRONetworkProps {
  triples: {
    subject: string;
    relation: RelationshipType;
    object: string;
    confidence: number;
  }[];
}

export function SRONetwork({ triples }: SRONetworkProps) {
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

  const groupedByRelation = triples.reduce((acc, triple) => {
    if (!acc[triple.relation]) {
      acc[triple.relation] = [];
    }
    acc[triple.relation].push(triple);
    return acc;
  }, {} as Record<RelationshipType, typeof triples>);

  return (
    <Card>
      <CardHeader>
        <CardTitle>SRO Relationship Network</CardTitle>
        <CardDescription>Network grouped by relationship types</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {Object.entries(groupedByRelation).map(([relation, items]) => (
          <div key={relation} className="space-y-2">
            <div className="flex items-center gap-2">
              <div
                className="h-3 w-3 rounded-full"
                style={{ backgroundColor: relationshipColors[relation as RelationshipType] }}
              />
              <Badge
                variant="outline"
                style={{
                  borderColor: relationshipColors[relation as RelationshipType],
                  color: relationshipColors[relation as RelationshipType],
                }}
              >
                {relation} ({items.length})
              </Badge>
            </div>
            <div className="pl-5 space-y-1">
              {items.slice(0, 3).map((item, index) => (
                <div key={index} className="text-sm text-muted-foreground">
                  {item.subject} → {item.object}
                </div>
              ))}
              {items.length > 3 && (
                <div className="text-xs text-muted-foreground">
                  +{items.length - 3} more
                </div>
              )}
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
