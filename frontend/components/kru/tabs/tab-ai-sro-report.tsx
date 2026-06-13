"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { useRouter, useSearchParams } from "next/navigation";
import { FileText, Save, RefreshCw } from "lucide-react";
import { FilterContext } from "../analytics-dashboard";
import { kruApi } from "@/lib/kru-api";

// ── Types ──────────────────────────────────────────────────────────────────
interface Student {
  id: string;
  label: string;
  score: number;
  riskLevel: "normal" | "watch" | "risk";
  specialNeeds?: string;
}

interface BloomBreakdown {
  cognitive: { [key: string]: number };
  psychomotor: { [key: string]: number };
  affective: { [key: string]: number };
}

const EMPTY_BLOOM: BloomBreakdown = {
  cognitive: {}, psychomotor: {}, affective: {},
};

// ── Helpers ────────────────────────────────────────────────────────────────
function SrcBadge({ type }: { type: "db" | "ai" | "edit" }) {
  const cfg = { db: "bg-blue-100 text-blue-700", ai: "bg-purple-100 text-purple-700", edit: "bg-teal-100 text-teal-700" };
  const label = { db: "🗄️ DB ทันที", ai: "🤖 AI วิเคราะห์", edit: "✍️ แก้ไขได้" };
  return <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium shrink-0", cfg[type])}>{label[type]}</span>;
}

function RiskBadge({ level }: { level: Student["riskLevel"] }) {
  if (level === "normal") return <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold">🟢 ปกติ</span>;
  if (level === "watch") return <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full text-xs font-bold">🟡 เฝ้าระวัง</span>;
  return <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full text-xs font-bold">🔴 เสี่ยงสูง</span>;
}

function cellColor(v: number) {
  if (v >= 80) return "bg-emerald-100 text-emerald-800";
  if (v >= 60) return "bg-yellow-100 text-yellow-800";
  return "bg-red-100 text-red-700";
}

function cellIcon(v: number) {
  if (v >= 80) return "🟢";
  if (v >= 60) return "🟡";
  return "🔴";
}

