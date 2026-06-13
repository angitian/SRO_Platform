"use client";

import { FilePreview } from "./file-preview";

export interface FileItem {
  id: string;
  file: File;
  progress: number;
  status: "pending" | "uploading" | "completed" | "error" | "paused";
  error?: string;
}

export interface FileListProps {
  files: FileItem[];
  onRemove: (id: string) => void;
  onPause?: (id: string) => void;
  onResume?: (id: string) => void;
}

export function FileList({ files, onRemove, onPause, onResume }: FileListProps) {
  if (files.length === 0) return null;

  return (
    <div className="space-y-3">
      {files.map((item) => (
        <FilePreview
          key={item.id}
          file={item.file}
          progress={item.progress}
          status={item.status}
          error={item.error}
          onRemove={() => onRemove(item.id)}
          onPause={onPause ? () => onPause(item.id) : undefined}
          onResume={onResume ? () => onResume(item.id) : undefined}
        />
      ))}
    </div>
  );
}
