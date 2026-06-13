"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CheckCircle, User } from "lucide-react";
import { MatchedStudent } from "@/lib/smart-mapping";

interface SuggestionTableProps {
  matchedStudents: MatchedStudent[];
  onConfirmAll: () => void;
  onConfirmSingle: (compositeToken: string) => void;
}

export function SuggestionTable({ matchedStudents, onConfirmAll, onConfirmSingle }: SuggestionTableProps) {
  if (matchedStudents.length === 0) {
    return null;
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-base flex items-center justify-between">
          <span className="flex items-center gap-2">
            <CheckCircle className="h-5 w-5 text-green-500" />
            นักเรียนที่ตรงกับข้อมูลบนคลาวด์ ({matchedStudents.length} คน)
          </span>
          <Button size="sm" onClick={onConfirmAll}>
            ยืนยันทั้งหมด
          </Button>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-2 max-h-60 overflow-y-auto">
          {matchedStudents.map((student) => (
            <div
              key={student.compositeToken}
              className="flex items-center justify-between p-3 bg-green-50 rounded-lg border border-green-200"
            >
              <div className="flex items-center gap-3">
                <User className="h-4 w-4 text-green-600" />
                <div>
                  <p className="font-medium text-sm">{student.realName}</p>
                  <p className="text-xs text-muted-foreground font-mono">
                    {student.compositeToken}
                  </p>
                </div>
              </div>
              <div className="text-right text-sm">
                <p className="text-green-700">
                  คะแนนเฉลี่ย: {student.cloudData.avgScore}
                </p>
                <p className="text-xs text-muted-foreground">
                  {student.cloudData.count} รายการ
                </p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
