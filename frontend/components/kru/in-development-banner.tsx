"use client";

import { AlertTriangle, Info } from "lucide-react";

interface InDevelopmentBannerProps {
  title?: string;
  message?: string;
}

export function InDevelopmentBanner({
  title = "ประกาศแจ้งสถานะระบบ (Development Preview)",
  message = "หน้านี้อยู่ในช่วงระหว่างการเชื่อมโยงระบบประมวลผล (Development Preview) ท่านสามารถเข้าชมโครงสร้างหน้าจอได้ แต่ฟังก์ชันการบันทึกและประมวลผลจริงจะเปิดใช้งานในเวอร์ชันถัดไป",
}: InDevelopmentBannerProps) {
  return (
    <div className="mb-6 bg-amber-500/10 border border-amber-500/30 text-amber-900 dark:text-amber-200 rounded-2xl p-4 flex items-start gap-3.5 shadow-sm backdrop-blur-xs">
      <div className="w-9 h-9 rounded-xl bg-amber-500/20 flex items-center justify-center text-amber-600 dark:text-amber-400 shrink-0 mt-0.5">
        <AlertTriangle className="w-5 h-5" />
      </div>
      <div className="flex-1 text-sm">
        <div className="flex items-center gap-2 mb-1">
          <span className="font-bold text-amber-800 dark:text-amber-300 flex items-center gap-1.5">
            <span>🚧</span>
            {title}
          </span>
          <span className="text-[10px] uppercase tracking-wider font-semibold bg-amber-500/20 text-amber-800 dark:text-amber-300 border border-amber-500/30 px-2 py-0.5 rounded-full">
            In Development
          </span>
        </div>
        <p className="text-amber-700/90 dark:text-amber-300/90 leading-relaxed text-xs sm:text-sm">
          {message}
        </p>
      </div>
    </div>
  );
}
