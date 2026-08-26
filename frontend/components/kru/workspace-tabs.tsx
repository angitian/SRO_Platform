"use client";

import { FileText, BarChart3, Upload, KeyRound, Sparkles } from "lucide-react";

interface WorkspaceTabsProps {
  activeTab: 'assessment' | 'answer_key' | 'performance' | 'upload_lesson' | 'analytics';
  onTabChange: (tab: 'assessment' | 'answer_key' | 'performance' | 'upload_lesson' | 'analytics') => void;
}

export function WorkspaceTabs({ activeTab, onTabChange }: WorkspaceTabsProps) {
  return (
    <div className="bg-card rounded-xl border border-border shadow-sm p-2 mb-4">
      {/* Horizontal scroll on mobile, flex on desktop */}
      <div
        className="flex gap-2 overflow-x-auto md:overflow-visible scrollbar-thin"
        role="tablist"
        aria-label="เครื่องมือพื้นที่ทำงาน"
      >
        <button
          onClick={() => onTabChange('upload_lesson')}
          role="tab"
          aria-selected={activeTab === 'upload_lesson'}
          className={`flex-shrink-0 md:flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-4 md:px-5 py-3 rounded-xl transition-all duration-200 hover:scale-[1.01] active:scale-[0.99] whitespace-nowrap ${
            activeTab === 'upload_lesson'
              ? 'bg-purple-600 hover:bg-purple-700 text-white shadow-md'
              : 'bg-muted hover:bg-accent text-muted-foreground hover:text-foreground'
          }`}
        >
          <Upload className="w-4 h-4" />
          📋 อัพโหลดแผนการสอน
        </button>
        <button
          onClick={() => onTabChange('assessment')}
          role="tab"
          aria-selected={activeTab === 'assessment'}
          className={`flex-shrink-0 md:flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-4 md:px-5 py-3 rounded-xl transition-all duration-200 hover:scale-[1.01] active:scale-[0.99] whitespace-nowrap ${
            activeTab === 'assessment'
              ? 'bg-blue-600 hover:bg-blue-700 text-white shadow-md'
              : 'bg-muted hover:bg-accent text-muted-foreground hover:text-foreground'
          }`}
        >
          <FileText className="w-4 h-4" />
          📝 อัพโหลดข้อสอบ
        </button>
        <button
          onClick={() => onTabChange('answer_key')}
          role="tab"
          aria-selected={activeTab === 'answer_key'}
          className={`flex-shrink-0 md:flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-4 md:px-5 py-3 rounded-xl transition-all duration-200 hover:scale-[1.01] active:scale-[0.99] whitespace-nowrap ${
            activeTab === 'answer_key'
              ? 'bg-amber-600 hover:bg-amber-700 text-white shadow-md'
              : 'bg-muted hover:bg-accent text-muted-foreground hover:text-foreground'
          }`}
        >
          <KeyRound className="w-4 h-4" />
          🔑 บันทึกเฉลย
        </button>
        <button
          onClick={() => onTabChange('performance')}
          role="tab"
          aria-selected={activeTab === 'performance'}
          className={`flex-shrink-0 md:flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-4 md:px-5 py-3 rounded-xl transition-all duration-200 hover:scale-[1.01] active:scale-[0.99] whitespace-nowrap ${
            activeTab === 'performance'
              ? 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-md'
              : 'bg-muted hover:bg-accent text-muted-foreground hover:text-foreground'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          📊 อัพโหลดคะแนนสอบ
        </button>
        <button
          onClick={() => onTabChange('analytics')}
          role="tab"
          aria-selected={activeTab === 'analytics'}
          className={`flex-shrink-0 md:flex-1 flex items-center justify-center gap-2 text-sm font-semibold px-4 md:px-5 py-3 rounded-xl transition-all duration-200 hover:scale-[1.01] active:scale-[0.99] whitespace-nowrap ${
            activeTab === 'analytics'
              ? 'bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white shadow-md'
              : 'bg-muted hover:bg-accent text-muted-foreground hover:text-foreground'
          }`}
        >
          <Sparkles className="w-4 h-4" />
          ✨ วิเคราะห์สรุปผลรายเทอม
        </button>
      </div>
    </div>
  );
}
