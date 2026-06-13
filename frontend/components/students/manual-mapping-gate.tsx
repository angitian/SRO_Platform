"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { AlertCircle, User } from "lucide-react";
import { MissingStudent } from "@/lib/smart-mapping";
import { StudentMapping } from "@/lib/lookup-matrix";

interface ManualMappingGateProps {
  missingStudents: MissingStudent[];
  localMappings: StudentMapping[];
  onMap: (compositeToken: string, realName: string) => void;
}

export function ManualMappingGate({ missingStudents, localMappings, onMap }: ManualMappingGateProps) {
  const [selectedNames, setSelectedNames] = useState<Record<string, string>>({});

  if (missingStudents.length === 0) {
    return null;
  }

  return (
    <Card className="border-red-200">
      <CardHeader className="pb-2">
        <CardTitle className="text-base flex items-center gap-2 text-red-700">
          <AlertCircle className="h-5 w-5" />
          นักเรียนที่มีคะแนนบนคลาวด์แต่ไม่มีในไฟล์ ({missingStudents.length} คน)
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3 max-h-60 overflow-y-auto">
          {missingStudents.map((student) => (
            <div
              key={student.compositeToken}
              className="flex items-center justify-between p-3 bg-red-50 rounded-lg"
            >
              <div className="flex items-center gap-3 flex-1">
                <User className="h-4 w-4 text-red-600" />
                <div className="flex-1">
                  <p className="text-xs text-muted-foreground font-mono">
                    {student.compositeToken}
                  </p>
                  <p className="text-sm text-red-700">
                    คะแนนเฉลี่ย: {student.cloudData.avgScore} ({student.cloudData.count} รายการ)
                  </p>
                  {student.suggestedMatch && (
                    <p className="text-xs text-orange-600">
                      แนะนำ: {student.suggestedMatch}
                    </p>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <select
                  value={selectedNames[student.compositeToken] || ""}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) => {
                    setSelectedNames(prev => ({
                      ...prev,
                      [student.compositeToken]: e.target.value
                    }));
                  }}
                  className="w-40 h-9 px-2 rounded-md border border-input bg-background text-sm"
                >
                  <option value="">เลือกชื่อ...</option>
                  {localMappings.map((mapping) => (
                    <option key={mapping.compositeToken} value={mapping.realName}>
                      {mapping.realName}
                    </option>
                  ))}
                </select>
                <Button
                  size="sm"
                  disabled={!selectedNames[student.compositeToken]}
                  onClick={() => {
                    const name = selectedNames[student.compositeToken];
                    if (name) onMap(student.compositeToken, name);
                  }}
                >
                  ผูก
                </Button>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
