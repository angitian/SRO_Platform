"use client";

import { useState, useCallback, useRef } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ZeroKnowledgeModal } from "./zero-knowledge-modal";
import { DataAsymmetryBanner } from "./data-asymmetry-banner";
import { SmartMapping } from "./smart-mapping";
import { generateMasterToken, generateCompositeToken } from "@/lib/token-generator";
import { saveMappings, StudentMapping } from "@/lib/lookup-matrix";
import { performSmartMapping, MappingResult } from "@/lib/smart-mapping";
import { detectDataAsymmetry } from "@/lib/data-asymmetry-detector";
import { apiFetch } from "@/lib/api/client";
import { Upload, FileSpreadsheet, AlertCircle } from "lucide-react";

interface StudentUploadProps {
  classroom: string;
  academicYear: string;
  gradeLevel: number;
  subjectCode: string;
  onUploadComplete?: () => void;
}

interface ParsedStudent {
  studentId: string;
  nationalId: string;
  realName: string;
}

export function StudentUpload({ classroom, academicYear, gradeLevel, subjectCode, onUploadComplete }: StudentUploadProps) {
  const [showConsent, setShowConsent] = useState(false);
  const [showAsymmetryBanner, setShowAsymmetryBanner] = useState(false);
  const [showSmartMapping, setShowSmartMapping] = useState(false);
  const [mappingResult, setMappingResult] = useState<MappingResult | null>(null);
  const [localMappings, setLocalMappings] = useState<StudentMapping[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [parsedStudents, setParsedStudents] = useState<ParsedStudent[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isFirstUpload, setIsFirstUpload] = useState(true);

  const checkDataAsymmetry = useCallback(async () => {
    const result = await detectDataAsymmetry(
      classroom,
      academicYear,
      async () => {
        try {
          const res = await apiFetch<{ data: Array<{ composite_token: string }> }>(
            `/student-performances/stats?classroom_token=${encodeURIComponent(classroom)}&academic_year=${encodeURIComponent(academicYear)}&subject_code=${encodeURIComponent(subjectCode)}`
          );
          return res.data.length;
        } catch {
          return 0;
        }
      }
    );
    setShowAsymmetryBanner(result.hasAsymmetry);
  }, [classroom, academicYear, subjectCode]);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
    }
  };

  const parseCSV = (content: string): ParsedStudent[] => {
    const lines = content.split('\n').filter(line => line.trim());
    const students: ParsedStudent[] = [];
    
    // Skip header if exists
    const startIndex = lines[0]?.includes('student_id') || lines[0]?.includes('รหัส') ? 1 : 0;
    
    for (let i = startIndex; i < lines.length; i++) {
      const parts = lines[i]?.split(',');
      if (parts && parts.length >= 3) {
        const studentId = parts[0]?.trim();
        const nationalId = parts[1]?.trim();
        const realName = parts[2]?.trim();
        if (studentId && nationalId && realName) {
          students.push({ studentId, nationalId, realName });
        }
      }
    }
    
    return students;
  };

  const handleUpload = async () => {
    const fileToUse = file ?? fileInputRef.current?.files?.[0] ?? null;
    if (!fileToUse) return;
    if (file !== fileToUse) setFile(fileToUse);

    if (isFirstUpload) {
      setShowConsent(true);
      return;
    }

    await processUpload();
  };

  const processUpload = async () => {
    if (!file) return;

    const content = await file.text();
    const students = parseCSV(content);
    setParsedStudents(students);

    // Generate tokens and create mappings
    const mappings: StudentMapping[] = students.map(student => {
      const masterToken = generateMasterToken(student.studentId, student.nationalId);
      const compositeToken = generateCompositeToken(
        masterToken,
        gradeLevel,
        classroom,
        academicYear,
        subjectCode
      );

      return {
        compositeToken,
        realName: student.realName,
        masterToken,
        gradeLevel,
        classroom,
        academicYear,
        subjectCode,
        timestamp: Date.now()
      };
    });

    setLocalMappings(mappings);

    // Fetch cloud data via API
    let cloudTokens: string[] = [];
    const cloudData = new Map<string, { avgScore: number; avgPercentage: number; count: number; gradeLevel: number; subjectCode: string }>();

    try {
      const res = await apiFetch<{
        data: Array<{
          composite_token: string;
          avg_score: number | null;
          avg_percentage: number | null;
          count: number;
          grade_level: number | null;
          subject_code: string | null;
        }>;
      }>(
        `/student-performances/stats?classroom_token=${encodeURIComponent(classroom)}&academic_year=${encodeURIComponent(academicYear)}&subject_code=${encodeURIComponent(subjectCode)}`
      );
      cloudTokens = res.data.map((row) => row.composite_token);
      for (const row of res.data) {
        cloudData.set(row.composite_token, {
          avgScore: row.avg_score ?? 0,
          avgPercentage: row.avg_percentage ?? 0,
          count: row.count,
          gradeLevel: row.grade_level ?? 0,
          subjectCode: row.subject_code ?? "",
        });
      }
    } catch {
      // API error: proceed with empty cloud data
    }

    if (cloudTokens.length > 0) {
      const result = await performSmartMapping(mappings, cloudTokens, cloudData);
      setMappingResult(result);
      setShowSmartMapping(true);
    } else {
      // No cloud data, save directly
      await saveMappings(mappings);
      onUploadComplete?.();
    }

    setIsFirstUpload(false);
  };

  const handleConsentConfirm = async () => {
    setShowConsent(false);
    setIsFirstUpload(false);
    await processUpload();
  };

  const handleConsentCancel = () => {
    setShowConsent(false);
  };

  return (
    <div className="space-y-4">
      {showAsymmetryBanner && (
        <DataAsymmetryBanner
          classroom={classroom}
          academicYear={academicYear}
          onUploadClick={() => checkDataAsymmetry()}
        />
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileSpreadsheet className="h-5 w-5" />
            อัปโหลดรายชื่อนักเรียน
          </CardTitle>
          <CardDescription>
            อัปโหลดไฟล์ CSV รายชื่อนักเรียน (รูปแบบ: รหัสนักเรียน,เลขบัตรประชาชน,ชื่อ-นามสกุล)
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <Input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileSelect}
              data-testid="student-file-input"
              className="flex-1"
            />
            <Button
              onClick={handleUpload}
              disabled={!file && !fileInputRef.current?.files?.length}
              data-testid="upload-submit-btn"
              className="flex items-center gap-2"
            >
              <Upload className="h-4 w-4" />
              อัปโหลด
            </Button>
          </div>

          {parsedStudents.length > 0 && (
            <div className="bg-muted p-3 rounded-lg">
              <p className="text-sm font-medium">
                พบนักเรียน {parsedStudents.length} คน
              </p>
              <p className="text-xs text-muted-foreground">
                ระบบจะสร้างรหัสอนิรนามและบันทึกลงเครื่องนี้
              </p>
            </div>
          )}

          <div className="flex items-start gap-2 text-sm text-orange-600 bg-orange-50 p-3 rounded-lg">
            <AlertCircle className="h-4 w-4 mt-0.5" />
            <p>
              คำเตือน: ชื่อนักเรียนจริงจะถูกเข้ารหัสและเก็บไว้ในเครื่องนี้เท่านั้น
              หากสลับเครื่องหรือล้าง Cache ต้องอัปโหลดไฟล์นี้อีกครั้ง
            </p>
          </div>
        </CardContent>
      </Card>

      {showConsent && (
        <ZeroKnowledgeModal
          open={showConsent}
          onConfirm={handleConsentConfirm}
          onCancel={handleConsentCancel}
        />
      )}

      {showSmartMapping && mappingResult && (
        <SmartMapping
          mappingResult={mappingResult}
          localMappings={localMappings}
          onComplete={() => {
            setShowSmartMapping(false);
            onUploadComplete?.();
          }}
        />
      )}
    </div>
  );
}
