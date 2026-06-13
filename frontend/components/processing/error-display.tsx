"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AlertCircle, RefreshCw, X } from "lucide-react";

export interface ErrorItem {
  id: string;
  documentName: string;
  error: string;
  stage: string;
  timestamp: string;
}

export interface ErrorDisplayProps {
  errors: ErrorItem[];
  onRetry?: (id: string) => void;
  onDismiss?: (id: string) => void;
  onClearAll?: () => void;
}

export function ErrorDisplay({ errors, onRetry, onDismiss, onClearAll }: ErrorDisplayProps) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Processing Errors</CardTitle>
            <CardDescription>{errors.length} errors detected</CardDescription>
          </div>
          {errors.length > 0 && onClearAll && (
            <Button variant="outline" size="sm" onClick={onClearAll}>
              Clear All
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {errors.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <AlertCircle className="h-12 w-12 mx-auto mb-2 opacity-50" />
            <p>No errors detected</p>
          </div>
        ) : (
          <div className="space-y-3">
            {errors.map((error) => (
              <div
                key={error.id}
                className="flex items-start gap-3 p-4 bg-destructive/10 border border-destructive/20 rounded-lg"
              >
                <AlertCircle className="h-5 w-5 text-destructive flex-shrink-0 mt-0.5" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium">{error.documentName}</p>
                  <p className="text-xs text-muted-foreground mb-1">
                    {error.stage} • {error.timestamp}
                  </p>
                  <p className="text-sm text-destructive">{error.error}</p>
                </div>
                <div className="flex items-center gap-1 flex-shrink-0">
                  {onRetry && (
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => onRetry(error.id)}
                      title="Retry"
                    >
                      <RefreshCw className="h-4 w-4" />
                    </Button>
                  )}
                  {onDismiss && (
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => onDismiss(error.id)}
                      title="Dismiss"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
