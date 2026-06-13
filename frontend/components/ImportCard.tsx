"use client";

import { useRef, ChangeEvent } from "react";

interface ImportCardProps {
  title: string;
  status: "success" | "pending" | "none";
  count: number;
  lastSync: string;
  fileType: "obec" | "moe" | "cc";
  uploading?: boolean;
  onUpload: (file: File, type: "obec" | "moe" | "cc") => void;
}

export function ImportCard({ title, status, count, lastSync, fileType, uploading, onUpload }: ImportCardProps) {
  const fileRef = useRef<HTMLInputElement>(null);

  const statusColors = {
    success: "bg-green-100 text-green-800",
    pending: "bg-yellow-100 text-yellow-800",
    none: "bg-gray-100 text-gray-800"
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    onUpload(file, fileType);
    e.target.value = ""; // reset
  };

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">{title}</h3>
        <span className={`px-2 py-1 rounded-full text-xs ${statusColors[status]}`}>
          {status}
        </span>
      </div>
      <div className="space-y-2 mb-4">
        <div className="flex justify-between text-sm">
          <span className="text-gray-600">Standards:</span>
          <span className="font-medium">{count}</span>
        </div>
        <div className="flex justify-between text-sm">
          <span className="text-gray-600">Last Sync:</span>
          <span className="font-medium">{lastSync}</span>
        </div>
      </div>
      <input
        ref={fileRef}
        type="file"
        accept=".csv,.json"
        onChange={handleFileChange}
        className="hidden"
      />
      <button
        onClick={() => fileRef.current?.click()}
        disabled={uploading}
        className="w-full bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-sm font-medium py-2 rounded-lg transition-colors disabled:opacity-50"
      >
        {uploading ? "กำลังอัปโหลด..." : "📤 อัปโหลดไฟล์"}
      </button>
    </div>
  );
}
