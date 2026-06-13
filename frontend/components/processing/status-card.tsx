"use client";

import * as React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ProgressBar } from "@/components/upload/progress-bar";
import { cn } from "@/lib/utils";

export interface ProcessingStatus {
  id: string;
  documentName: string;
  status: "queued" | "processing" | "completed" | "error";
  progress: number;
  stage: string;
  error?: string;
  startedAt: string;
}

export interface StatusCardProps extends React.HTMLAttributes<HTMLDivElement> {
  processing: ProcessingStatus;
}

export function StatusCard({ processing, className, ...props }: StatusCardProps) {
  const getStatusBadge = () => {
    switch (processing.status) {
      case "completed":
        return <Badge variant="success">Completed</Badge>;
      case "processing":
        return <Badge variant="warning">Processing</Badge>;
      case "error":
        return <Badge variant="destructive">Error</Badge>;
      case "queued":
        return <Badge variant="secondary">Queued</Badge>;
      default:
        return <Badge>{processing.status}</Badge>;
    }
  };

  const getStatusColor = () => {
    switch (processing.status) {
      case "completed":
        return "bg-green-600";
      case "processing":
        return "bg-yellow-600";
      case "error":
        return "bg-red-600";
      case "queued":
        return "bg-blue-600";
      default:
        return "bg-primary";
    }
  };

  return (
    <Card className={cn("", className)} {...props}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-base">{processing.documentName}</CardTitle>
            <CardDescription className="text-xs">
              Started: {processing.startedAt}
            </CardDescription>
          </div>
          {getStatusBadge()}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between text-sm">
          <span className="text-muted-foreground">Stage:</span>
          <span className="font-medium">{processing.stage}</span>
        </div>
        {processing.status === "processing" && (
          <ProgressBar progress={processing.progress} color={getStatusColor()} />
        )}
        {processing.status === "completed" && (
          <ProgressBar progress={100} color="bg-green-600" />
        )}
        {processing.error && (
          <p className="text-xs text-destructive">{processing.error}</p>
        )}
      </CardContent>
    </Card>
  );
}
