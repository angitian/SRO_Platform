"use client";

import { Badge } from "@/components/ui/badge";

export interface UploadStatusProps {
  total: number;
  completed: number;
  uploading: number;
  error: number;
  paused: number;
}

export function UploadStatus({ total, completed, uploading, error, paused }: UploadStatusProps) {
  return (
    <div className="flex items-center gap-4 p-4 bg-muted/50 rounded-lg">
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium">Total:</span>
        <Badge variant="outline">{total}</Badge>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium">Completed:</span>
        <Badge variant="success">{completed}</Badge>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium">Uploading:</span>
        <Badge variant="warning">{uploading}</Badge>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium">Paused:</span>
        <Badge variant="secondary">{paused}</Badge>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium">Error:</span>
        <Badge variant="destructive">{error}</Badge>
      </div>
    </div>
  );
}
