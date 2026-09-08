"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { useSearchParams } from "next/navigation";
import { FileText, Save, AlertTriangle } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { getDisplayName } from "@/lib/pdpa-utils";
import { useAuthStore } from "@/lib/store/auth-store";
import { getEffectiveTeacherId, resolveTeacherProfile, getCachedTeacherId } from "@/lib/teacher-utils";
import { SrcBadge, RiskBadge } from "../shared";
import { AiStudentList, Student } from "../sub/ai-student-list";
import { AiNarrative } from "../sub/ai-narrative";
import { AiBloomStrengths, BloomBreakdown } from "../sub/ai-bloom-strengths";

const EMPTY_BLOOM: BloomBreakdown = {
  cognitive: {}, psychomotor: {}, affective: {},
};

// ── Main Component ─────────────────────────────────────────────────────────
export function TabAiSroReport({ courseId = "" }: { courseId?: string }) {
  const searchParams = useSearchParams();
  const studentParam = searchParams.get("student");
  const user = useAuthStore((s) => s.user);
  // P16-audit (W1.4): resolve authoritative Teacher.id via API if cache empty.
  const [teacherId, setTeacherId] = useState<string>(() => getEffectiveTeacherId(user));
  useEffect(() => {
    if (teacherId) return;
    let cancelled = false;
    async function loadTeacher() {
      const cached = getCachedTeacherId();
      if (cached) { if (!cancelled) setTeacherId(cached); return; }
      const id = await resolveTeacherProfile();
      if (!cancelled) setTeacherId(id);
    }
    loadTeacher();
    return () => { cancelled = true; };
  }, [teacherId]);

  const [studentsList, setStudentsList] = useState<Student[]>([]);
  const [selectedStudent, setSelectedStudent] = useState(studentParam || "");
  const [narrativeText, setNarrativeText] = useState("");
  const [narrativeEditable, setNarrativeEditable] = useState(false);
  const [teacherNote, setTeacherNote] = useState("");
  const [aiPlaceholder, setAiPlaceholder] = useState(false);
  const [saved, setSaved] = useState(false);
  const [bloomDomain, setBloomDomain] = useState<"cognitive" | "psychomotor" | "affective">("cognitive");
  const [bloomBreakdown, setBloomBreakdown] = useState<BloomBreakdown>(EMPTY_BLOOM);
  const [strengths, setStrengths] = useState<string[]>([]);
  const [weaknesses, setWeaknesses] = useState<string[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [nextSteps, setNextSteps] = useState<string[]>([]);
  const [failedObjective, setFailedObjective] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  // P16-audit (C3.10): surface student-list and AI narrative failures.
  const [dataError, setDataError] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setDataError(null);
      try {
        const res = await kruApi.getStudentPerformances(undefined, { academicContextId: courseId || undefined });
        const items = (res as any)?.data?.items || [];
        if (!cancelled) {
          const mappedStudents: Student[] = items.map((p: any) => {
            const pct = p.percentage ?? 0;
            let riskLevel: Student["riskLevel"] = "normal";
            if (pct < 50) riskLevel = "risk";
            else if (pct < 70) riskLevel = "watch";
            const perfLabel = pct >= 80 ? "ดีเยี่ยม" : pct >= 60 ? "ดี" : pct >= 50 ? "ต้องพัฒนา" : "ไม่ผ่านเกณฑ์";
            // BUG-AI-001 FIX: Use decrypted Thai display name when available,
            // falling back to anonymized ID only when no real name is present.
            const realName = p.decrypted_name || p.real_name || p.display_name;
            const displayName = realName
              ? getDisplayName(p.student_id || "UNKNOWN", realName, teacherId)
              : (p.student_id || "UNKNOWN");
            return {
              id: p.student_id || "UNKNOWN",
              label: `${displayName} (${Math.round(p.percentage || 0)}% · ${perfLabel})`,
              score: Math.round(p.percentage || 0),
              riskLevel,
            };
          });
          setStudentsList(mappedStudents);
          if (mappedStudents.length > 0 && !selectedStudent) {
            setSelectedStudent(mappedStudents[0]?.id || "");
          }
          const firstWithData = items.find((p: any) => (p.strengths?.length || p.weaknesses?.length));
          if (firstWithData) {
            setStrengths(firstWithData.strengths || []);
            setWeaknesses(firstWithData.weaknesses || []);
            setSuggestions(firstWithData.improvement_suggestions || []);
            setNextSteps(firstWithData.next_steps || []);
          }
        }
      } catch (err: any) {
        if (!cancelled) {
          setStudentsList([]);
          setDataError(err?.response?.data?.detail || err?.message || "โหลดรายชื่อนักเรียนไม่สำเร็จ");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [courseId]);

  const handleRunAI = async () => {
    if (!selectedStudent) return;
    setAiPlaceholder(true);
    setAiError(null);
    try {
      // P16-audit (W2.6): send classroom_id alongside academic_context_id
      // so the backend can match when courseId is a classroom.id (created via
      // /plugins/kru/students flow) rather than an academic_context.id.
      const response = await kruApi.generateAINarrative({
        composite_token: courseId || selectedStudent,
        student_id: selectedStudent,
        academic_context_id: courseId || undefined,
        classroom_id: courseId || undefined,
      });
      if (response?.narrative_text) {
        setNarrativeText(response.narrative_text);
      }
    } catch (err: any) {
      console.error("AI narrative generation failed:", err);
      setAiError(err?.response?.data?.detail || err?.message || "สร้าง AI narrative ไม่สำเร็จ");
    } finally {
      setAiPlaceholder(false);
    }
  };

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <div className="space-y-5">
      {/* P16-audit (C3.10): surface data/AI load failures. */}
      {dataError && (
        <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">โหลดข้อมูลไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{dataError}</p>
          </div>
        </div>
      )}
      {aiError && (
        <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 px-4 py-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div className="flex-1 text-sm text-amber-800 dark:text-amber-300">
            <p className="font-medium">สร้าง AI narrative ไม่สำเร็จ</p>
            <p className="text-xs mt-0.5">{aiError}</p>
          </div>
        </div>
      )}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <AiStudentList
          students={studentsList}
          selectedStudent={selectedStudent}
          onSelect={setSelectedStudent}
          loading={loading}
        />

        <div className="lg:col-span-8 space-y-5">
          {/* Header */}
          <div className="bg-gradient-to-r from-purple-50/70 to-indigo-55/70 dark:from-purple-950/30 dark:to-indigo-950/30 border border-purple-200/80 dark:border-purple-800 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <p className="text-lg font-bold text-indigo-700 dark:text-indigo-400">{selectedStudent || "กำลังโหลด..."} — ฟอร์มวินิจฉัยรายบุคคล</p>
                <p className="text-sm text-muted-foreground mt-1">เลือกนักเรียนเพื่อดูรายละเอียดการวิเคราะห์</p>
              </div>
              {selectedStudent && (
                <RiskBadge level={studentsList.find((s) => s.id === selectedStudent)?.riskLevel || "normal"} />
              )}
            </div>
          </div>

          <AiNarrative
            narrativeText={narrativeText}
            narrativeEditable={narrativeEditable}
            onTextChange={setNarrativeText}
            onToggleEdit={() => setNarrativeEditable(!narrativeEditable)}
            onRunAI={handleRunAI}
          />

          <AiBloomStrengths
            bloomBreakdown={bloomBreakdown}
            bloomDomain={bloomDomain}
            onDomainChange={setBloomDomain}
            strengths={strengths}
            weaknesses={weaknesses}
            suggestions={suggestions}
            nextSteps={nextSteps}
            failedObjective={failedObjective}
          />

          {/* Special Needs & Accommodations */}
          <div className="bg-purple-50/40 dark:bg-purple-950/20 border border-purple-100/80 dark:border-purple-800/60 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-foreground">♿ Special Needs & Accommodations</p>
              <SrcBadge type="db" />
            </div>
            <div className="bg-purple-100/30 dark:bg-purple-900/20 border border-purple-200/60 dark:border-purple-700/50 rounded-xl p-4">
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <p className="text-xs text-muted-foreground">Special Needs</p>
                  <p className="font-bold text-foreground">{studentsList.find((s) => s.id === selectedStudent)?.specialNeeds || "none"}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Accommodations</p>
                  <p className="font-bold text-foreground">{studentsList.find((s) => s.id === selectedStudent)?.specialNeeds ? "มีแผนรองรับพิเศษ" : "ไม่มีข้อมูล"}</p>
                </div>
              </div>
            </div>
          </div>

          {/* กลุ่มซ่อมเสริม */}
          <div className="bg-purple-50/40 dark:bg-purple-950/20 border border-purple-100/80 dark:border-purple-800/60 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-foreground">👥 กลุ่มซ่อมเสริม (same Analyze deficit)</p>
              <SrcBadge type="db" />
            </div>
            <div className="flex flex-wrap gap-2">
              <span className="text-xs text-purple-700 dark:text-purple-400 italic">รอข้อมูลจาก API กลุ่มซ่อมเสริม</span>
            </div>
          </div>

          {/* Teacher's Note */}
          <div className="bg-purple-50/40 dark:bg-purple-950/20 border border-purple-100/80 dark:border-purple-800/60 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-foreground">✍️ Teacher's Note</p>
              <SrcBadge type="edit" />
            </div>
            <textarea
              value={teacherNote}
              onChange={(e) => setTeacherNote(e.target.value)}
              placeholder="เขียนบันทึกสำหรับนักเรียนคนนี้..."
              rows={3}
              className="w-full border border-input bg-background text-foreground rounded-xl p-4 text-sm resize-none outline-none focus:ring-2 focus:ring-purple-300"
            />
          </div>

          {/* AI Placeholder Toast */}
          {aiPlaceholder && (
            <div className="fixed bottom-6 right-6 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 rounded-xl p-4 shadow-lg z-50 max-w-sm">
              <p className="text-sm font-semibold text-amber-800 dark:text-amber-400">⏳ กำลังประมวลผล AI...</p>
              <p className="text-xs text-amber-600 dark:text-amber-400 mt-1">กรุณารอสักครู่ ระบบกำลังวิเคราะห์ข้อมูลและสร้างรายงาน</p>
            </div>
          )}

          {/* Export row */}
          <div className="flex items-center gap-3 pt-3 border-t flex-wrap">
            <button
              onClick={handleSave}
              className={cn(
                "flex items-center gap-2 text-sm font-bold px-4 py-2.5 rounded-xl transition-all",
                saved ? "bg-green-600 text-white" : "bg-green-600 hover:bg-green-700 text-white"
              )}
            >
              <Save className="w-4 h-4" />
              {saved ? "✓ บันทึกแล้ว" : "💾 บันทึก"}
            </button>
            <button
              onClick={() => window.print()}
              className="flex items-center gap-2 text-sm font-bold px-4 py-2.5 rounded-xl bg-muted hover:bg-muted/80 text-foreground transition-all"
            >
              <FileText className="w-4 h-4" /> 📄 Export PDF
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