// ── Main Component ─────────────────────────────────────────────────────────
export function TabAiSroReport({ filter }: { filter?: FilterContext | null }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const studentParam = searchParams.get("student");

  const [studentsList, setStudentsList] = useState<Student[]>([]);
  const [selectedStudent, setSelectedStudent] = useState(studentParam || "");
  const [narrativeText, setNarrativeText] = useState("");
  const [narrativeEditable, setNarrativeEditable] = useState(false);
  const [generatingNarrative, setGeneratingNarrative] = useState(false);
  const [teacherNote, setTeacherNote] = useState("");
  const [saved, setSaved] = useState(false);
  const [bloomDomain, setBloomDomain] = useState<"cognitive" | "psychomotor" | "affective">("cognitive");
  const [bloomBreakdown, setBloomBreakdown] = useState<BloomBreakdown>(EMPTY_BLOOM);
  const [strengths, setStrengths] = useState<string[]>([]);
  const [weaknesses, setWeaknesses] = useState<string[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [nextSteps, setNextSteps] = useState<string[]>([]);
  const [failedObjective, setFailedObjective] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  // Fetch student performances from API
  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const res = await kruApi.getStudentPerformances();
        const items = (res as any)?.data?.items || [];
        const stats = (res as any)?.data?.stats || {};
        if (!cancelled) {
          const mappedStudents: Student[] = items.map((p: any) => {
            const pct = p.percentage ?? 0;
            let riskLevel: Student["riskLevel"] = "normal";
            if (pct < 50) riskLevel = "risk";
            else if (pct < 70) riskLevel = "watch";
            const perfLabel = pct >= 80 ? "ดีเยี่ยม" : pct >= 60 ? "ดี" : pct >= 50 ? "ต้องพัฒนา" : "ไม่ผ่านเกณฑ์";
            return {
              id: p.student_id || "UNKNOWN",
              label: `${p.student_id} (${Math.round(p.percentage || 0)}% · ${perfLabel})`,
              score: Math.round(p.percentage || 0),
              riskLevel,
            };
          });
          setStudentsList(mappedStudents);
          if (mappedStudents.length > 0 && !selectedStudent) {
            setSelectedStudent(mappedStudents[0]?.id || "");
          }
          // Aggregate strengths/weaknesses from first student with data
          const firstWithData = items.find((p: any) => (p.strengths?.length || p.weaknesses?.length));
          if (firstWithData) {
            setStrengths(firstWithData.strengths || []);
            setWeaknesses(firstWithData.weaknesses || []);
            setSuggestions(firstWithData.improvement_suggestions || []);
            setNextSteps(firstWithData.next_steps || []);
          }
        }
      } catch {
        if (!cancelled) {
          setStudentsList([]);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  const simulateAI = () => {
    setGeneratingNarrative(true);
    setTimeout(() => {
      setNarrativeText("[AI วิเคราะห์ — " + new Date().toLocaleTimeString("th-TH") + "]");
      setGeneratingNarrative(false);
    }, 1500);
  };

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const currentBloomData = bloomBreakdown[bloomDomain];

  return (
    <div className="space-y-5">

      {/* Split-screen Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* LEFT PANEL: รายชื่อนักเรียน */}
        <div className="lg:col-span-4">
          <div className="bg-white border rounded-2xl p-5 shadow-sm sticky top-20">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-gray-800">📋 รายชื่อนักเรียน</p>
              <SrcBadge type="db" />
            </div>
            <div className="space-y-2">
              {studentsList.map((student) => (
                <button
                  key={student.id}
                  onClick={() => setSelectedStudent(student.id)}
                  className={cn(
                    "w-full text-left p-3 rounded-xl border transition-all",
                    selectedStudent === student.id
                      ? "bg-indigo-50 border-indigo-300"
                      : "bg-white border-gray-200 hover:border-indigo-200 hover:bg-slate-50"
                  )}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-gray-800">{student.id}</span>
                    <RiskBadge level={student.riskLevel} />
                  </div>
                  <div className="flex items-center justify-between text-xs text-gray-500">
                    <span>{student.label}</span>
                    {student.specialNeeds && <span className="bg-purple-50 text-purple-700 px-1.5 py-0.5 rounded">♿</span>}
                  </div>
                </button>
              ))}
              {studentsList.length === 0 && !loading && (
                <p className="text-xs text-gray-400 text-center py-4">ยังไม่มีข้อมูลนักเรียน</p>
              )}
            </div>
          </div>
        </div>

        {/* RIGHT PANEL: ฟอร์มวินิจฉัยรายบุคคล */}
        <div className="lg:col-span-8 space-y-5">
          
          {/* Header */}
          <div className="bg-gradient-to-r from-indigo-50 to-purple-50 border border-indigo-200 rounded-2xl p-5">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <p className="text-lg font-bold text-indigo-700">{selectedStudent} — ฟอร์มวินิจฉัยรายบุคคล</p>
                <p className="text-sm text-gray-500 mt-1">classroom: ม.1/1 | attempts: 1 | learning_preferences: visual learner</p>
              </div>
              <RiskBadge level={studentsList.find((s: Student) => s.id === selectedStudent)?.riskLevel || "normal"} />
            </div>
          </div>

          {/* AI Narrative */}
          <div className="bg-white border rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
              <div>
                <p className="text-sm font-bold text-gray-800">🤖 AI Narrative (performance_analysis)</p>
                <p className="text-xs text-gray-400 mt-0.5">วิเคราะห์ผลการเรียน จุดแข็ง/ปรับปรุง/แนวโน้ม</p>
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <SrcBadge type="ai" />
                <SrcBadge type="edit" />
                <button
                  onClick={simulateAI}
                  disabled={generatingNarrative}
                  className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-xs font-bold px-3 py-2 rounded-xl flex items-center gap-1.5 transition-all"
                >
                  {generatingNarrative ? <RefreshCw className="w-3 h-3 animate-spin" /> : "▶"} สร้าง AI Narrative
                </button>
                <button
                  onClick={() => setNarrativeEditable(!narrativeEditable)}
                  className="bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-bold px-3 py-2 rounded-xl transition-all"
                >
                  ✍️ {narrativeEditable ? "ปิดแก้ไข" : "Edit"}
                </button>
              </div>
            </div>
            <textarea
              value={narrativeText}
              onChange={(e) => setNarrativeText(e.target.value)}
              readOnly={!narrativeEditable}
              rows={4}
              className={cn(
                "w-full border rounded-xl p-4 text-sm text-gray-700 resize-none outline-none transition-all mb-4",
                narrativeEditable ? "bg-white focus:ring-2 focus:ring-indigo-300 border-indigo-300" : "bg-gray-50"
              )}
            />
          </div>

          {/* Bloom Breakdown */}
          <div className="bg-white border rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
              <p className="text-sm font-bold text-gray-800">📊 Bloom Breakdown — 3 พิสัย</p>
              <SrcBadge type="db" />
            </div>
            {/* Domain Sub-tabs */}
            <div className="flex gap-1 mb-4 border-b pb-1">
              {[
                { key: "cognitive", label: "พุทธิพิสัย", icon: "🧠" },
                { key: "psychomotor", label: "ทักษะพิสัย", icon: "🖐" },
                { key: "affective", label: "จิตพิสัย", icon: "❤️" },
              ].map((d) => (
                <button
                  key={d.key}
                  onClick={() => setBloomDomain(d.key as any)}
                  className={cn(
                    "px-3 py-1.5 text-sm font-medium rounded-t-lg transition-all",
                    bloomDomain === d.key
                      ? "border-b-2 border-indigo-600 text-indigo-700 font-semibold"
                      : "text-gray-500 hover:text-gray-700"
                  )}
                >
                  {d.icon} {d.label}
                </button>
              ))}
            </div>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
              {Object.keys(currentBloomData).length === 0 ? (
                <p className="text-xs text-gray-400 col-span-full text-center py-2">ยังไม่มีข้อมูล Bloom Breakdown</p>
              ) : (
                Object.entries(currentBloomData).map(([level, value]) => (
                  <div key={level} className={cn("min-w-[100px] text-center px-2 py-2 rounded-lg text-xs font-bold cursor-default", cellColor(value as number))}>
                    {cellIcon(value as number)} {level}: {value}%
                  </div>
                ))
              )}
            </div>
          </div>

          {/* AI 4-block */}
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-green-50 border border-green-200 rounded-xl p-3">
              <p className="text-xs font-bold text-green-700 mb-2">💪 จุดแข็ง (Strengths)</p>
              <ul className="text-xs text-green-800 space-y-1">
                {strengths.map((s, i) => <li key={i}>• {s}</li>)}
              </ul>
            </div>
            <div className="bg-red-50 border border-red-200 rounded-xl p-3">
              <p className="text-xs font-bold text-red-700 mb-2">⚠️ จุดอ่อน (Weaknesses)</p>
              <ul className="text-xs text-red-800 space-y-1">
                {weaknesses.map((s, i) => <li key={i}>• {s}</li>)}
              </ul>
            </div>
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-3">
              <p className="text-xs font-bold text-blue-700 mb-2">💡 ข้อเสนอแนะ (Suggestions)</p>
              <ul className="text-xs text-blue-800 space-y-1">
                {suggestions.map((s, i) => <li key={i}>• {s}</li>)}
              </ul>
            </div>
            <div className="bg-purple-50 border border-purple-200 rounded-xl p-3">
              <p className="text-xs font-bold text-purple-700 mb-2">🚀 ขั้นตอนถัดไป (Next Steps)</p>
              <ul className="text-xs text-purple-800 space-y-1">
                {nextSteps.map((s, i) => <li key={i}>• {s}</li>)}
              </ul>
            </div>
          </div>

          {/* Failed Objective Detail */}
          <div className="bg-white border rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-gray-800">📋 Failed Objective Detail</p>
              <SrcBadge type="db" />
            </div>
            {failedObjective ? (
              <div className="bg-red-50 border border-red-200 rounded-xl p-4">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                  <div><p className="text-xs text-gray-500">LO</p><p className="font-bold text-gray-800">{failedObjective.lo}</p></div>
                  <div><p className="text-xs text-gray-500">Title</p><p className="font-bold text-gray-800">{failedObjective.title}</p></div>
                  <div><p className="text-xs text-gray-500">Type</p><p className="font-bold text-gray-800">{failedObjective.objectiveType}</p></div>
                  <div><p className="text-xs text-gray-500">Bloom</p><p className="font-bold text-gray-800">{failedObjective.bloomLevel}</p></div>
                  <div><p className="text-xs text-gray-500">Difficulty</p><p className="font-bold text-gray-800">{"⭐".repeat(failedObjective.difficulty || 0)}</p></div>
                  <div><p className="text-xs text-gray-500">Unit</p><p className="font-bold text-gray-800">{failedObjective.unit}</p></div>
                  <div><p className="text-xs text-gray-500">Exam Item</p><p className="font-bold text-gray-800">{failedObjective.examItem}</p></div>
                  <div><p className="text-xs text-gray-500">Time</p><p className="font-bold text-gray-800">{failedObjective.timeTaken} นาที</p></div>
                </div>
                <div className="mt-3 pt-3 border-t border-red-200">
                  <p className="text-xs text-gray-500">Feedback</p>
                  <p className="text-sm text-gray-700">{failedObjective.feedback}</p>
                </div>
              </div>
            ) : (
              <p className="text-xs text-gray-400 text-center py-4">ยังไม่มีข้อมูล Failed Objective</p>
            )}
          </div>

          {/* Special Needs & Accommodations */}
          <div className="bg-white border rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-gray-800">♿ Special Needs & Accommodations</p>
              <SrcBadge type="db" />
            </div>
            <div className="bg-purple-50 border border-purple-200 rounded-xl p-4">
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <p className="text-xs text-gray-500">Special Needs</p>
                  <p className="font-bold text-gray-800">{studentsList.find((s: Student) => s.id === selectedStudent)?.specialNeeds || "none"}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500">Accommodations</p>
                  <p className="font-bold text-gray-800">extended time (+15min)</p>
                </div>
              </div>
            </div>
          </div>

          {/* กลุ่มซ่อมเสริม */}
          <div className="bg-white border rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-gray-800">👥 กลุ่มซ่อมเสริม (same Analyze deficit)</p>
              <SrcBadge type="db" />
            </div>
            <div className="flex flex-wrap gap-2">
              {["STD-007", "STD-012", "STD-015", "STD-018"].map((id) => (
                <span key={id} className="text-xs bg-indigo-50 text-indigo-700 px-2 py-1 rounded-full font-mono">{id}</span>
              ))}
            </div>
          </div>

          {/* Teacher's Note */}
          <div className="bg-white border rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-bold text-gray-800">✍️ Teacher's Note</p>
              <SrcBadge type="edit" />
            </div>
            <textarea
              value={teacherNote}
              onChange={(e) => setTeacherNote(e.target.value)}
              placeholder="เขียนบันทึกสำหรับนักเรียนคนนี้..."
              rows={3}
              className="w-full border rounded-xl p-4 text-sm text-gray-700 resize-none outline-none focus:ring-2 focus:ring-indigo-300 bg-white"
            />
          </div>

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
              className="flex items-center gap-2 text-sm font-bold px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 transition-all"
            >
              <FileText className="w-4 h-4" /> 📄 Export PDF
            </button>
          </div>

        </div>
      </div>

    </div>
  );
}
