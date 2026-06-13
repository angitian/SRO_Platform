"use client";

import { AlertTriangle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

interface DataAsymmetryBannerProps {
  classroom: string;
  academicYear: string;
  onUploadClick: () => void;
}

export function DataAsymmetryBanner({ classroom, academicYear, onUploadClick }: DataAsymmetryBannerProps) {
  return (
    <div className="bg-orange-50 border border-orange-200 rounded-lg p-4 mb-4 animate-pulse">
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-orange-600 mt-0.5" />
        <div className="flex-1">
          <h4 className="font-medium text-orange-800">
            ตรวจพบข้อมูลไม่ซิงค์
          </h4>
          <p className="text-sm text-orange-700 mt-1">
            ห้อง {classroom} ปีการศึกษา {academicYear}: 
            ครูกำลังใช้เครื่องใหม่ หรือเครื่องโดนล้าง Cache
            ชื่อนักเรียนจริงหายไปจากเครื่องนี้ แต่คะแนนสอนยังคงอยู่บนคลาวด์
          </p>
          <Button 
            variant="outline" 
            size="sm" 
            className="mt-2 border-orange-300 text-orange-700 hover:bg-orange-100"
            onClick={onUploadClick}
          >
            <RefreshCw className="h-4 w-4 mr-2" />
            อัปโหลดไฟล์รายชื่อเพื่อกู้คืนชื่อจริงนักเรียน
          </Button>
        </div>
      </div>
    </div>
  );
}
