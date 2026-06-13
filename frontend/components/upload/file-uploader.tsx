"use client";

import { useState, useCallback, useRef } from "react";
import { Upload, X, Play, Pause, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { FileList, FileItem } from "./file-list";
import { UploadStatus } from "./upload-status";

export interface FileUploaderProps {
  onUpload?: (files: File[]) => void;
  /** If provided, called for each file instead of the simulation */
  uploadFn?: (file: File, onProgress: (pct: number) => void) => Promise<void>;
  acceptedTypes?: string[];
  maxSize?: number; // in MB
  maxFiles?: number;
}

export function FileUploader({
  onUpload,
  uploadFn,
  acceptedTypes = [".pdf", ".doc", ".docx", ".txt", ".md"],
  maxSize = 10,
  maxFiles = 20,
}: FileUploaderProps) {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [isPaused, setIsPaused] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();

    const droppedFiles = Array.from(e.dataTransfer.files);
    addFiles(droppedFiles);
  }, []);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(e.target.files || []);
    addFiles(selectedFiles);
  };

  const addFiles = (newFiles: File[]) => {
    if (files.length + newFiles.length > maxFiles) {
      alert(`Maximum ${maxFiles} files allowed`);
      return;
    }

    const validFiles = newFiles.filter((file) => {
      const extension = "." + file.name.split(".").pop()?.toLowerCase();
      const isValidType = acceptedTypes.includes(extension);
      const isValidSize = file.size <= maxSize * 1024 * 1024;
      
      if (!isValidType) {
        alert(`File type not accepted: ${file.name}`);
        return false;
      }
      if (!isValidSize) {
        alert(`File too large: ${file.name} (max ${maxSize}MB)`);
        return false;
      }
      
      return true;
    });

    const newFileItems: FileItem[] = validFiles.map((file) => ({
      id: Math.random().toString(36).substr(2, 9),
      file,
      progress: 0,
      status: "pending",
    }));

    setFiles((prev) => [...prev, ...newFileItems]);
  };

  const removeFile = (id: string) => {
    setFiles((prev) => prev.filter((item) => item.id !== id));
  };

  const pauseUpload = (id: string) => {
    setFiles((prev) =>
      prev.map((item) => (item.id === id ? { ...item, status: "paused" as const } : item))
    );
  };

  const resumeUpload = (id: string) => {
    setFiles((prev) =>
      prev.map((item) => (item.id === id ? { ...item, status: "uploading" as const } : item))
    );
  };

  const startUpload = () => {
    setIsPaused(false);
    if (uploadFn) {
      realUpload();
    } else {
      simulateUpload();
    }
  };

  const realUpload = () => {
    const pending = files.filter((f) => f.status === "pending" || f.status === "paused");
    if (pending.length === 0) return;

    setFiles((prev) =>
      prev.map((item) =>
        item.status === "pending" || item.status === "paused"
          ? { ...item, status: "uploading" as const }
          : item
      )
    );

    pending.forEach((item) => {
      uploadFn!(item.file, (pct) => {
        setFiles((prev) =>
          prev.map((f) => (f.id === item.id ? { ...f, progress: pct } : f))
        );
      })
        .then(() => {
          setFiles((prev) => {
            const updated = prev.map((f) =>
              f.id === item.id ? { ...f, progress: 100, status: "completed" as const } : f
            );
            const allDone = updated.every((f) => f.status === "completed" || f.status === "error");
            if (allDone && onUpload) onUpload(updated.map((f) => f.file));
            return updated;
          });
        })
        .catch((err: unknown) => {
          const msg = err instanceof Error ? err.message : "Upload failed";
          setFiles((prev) =>
            prev.map((f) =>
              f.id === item.id ? { ...f, status: "error" as const, error: msg } : f
            )
          );
        });
    });
  };

  const pauseAll = () => {
    setIsPaused(true);
    setFiles((prev) =>
      prev.map((item) =>
        item.status === "uploading" ? { ...item, status: "paused" as const } : item
      )
    );
  };

  const cancelAll = () => {
    setFiles([]);
  };

  const simulateUpload = () => {
    setFiles((prev) =>
      prev.map((item) => {
        if (item.status === "pending" || item.status === "paused") {
          return { ...item, status: "uploading" as const };
        }
        return item;
      })
    );

    const interval = setInterval(() => {
      if (isPaused) {
        clearInterval(interval);
        return;
      }

      setFiles((prev) => {
        const updated = prev.map((item) => {
          if (item.status === "uploading" && item.progress < 100) {
            const newProgress = Math.min(100, item.progress + Math.random() * 15);
            if (newProgress >= 100) {
              return { ...item, progress: 100, status: "completed" as const };
            }
            return { ...item, progress: newProgress };
          }
          return item;
        });

        const allCompleted = updated.every((item) => item.status === "completed");
        if (allCompleted) {
          clearInterval(interval);
          if (onUpload) {
            onUpload(updated.map((item) => item.file));
          }
        }

        return updated;
      });
    }, 500);

    return () => clearInterval(interval);
  };

  const stats = files.reduce(
    (acc, item) => {
      acc.total++;
      if (item.status === "completed") acc.completed++;
      if (item.status === "uploading") acc.uploading++;
      if (item.status === "error") acc.error++;
      if (item.status === "paused") acc.paused++;
      return acc;
    },
    { total: 0, completed: 0, uploading: 0, error: 0, paused: 0 }
  );

  return (
    <Card className="w-full max-w-4xl">
      <CardHeader>
        <CardTitle>Upload Documents</CardTitle>
        <CardDescription>
          Upload lesson plans and documents for SRO extraction
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Drop Zone */}
        <div
          className="border-2 border-dashed rounded-lg p-12 text-center transition-colors hover:border-primary/50 cursor-pointer"
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <Upload className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
          <p className="text-sm text-muted-foreground mb-2">
            Drag and drop files here, or click to select
          </p>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept={acceptedTypes.join(",")}
            onChange={handleFileSelect}
            className="hidden"
          />
          <Button type="button" variant="outline">
            Browse Files
          </Button>
          <p className="text-xs text-muted-foreground mt-2">
            Accepted: {acceptedTypes.join(", ")} (Max {maxSize}MB, {maxFiles} files)
          </p>
        </div>

        {/* Upload Status */}
        {files.length > 0 && <UploadStatus {...stats} />}

        {/* File List */}
        <FileList
          files={files}
          onRemove={removeFile}
          onPause={pauseUpload}
          onResume={resumeUpload}
        />

        {/* Action Buttons */}
        {files.length > 0 && (
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Button onClick={startUpload} disabled={isPaused || stats.uploading > 0}>
                <Play className="h-4 w-4 mr-2" />
                Start Upload
              </Button>
              <Button variant="outline" onClick={pauseAll} disabled={stats.uploading === 0}>
                <Pause className="h-4 w-4 mr-2" />
                Pause All
              </Button>
            </div>
            <Button variant="destructive" onClick={cancelAll}>
              <Trash2 className="h-4 w-4 mr-2" />
              Cancel All
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
