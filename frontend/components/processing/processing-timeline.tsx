"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { CheckCircle, Clock, AlertCircle, Loader2 } from "lucide-react";

export interface TimelineEvent {
  id: string;
  stage: string;
  status: "pending" | "in-progress" | "completed" | "error";
  timestamp?: string;
  duration?: string;
}

export interface ProcessingTimelineProps {
  events: TimelineEvent[];
}

export function ProcessingTimeline({ events }: ProcessingTimelineProps) {
  const getEventIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="h-4 w-4 text-green-600" />;
      case "in-progress":
        return <Loader2 className="h-4 w-4 text-yellow-600 animate-spin" />;
      case "error":
        return <AlertCircle className="h-4 w-4 text-red-600" />;
      default:
        return <Clock className="h-4 w-4 text-muted-foreground" />;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return <Badge variant="success">Completed</Badge>;
      case "in-progress":
        return <Badge variant="warning">In Progress</Badge>;
      case "error":
        return <Badge variant="destructive">Error</Badge>;
      default:
        return <Badge variant="outline">Pending</Badge>;
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Processing Timeline</CardTitle>
        <CardDescription>Document processing stages</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {events.map((event, index) => (
            <div key={event.id} className="flex items-start gap-4">
              <div className="flex flex-col items-center">
                <div className="h-8 w-8 rounded-full bg-background border-2 border-primary flex items-center justify-center">
                  {getEventIcon(event.status)}
                </div>
                {index < events.length - 1 && (
                  <div className="w-0.5 h-8 bg-border mt-1" />
                )}
              </div>
              <div className="flex-1 pt-1">
                <div className="flex items-center gap-2 mb-1">
                  <p className="text-sm font-medium">{event.stage}</p>
                  {getStatusBadge(event.status)}
                </div>
                {event.timestamp && (
                  <p className="text-xs text-muted-foreground">{event.timestamp}</p>
                )}
                {event.duration && (
                  <p className="text-xs text-muted-foreground">Duration: {event.duration}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
