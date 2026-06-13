"use client";

import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { SuggestionTable } from "./suggestion-table";
import { ManualMappingGate } from "./manual-mapping-gate";
import { MappingResult } from "@/lib/smart-mapping";
import { StudentMapping, saveMappings } from "@/lib/lookup-matrix";
import { UserPlus, Save } from "lucide-react";

interface SmartMappingProps {
  mappingResult: MappingResult;
  localMappings: StudentMapping[];
  onComplete: () => void;
}

export function SmartMapping({ mappingResult, localMappings, onComplete }: SmartMappingProps) {
  const [saved, setSaved] = useState(false);

  const handleConfirmAll = async () => {
    // Save all matched students to IndexedDB
    const matchedMappings = mappingResult.matched.map(m => {
      const localMapping = localMappings.find(lm => lm.compositeToken === m.compositeToken);
      return localMapping!;
    }).filter(Boolean);
    
    await saveMappings(matchedMappings);
    setSaved(true);
  };

  const handleMapMissing = async (compositeToken: string, realName: string) => {
    // Create mapping for missing student
    const mapping: StudentMapping = {
      compositeToken,
      realName,
      masterToken: compositeToken.split('-').slice(0, 2).join('-'),
      gradeLevel: 0,
      classroom: '',
      academicYear: '',
      subjectCode: '',
      timestamp: Date.now()
    };
    await saveMappings([mapping]);
  };

  const hasNewStudents = mappingResult.newInLocal.length > 0;
  const hasMissingStudents = mappingResult.missingInLocal.length > 0;

  return (
    <div className="space-y-4">
      {mappingResult.matched.length > 0 && (
        <SuggestionTable
          matchedStudents={mappingResult.matched}
          onConfirmAll={handleConfirmAll}
          onConfirmSingle={(token) => {
            const mapping = localMappings.find(lm => lm.compositeToken === token);
            if (mapping) saveMappings([mapping]);
          }}
        />
      )}

      {hasNewStudents && (
        <Card className="border-blue-200">
          <CardHeader className="pb-2">
            <CardTitle className="text-base flex items-center gap-2 text-blue-700">
              <UserPlus className="h-5 w-5" />
              นักเรียนใหม่ในไฟล์ ({mappingResult.newInLocal.length} คน)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-blue-600">
              เด็กใหม่ในไฟล์แต่ไม่มีคะแนนบนคลาวด์ - ระบบจะเจน Token ใหม่เตรียมไว้
              สถานะ: รอการบันทึกคะแนนสอบครั้งแรก
            </p>
            <Button 
              size="sm" 
              variant="outline"
              className="mt-2"
              onClick={async () => {
                const newMappings = mappingResult.newInLocal.map(nl => {
                  const localMapping = localMappings.find(lm => lm.compositeToken === nl.compositeToken);
                  return localMapping!;
                }).filter(Boolean);
                await saveMappings(newMappings);
              }}
            >
              <Save className="h-4 w-4 mr-2" />
              บันทึกชื่อลงเครื่อง
            </Button>
          </CardContent>
        </Card>
      )}

      {hasMissingStudents && (
        <ManualMappingGate
          missingStudents={mappingResult.missingInLocal}
          localMappings={localMappings}
          onMap={handleMapMissing}
        />
      )}

      {saved && (
        <div className="flex justify-end">
          <Button onClick={onComplete}>
            เสร็จสิ้น
          </Button>
        </div>
      )}
    </div>
  );
}
