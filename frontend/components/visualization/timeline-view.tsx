"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export interface TimelineEvent {
  id: string;
  timestamp: string;
  subject: string;
  relation: string;
  object: string;
  document: string;
}

export interface TimelineViewProps {
  events: TimelineEvent[];
}

export function TimelineView({ events }: TimelineViewProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Temporal View</CardTitle>
        <CardDescription>SRO extraction timeline across documents</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {events.map((event, index) => (
            <div key={event.id} className="flex items-start gap-4">
              <div className="flex flex-col items-center">
                <div className="h-4 w-4 rounded-full bg-primary" />
                {index < events.length - 1 && (
                  <div className="w-0.5 h-full bg-border mt-1" />
                )}
              </div>
              <div className="flex-1 pb-4">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm font-medium">{event.timestamp}</span>
                  <Badge variant="outline">{event.document}</Badge>
                </div>
                <p className="text-sm">
                  <span className="font-medium text-blue-600">{event.subject}</span>
                  <span className="text-muted-foreground"> {event.relation} </span>
                  <span className="font-medium text-purple-600">{event.object}</span>
                </p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
