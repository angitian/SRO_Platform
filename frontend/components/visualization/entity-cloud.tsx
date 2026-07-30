"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useFontSize } from "@/lib/accessibility/font-size-provider";

export enum EntityType {
  CONCEPT = "concept",
  ENTITY = "entity",
  PROCESS = "process",
  EVENT = "event",
  LOCATION = "location",
  TIME = "time",
  QUANTITY = "quantity",
  ATTRIBUTE = "attribute",
}

export interface EntityCloudProps {
  entities: {
    name: string;
    type: EntityType;
    count: number;
  }[];
}

export function EntityCloud({ entities }: EntityCloudProps) {
  const { contentScaleValue } = useFontSize();
  const typeColors: Record<EntityType, string> = {
    [EntityType.CONCEPT]: "#3b82f6",
    [EntityType.ENTITY]: "#10b981",
    [EntityType.PROCESS]: "#f59e0b",
    [EntityType.EVENT]: "#ef4444",
    [EntityType.LOCATION]: "#8b5cf6",
    [EntityType.TIME]: "#06b6d4",
    [EntityType.QUANTITY]: "#ec4899",
    [EntityType.ATTRIBUTE]: "#84cc16",
  };

  const maxCount = Math.max(...entities.map((e) => e.count));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Entity Cloud</CardTitle>
        <CardDescription>Word cloud of extracted entities by type</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="flex flex-wrap gap-3 justify-center items-center min-h-64">
          {entities.map((entity) => {
            const fontSize = (12 + (entity.count / maxCount) * 24) * contentScaleValue;
            const color = typeColors[entity.type];
            return (
              <span
                key={entity.name}
                className="cursor-pointer hover:opacity-80 transition-opacity"
                style={{
                  fontSize: `${fontSize}px`,
                  color,
                  fontWeight: entity.count / maxCount > 0.5 ? "bold" : "normal",
                }}
                title={`${entity.type} (${entity.count} occurrences)`}
              >
                {entity.name}
              </span>
            );
          })}
        </div>
        <div className="mt-4 flex flex-wrap gap-2 justify-center">
          {Object.entries(typeColors).map(([type, color]) => (
            <div key={type} className="flex items-center gap-1 text-xs">
              <div
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: color }}
              />
              <span className="text-muted-foreground">{type}</span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
