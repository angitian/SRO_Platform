"use client";

import { useState, useEffect, useCallback, useRef } from "react";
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
import { Upload, FileSpreadsheet, AlertCircle, AlertTriangle, Shield } from "lucide-react";
import { hasTeacherEncryptionKey } from "@/lib/keyStorage";
import { keyring } from "@/lib/keyring";
import { importAesKey, aesGcmEncrypt } from "@/lib/encryption";
import { kruApi } from "@/lib/kru-api";

interface StudentUploadProps {
  classroom: string;
  classroomToken: string;
  academicYear: string;
  gradeLevel: number;
  subjectCode: string;
  onUploadComplete?: () => void;
  teacherId?: string;
}

interface ParsedStudent {
  studentId: string;
  nationalId: string;
  realName: string;
}

export function StudentUpload({ classroom, classroomToken, academicYear, gradeLevel, subjectCode, onUploadComplete, teacherId }: StudentUploadProps) {
  const [hasKey, setHasKey] = useState(false);
  useEffect(() => { setHasKey(hasTeacherEncryptionKey()); }, []);

  const [showConsent, setShowConsent] = useState(false);
  const [showAsymmetryBanner, setShowAsymmetryBanner] = useState(false);
  const [showSmartMapping, setShowSmartMapping] = useState(false);
  const [mappingResult, setMappingResult] = useState<MappingResult | null>(null);
  const [localMappings, setLocalMappings] = useState<StudentMapping[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [parsedStudents, setParsedStudents] = useState<ParsedStudent[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isFirstUpload, setIsFirstUpload] = useState(true);
  // Backend upload status — surfaced in the UI instead of being swallowed.
  // null = idle, "ok" = uploaded, "error" = failed, "no-key" = key missing.
  const [uploadStatus, setUploadStatus] = useState<null | "ok" | "error" | "no-key">(null);
  const [uploadMessage, setUploadMessage] = useState<string>("");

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
        // Handle format: classroom,student_id,national_id,full_name (skip first column)
        // or format: student_id,national_id,full_name
        let studentId, nationalId, realName;
        
        if (parts.length >= 4 && parts[0]?.includes('/')) {
          // Format with classroom column
          studentId = parts[1]?.trim();
          nationalId = parts[2]?.trim();
          realName = parts[3]?.trim();
        } else {
          // Format without classroom column
          studentId = parts[0]?.trim();
          nationalId = parts[1]?.trim();
          realName = parts[2]?.trim();
        }
        
        if (studentId && nationalId && realName) {
          students.push({ studentId, nationalId, realName });
        }
      }
    }
    
    return students;
  };

  const handleUpload = async () => {
    if (!hasKey) return;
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

    // Reset previous status before a new attempt.
    setUploadStatus(null);
    setUploadMessage("");

    // Encrypt and send to backend if teacherId is available.
    // We rely on keyring.getLatestKey() which now falls back across keyrings,
    // so a key stored under Teacher.id is still found when the workspace only
    // knows the User.id. If no key is available we surface that explicitly
    // instead of silently skipping the backend upload (the original bug).
    const latestKey = teacherId ? keyring.getLatestKey(teacherId) : null;
    if (!latestKey) {
      setUploadStatus("no-key");
      setUploadMessage(
        "ไม่พบ Teacher Key ในเครื่องนี้ — ระบบบันทึก mapping ในเครื่องเท่านั้น " +
        "แต่ยังไม่ส่งชื่อเข้ารหัสไปยังเซิร์ฟเวอร์ กรุณาสร้าง/นำเข้ากุญแจที่หน้าจัดการ Key แล้วอัปโหลดใหม่"
      );
    } else {
      try {
        const cryptoKey = await importAesKey(latestKey.key);

        const bulkItems = await Promise.all(students.map(async student => {
          const masterToken = generateMasterToken(student.studentId, student.nationalId);
          const compositeToken = generateCompositeToken(
            masterToken,
            gradeLevel,
            classroom,
            academicYear,
            subjectCode
          );

          return {
            anonymized_id: compositeToken,
            encrypted_name: await aesGcmEncrypt(student.realName, cryptoKey),
            encrypted_student_id: await aesGcmEncrypt(student.studentId, cryptoKey),
            classroom_id: classroomToken,
            encryption_key_version: latestKey.version,
          };
        }));

        await kruApi.bulkCreateStudents({ items: bulkItems });
        console.log(`Successfully uploaded ${bulkItems.length} students to backend`);
        setUploadStatus("ok");
        setUploadMessage(`ส่งรายชื่อเข้ารหัส ${bulkItems.length} คน ไปยังเซิร์ฟเวอร์สำเร็จ`);
      } catch (err) {
        console.error("Failed to upload students to backend:", err);
        setUploadStatus("error");
        setUploadMessage(
          "ส่งรายชื่อเข้ารหัสไปยังเซิร์ฟเวอร์ไม่สำเร็จ — ระบบยังบันทึก mapping ในเครื่องนี้ไว้ " +
          (err instanceof Error ? ` (${err.message})` : "")
        );
        // Continue with local mapping even if backend upload fails.
      }
    }

    // Generate tokens and create mappings for local storage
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
      {!hasKey && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3">
          <div className="flex items-center gap-3">
            <Shield className="w-5 h-5 text-amber-600 shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-amber-800">
                ต้องสร้าง Teacher Key ก่อนจึงจะอัปโหลดรายชื่อนักเรียนได้
              </p>
              <p className="text-xs text-amber-700 mt-0.5">
                ข้อมูลชื่อนักเรียนต้องถูกเข้ารหัสก่อนบันทึก
              </p>
            </div>
            <a
              href="/admin/key-management"
              target="_blank"
              rel="noopener noreferrer"
              className="shrink-0 text-xs font-semibold text-amber-700 hover:text-amber-900 underline underline-offset-2"
            >
              ไปสร้าง Key →
            </a>
          </div>
        </div>
      )}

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
              disabled={!hasKey || (!file && !fileInputRef.current?.files?.length)}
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

          {uploadStatus === "ok" && (
            <div className="flex items-start gap-2 text-sm text-emerald-700 bg-emerald-50 p-3 rounded-lg">
              <Shield className="h-4 w-4 mt-0.5 shrink-0" />
              <p>{uploadMessage}</p>
            </div>
          )}
          {uploadStatus === "error" && (
            <div className="flex items-start gap-2 text-sm text-red-700 bg-red-50 p-3 rounded-lg">
              <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
              <p>{uploadMessage}</p>
            </div>
          )}
          {uploadStatus === "no-key" && (
            <div className="flex items-start gap-2 text-sm text-amber-800 bg-amber-50 p-3 rounded-lg">
              <AlertCircle className="h-4 w-4 mt-0.5 shrink-0" />
              <div className="flex-1">
                <p>{uploadMessage}</p>
                <a
                  href="/admin/key-management"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs font-semibold text-amber-700 hover:text-amber-900 underline underline-offset-2 mt-1 inline-block"
                >
                  ไปจัดการ Key →
                </a>
              </div>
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
