"use client";

import { FileText, Image, FileCode, File, X, Pause, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ProgressBar } from "@/components/upload/progress-bar";
import { cn } from "@/lib/utils";

export interface FilePreviewProps {
  file: File;
  progress: number;
  status: "pending" | "uploading" | "completed" | "error" | "paused";
  error?: string;
  onRemove: () => void;
  onPause?: () => void;
  onResume?: () => void;
}

export function FilePreview({ file, progress, status, error, onRemove, onPause, onResume }: FilePreviewProps) {
  const getFileIcon = () => {
    if (file.type.startsWith("image/")) return <Image className="h-5 w-5" />;
    if (file.type.startsWith("text/")) return <FileText className="h-5 w-5" />;
    if (file.type.includes("pdf") || file.type.includes("document")) return <FileText className="h-5 w-5" />;
    if (file.type.includes("code")) return <FileCode className="h-5 w-5" />;
    return <File className="h-5 w-5" />;
  };

  const getStatusBadge = () => {
    switch (status) {
      case "completed":
        return <Badge variant="success">Completed</Badge>;
      case "uploading":
        return <Badge variant="warning">Uploading</Badge>;
      case "error":
        return <Badge variant="destructive">Error</Badge>;
      case "paused":
        return <Badge variant="secondary">Paused</Badge>;
      default:
        return <Badge variant="outline">Pending</Badge>;
    }
  };

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  };

  return (
    <div className="flex items-start gap-3 p-4 bg-muted/50 rounded-lg">
      <div className="h-10 w-10 rounded-lg bg-background flex items-center justify-center flex-shrink-0">
        {getFileIcon()}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <p className="text-sm font-medium truncate">{file.name}</p>
          {getStatusBadge()}
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground mb-2">
          <span>{formatSize(file.size)}</span>
          <span>•</span>
          <span>{progress.toFixed(0)}%</span>
        </div>
        {status === "uploading" || status === "paused" ? (
          <ProgressBar progress={progress} />
        ) : null}
        {error && (
          <p className="text-xs text-destructive mt-1">{error}</p>
        )}
      </div>
      <div className="flex items-center gap-1 flex-shrink-0">
        {status === "uploading" && onPause && (
          <Button variant="ghost" size="icon" onClick={onPause}>
            <Pause className="h-4 w-4" />
          </Button>
        )}
        {status === "paused" && onResume && (
          <Button variant="ghost" size="icon" onClick={onResume}>
            <Play className="h-4 w-4" />
          </Button>
        )}
        <Button variant="ghost" size="icon" onClick={onRemove}>
          <X className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
