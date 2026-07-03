"use client";

import { FileText, BarChart3, Upload, KeyRound } from "lucide-react";

interface WorkspaceTabsProps {
  activeTab: 'assessment' | 'answer_key' | 'performance' | 'upload_lesson';
  onTabChange: (tab: 'assessment' | 'answer_key' | 'performance' | 'upload_lesson') => void;
}

export function WorkspaceTabs({ activeTab, onTabChange }: WorkspaceTabsProps) {
  return (
    <div className="bg-white rounded-2xl border shadow-sm p-2 mb-4">
      <div className="flex gap-2">
        <button
          onClick={() => onTabChange('upload_lesson')}
          className={`flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-5 py-3 rounded-xl transition-all ${
            activeTab === 'upload_lesson'
              ? 'bg-purple-600 hover:bg-purple-700 text-white shadow-md'
              : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
          }`}
        >
          <Upload className="w-4 h-4" />
          📋 อัพโหลดแผนการสอน
        </button>
        <button
          onClick={() => onTabChange('assessment')}
          className={`flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-5 py-3 rounded-xl transition-all ${
            activeTab === 'assessment'
              ? 'bg-blue-600 hover:bg-blue-700 text-white shadow-md'
              : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
          }`}
        >
          <FileText className="w-4 h-4" />
          📝 อัพโหลดข้อสอบ
        </button>
        <button
          onClick={() => onTabChange('answer_key')}
          className={`flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-5 py-3 rounded-xl transition-all ${
            activeTab === 'answer_key'
              ? 'bg-amber-600 hover:bg-amber-700 text-white shadow-md'
              : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
          }`}
        >
          <KeyRound className="w-4 h-4" />
          🔑 บันทึกเฉลย
        </button>
        <button
          onClick={() => onTabChange('performance')}
          className={`flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-5 py-3 rounded-xl transition-all ${
            activeTab === 'performance'
              ? 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-md'
              : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          📊 อัพโหลดคะแนนสอบ
        </button>
      </div>
    </div>
  );
}
