"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ProgressBar } from "@/components/upload/progress-bar";
import { Badge } from "@/components/ui/badge";

export interface BatchProgressProps {
  total: number;
  completed: number;
  processing: number;
  failed: number;
  estimatedTimeRemaining?: string;
}

export function BatchProgress({
  total,
  completed,
  processing,
  failed,
  estimatedTimeRemaining,
}: BatchProgressProps) {
  const overallProgress = ((completed + processing) / total) * 100;
  const successRate = total > 0 ? (completed / total) * 100 : 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Batch Progress</CardTitle>
        <CardDescription>
          Overall processing status for current batch
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Overall Progress */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium">Overall Progress</span>
            <span className="text-sm text-muted-foreground">
              {completed + processing} / {total}
            </span>
          </div>
          <ProgressBar progress={overallProgress} />
          <div className="flex justify-between mt-1">
            <span className="text-xs text-muted-foreground">{overallProgress.toFixed(0)}%</span>
            {estimatedTimeRemaining && (
              <span className="text-xs text-muted-foreground">
                ~{estimatedTimeRemaining} remaining
              </span>
            )}
          </div>
        </div>

        {/* Statistics */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Completed</p>
            <p className="text-2xl font-bold text-green-600">{completed}</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Processing</p>
            <p className="text-2xl font-bold text-yellow-600">{processing}</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Failed</p>
            <p className="text-2xl font-bold text-red-600">{failed}</p>
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">Success Rate</p>
            <p className="text-2xl font-bold">{successRate.toFixed(0)}%</p>
          </div>
        </div>

        {/* Status Summary */}
        <div className="flex items-center gap-4 pt-2 border-t">
          <div className="flex items-center gap-2">
            <div className="h-3 w-3 rounded-full bg-green-600" />
            <span className="text-xs text-muted-foreground">Completed</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="h-3 w-3 rounded-full bg-yellow-600" />
            <span className="text-xs text-muted-foreground">Processing</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="h-3 w-3 rounded-full bg-red-600" />
            <span className="text-xs text-muted-foreground">Failed</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
