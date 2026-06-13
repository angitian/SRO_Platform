"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";
import { Users, Loader2 } from "lucide-react";
import { kruApi } from "@/lib/kru-api";
import { useApi } from "@/lib/hooks/useApi";
import { FilterContext } from "../analytics-dashboard";

// ── Types ──────────────────────────────────────────────────────────────────
type BloomDomain = "cognitive" | "psychomotor" | "affective";

interface BloomRow {
  level: string;
  difficulty: number;
  formative: number;
  midterm: number;
  final: number;
}

interface RedZoneRow {
  classroom: string;
  normal: number;
  watch: number;
  risk: number;
  total: number;
}

interface RemediationGroup {
  lo: string;
  title: string;
  bloomLevel: string;
  studentCount: number;
  students: string[];
}

interface HakeRow {
  studentId: string;
  pre: number;
  post: number;
  gain: number;
}

// ── Mock Data ──────────────────────────────────────────────────────────────
const BLOOM_DATA: Record<BloomDomain, { labels: string[]; difficulty: number[]; formative: number[]; midterm: number[]; final: number[] }> = {
  cognitive: {
    labels: ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"],
    difficulty: [2, 3, 3, 4, 5, 5],
    formative: [92, 85, 72, 65, 58, 45],
    midterm: [88, 82, 68, 58, 52, 42],
    final: [95, 88, 75, 68, 62, 55],
  },
  psychomotor: {
    labels: ["Imitation", "Manipulation", "Precision", "Articulation", "Naturalization", "Adaptation"],
    difficulty: [1, 2, 3, 4, 4, 5],
    formative: [88, 80, 70, 62, 55, 40],
    midterm: [84, 76, 65, 58, 50, 38],
    final: [90, 82, 72, 65, 58, 45],
  },
  affective: {
    labels: ["Receiving", "Responding", "Valuing", "Organization", "Characterization", "Internalizing"],
    difficulty: [1, 2, 3, 3, 4, 5],
    formative: [90, 84, 78, 72, 65, 52],
    midterm: [87, 81, 74, 68, 60, 48],
    final: [92, 86, 79, 74, 67, 55],
  },
};

const CLASSROOM_STATS = [
  { week: "สัปดาห์ 1", "ม.1/1": 68, "ม.1/2": 65, "ม.1/3": 61 },
  { week: "สัปดาห์ 2", "ม.1/1": 71, "ม.1/2": 68, "ม.1/3": 63 },
  { week: "สัปดาห์ 3", "ม.1/1": 73, "ม.1/2": 70, "ม.1/3": 67 },
  { week: "สัปดาห์ 4", "ม.1/1": 76, "ม.1/2": 74, "ม.1/3": 70 },
  { week: "สัปดาห์ 5", "ม.1/1": 76, "ม.1/2": 74, "ม.1/3": 72 },
];

const BLOOM_COHORT = [
  { level: "Remember", "ม.1/1": 95, "ม.1/2": 91, "ม.1/3": 88 },
  { level: "Understand", "ม.1/1": 88, "ม.1/2": 83, "ม.1/3": 79 },
  { level: "Apply", "ม.1/1": 75, "ม.1/2": 70, "ม.1/3": 64 },
  { level: "Analyze", "ม.1/1": 68, "ม.1/2": 61, "ม.1/3": 54 },
  { level: "Evaluate", "ม.1/1": 62, "ม.1/2": 55, "ม.1/3": 48 },
  { level: "Create", "ม.1/1": 55, "ม.1/2": 48, "ม.1/3": 40 },
];

const RED_ZONE: RedZoneRow[] = [
  { classroom: "ม.1/1", normal: 22, watch: 8, risk: 5, total: 35 },
  { classroom: "ม.1/2", normal: 19, watch: 10, risk: 5, total: 34 },
  { classroom: "ม.1/3", normal: 15, watch: 11, risk: 7, total: 33 },
];

const REMEDIATION_GROUPS: RemediationGroup[] = [
  { lo: "S2.1", title: "วิเคราะห์โจทย์ปัญหาหลายขั้นตอน (Evaluate)", bloomLevel: "Evaluate", studentCount: 12, students: ["STD-005", "STD-006", "STD-007", "STD-008", "STD-009"] },
  { lo: "K2.1", title: "สร้างสูตรหรือวิธีใหม่ (Create)", bloomLevel: "Create", studentCount: 8, students: ["STD-007", "STD-008", "STD-009", "STD-012"] },
  { lo: "S1.2", title: "แก้สมการสองตัวแปร (Apply)", bloomLevel: "Apply", studentCount: 5, students: ["STD-008", "STD-009"] },
];

const HAKE_DATA: HakeRow[] = [
  { studentId: "STD-001", pre: 72, post: 91, gain: 0.68 },
  { studentId: "STD-002", pre: 65, post: 85, gain: 0.57 },
  { studentId: "STD-003", pre: 68, post: 79, gain: 0.34 },
  { studentId: "STD-005", pre: 45, post: 68, gain: 0.42 },
  { studentId: "STD-006", pre: 40, post: 62, gain: 0.37 },
  { studentId: "STD-007", pre: 38, post: 58, gain: 0.32 },
  { studentId: "STD-008", pre: 30, post: 45, gain: 0.21 },
  { studentId: "STD-009", pre: 25, post: 38, gain: 0.17 },
];

// ── Helpers ────────────────────────────────────────────────────────────────
function SrcBadge({ type }: { type: "db" | "ai" }) {
  const cfg = { db: "bg-blue-100 text-blue-700", ai: "bg-purple-100 text-purple-700" };
  const label = { db: "🗄️ DB ทันที", ai: "🤖 AI วิเคราะห์" };
  return <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full font-medium shrink-0", cfg[type])}>{label[type]}</span>;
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

function hakeColor(g: number) {
  if (g >= 0.7) return "#10b981";
  if (g >= 0.3) return "#f59e0b";
  return "#ef4444";
}

const DOMAIN_TABS: { key: BloomDomain; label: string; icon: string }[] = [
  { key: "cognitive", label: "พุทธิพิสัย", icon: "🧠" },
  { key: "psychomotor", label: "ทักษะพิสัย", icon: "🖐" },
  { key: "affective", label: "จิตพิสัย", icon: "❤️" },
];

// ── Main Component ─────────────────────────────────────────────────────────
interface TabStudentLearningProps {
  courseId?: string;
  filter?: FilterContext | null;
}

export function TabStudentLearning({ courseId = "", filter }: TabStudentLearningProps) {
  const [bloomDomain, setBloomDomain] = useState<BloomDomain>("cognitive");
  const [hasTriedLoad, setHasTriedLoad] = useState(false);
  const { data: heatRes, loading: heatLoading } = useApi(() => {
    if (!courseId) return Promise.resolve(null);
    setHasTriedLoad(true);
    return kruApi.getBloomHeatmap(courseId);
  }, { silent: true, immediate: !!courseId });

  const heatmapData = ((heatRes as any)?.data || []) as Array<{ level: string; count: number }>;

  // Merge API heatmap counts with mock score rows
  const bloomRows: BloomRow[] = BLOOM_DATA[bloomDomain].labels.map((lbl, i) => {
    const heat = heatmapData.find((h) => h.level.toLowerCase() === lbl.toLowerCase());
    return {
      level: lbl,
      difficulty: BLOOM_DATA[bloomDomain].difficulty[i] ?? 1,
      formative: heat ? Math.min(heat.count * 15, 100) : (BLOOM_DATA[bloomDomain].formative[i] ?? 0),
      midterm: BLOOM_DATA[bloomDomain].midterm[i] ?? 0,
      final: BLOOM_DATA[bloomDomain].final[i] ?? 0,
    };
  });

  const hakeChartData = HAKE_DATA.map((r) => ({
    name: r.studentId,
    "g-value": parseFloat(r.gain.toFixed(2)),
    fill: hakeColor(r.gain),
  }));

  return (
    <div className="space-y-5">

      {/* Classroom Stats Line Chart */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📈 แนวโน้มคะแนนเฉลี่ยรายสัปดาห์</p>
            <p className="text-xs text-gray-400 mt-0.5">student_performances GROUP BY week · per classroom</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={CLASSROOM_STATS}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="week" tick={{ fontSize: 11, fill: "#64748b" }} />
            <YAxis domain={[50, 90]} tick={{ fontSize: 11, fill: "#64748b" }} tickFormatter={(v) => `${v}%`} />
            <Tooltip contentStyle={{ borderRadius: 12, fontSize: 12 }} formatter={(v: number) => [`${v}%`, ""]} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" dataKey="ม.1/1" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="ม.1/2" stroke="#10b981" strokeWidth={2.5} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="ม.1/3" stroke="#f59e0b" strokeWidth={2.5} dot={{ r: 3 }} />
            <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="4 4" label={{ value: "เกณฑ์", fontSize: 10, fill: "#ef4444" }} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Bloom Heatmap with 3 domain tabs */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🧠 Bloom's Taxonomy Heatmap Matrix</p>
            <p className="text-xs text-gray-400 mt-0.5">learning_objectives + student_performances per exam type</p>
          </div>
          <SrcBadge type="db" />
        </div>
        {/* Domain Sub-tabs */}
        <div className="flex gap-1 mb-4 border-b pb-1">
          {DOMAIN_TABS.map((d) => (
            <button
              key={d.key}
              onClick={() => setBloomDomain(d.key)}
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
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500">
                <th className="text-left px-2 py-2 font-semibold text-xs">Level</th>
                <th className="text-center px-2 py-2 font-semibold text-xs">Formative</th>
                <th className="text-center px-2 py-2 font-semibold text-xs">Midterm</th>
                <th className="text-center px-2 py-2 font-semibold text-xs">Final</th>
                <th className="text-center px-2 py-2 font-semibold text-xs">Difficulty</th>
              </tr>
            </thead>
            <tbody>
              {heatLoading && !hasTriedLoad && (
                <tr><td colSpan={5} className="text-center py-6 text-gray-400 text-sm">
                  <Loader2 className="w-4 h-4 animate-spin inline mr-2" /> กำลังโหลดข้อมูล Bloom...
                </td></tr>
              )}
              {!heatLoading && bloomRows.length === 0 && (
                <tr><td colSpan={5} className="text-center py-6 text-gray-400 text-sm">ไม่มีข้อมูล Bloom's Taxonomy</td></tr>
              )}
              {bloomRows.map((row) => (
                <tr key={row.level} className="border-t border-gray-100 hover:bg-slate-50 transition-colors">
                  <td className="px-2 py-2 font-semibold text-gray-700 text-sm">{row.level}</td>
                  {[row.formative, row.midterm, row.final].map((val, idx) => (
                    <td key={idx} className="px-1 py-1">
                      <div className={cn("min-w-[70px] text-center px-2 py-1.5 rounded-lg text-xs font-bold cursor-default", cellColor(val))}>
                        {cellIcon(val)} {val}%
                      </div>
                    </td>
                  ))}
                  <td className="px-2 py-2 text-center text-sm">{"⭐".repeat(row.difficulty)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center gap-4 mt-3 text-xs text-gray-400">
          <span><span className="inline-block w-3 h-3 rounded bg-emerald-200 mr-1" />🟢 ≥80%</span>
          <span><span className="inline-block w-3 h-3 rounded bg-yellow-200 mr-1" />🟡 60–79%</span>
          <span><span className="inline-block w-3 h-3 rounded bg-red-200 mr-1" />🔴 &lt;60%</span>
        </div>
      </div>

      {/* Bloom Cohort Chart */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📊 Bloom Cohort Analysis — % นักเรียนผ่านแต่ละระดับ (รายห้อง)</p>
            <p className="text-xs text-gray-400 mt-0.5">GROUP BY classroom, bloom_taxonomy_level</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={BLOOM_COHORT} barGap={3} barCategoryGap="25%">
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="level" tick={{ fontSize: 11, fill: "#64748b" }} />
            <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748b" }} tickFormatter={(v) => `${v}%`} />
            <Tooltip contentStyle={{ borderRadius: 12, fontSize: 12 }} formatter={(v: number) => [`${v}%`, ""]} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <ReferenceLine y={60} stroke="#ef4444" strokeDasharray="4 4" />
            <Bar dataKey="ม.1/1" fill="#6366f1" radius={[3, 3, 0, 0]} />
            <Bar dataKey="ม.1/2" fill="#10b981" radius={[3, 3, 0, 0]} />
            <Bar dataKey="ม.1/3" fill="#f59e0b" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
        <p className="text-xs text-gray-400 mt-2">* แต่ละแถบคือ % นักเรียนที่ผ่านเกณฑ์ระดับนั้น ต่อห้องเรียน · เส้นแดง = เกณฑ์ 60%</p>
      </div>

      {/* Dynamic Remediation Groups */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🔄 จัดกลุ่มซ่อมเสริมอัตโนมัติ (Dynamic Remediation Groups)</p>
            <p className="text-xs text-gray-400 mt-0.5">WHERE performance_level IN ('needs_improvement','unsatisfactory') GROUP BY lo.id</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="space-y-3">
          {REMEDIATION_GROUPS.map((group) => (
            <div key={group.lo} className="border border-gray-100 rounded-xl p-4 hover:border-indigo-200 transition-colors">
              <div className="flex items-start justify-between mb-2 flex-wrap gap-2">
                <div>
                  <span className="font-bold text-indigo-700 text-sm mr-2">{group.lo}</span>
                  <span className="text-sm text-gray-700">{group.title}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full">{group.bloomLevel}</span>
                  <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full font-bold flex items-center gap-1">
                    <Users className="w-3 h-3" />{group.studentCount} คน
                  </span>
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5 mt-2">
                {group.students.map((sid) => (
                  <span key={sid} className="text-xs bg-indigo-50 text-indigo-700 px-2 py-0.5 rounded-full font-mono">{sid}</span>
                ))}
                {group.studentCount > group.students.length && (
                  <span className="text-xs text-gray-400">+{group.studentCount - group.students.length} เพิ่มเติม</span>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Red Zone Aggregate */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">🚦 สรุปนักเรียนกลุ่มเสี่ยงรายห้องเรียน (Red Zone Aggregate)</p>
            <p className="text-xs text-gray-400 mt-0.5">student_performances GROUP BY classroom · performance_level buckets</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50">
                <th className="text-left px-3 py-2.5 font-semibold text-gray-600 text-xs">ห้องเรียน</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">🟢 ปกติ</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">🟡 เฝ้าระวัง</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">🔴 เสี่ยงสูง</th>
                <th className="text-center px-3 py-2.5 font-semibold text-gray-600 text-xs">รวม</th>
              </tr>
            </thead>
            <tbody>
              {RED_ZONE.map((row) => (
                <tr key={row.classroom} className="border-t border-gray-100 hover:bg-slate-50 transition-colors">
                  <td className="px-3 py-2.5 font-semibold text-gray-800">{row.classroom}</td>
                  <td className="px-3 py-2.5 text-center font-semibold text-emerald-700">{row.normal}</td>
                  <td className="px-3 py-2.5 text-center font-semibold text-amber-700">{row.watch}</td>
                  <td className="px-3 py-2.5 text-center font-semibold text-red-700">{row.risk}</td>
                  <td className="px-3 py-2.5 text-center text-gray-600">{row.total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Hake's Gain Index */}
      <div className="bg-white border rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <div>
            <p className="text-sm font-bold text-gray-800">📈 ดัชนีพัฒนาการเรียนรู้แท้จริง (Hake's Normalized Gain)</p>
            <p className="text-xs text-gray-400 mt-0.5">g = (post − pre) / (100 − pre) · milestone_type: pre / post</p>
          </div>
          <SrcBadge type="db" />
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={hakeChartData} barSize={28}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#64748b" }} />
            <YAxis domain={[0, 1]} tick={{ fontSize: 11, fill: "#64748b" }} tickFormatter={(v) => v.toFixed(1)} />
            <Tooltip
              contentStyle={{ borderRadius: 12, fontSize: 12 }}
              formatter={(v: number) => [v.toFixed(2), "g-value"]}
            />
            <ReferenceLine y={0.7} stroke="#10b981" strokeDasharray="4 4" label={{ value: "สูง (0.7)", fontSize: 10, fill: "#10b981" }} />
            <ReferenceLine y={0.3} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "ต่ำ (0.3)", fontSize: 10, fill: "#f59e0b" }} />
            <Bar dataKey="g-value" radius={[4, 4, 0, 0]}>
              {hakeChartData.map((entry, index) => (
                <rect key={`bar-${index}`} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <div className="flex items-center gap-5 mt-3 text-xs text-gray-400 flex-wrap">
          <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" />g ≥ 0.7 = พัฒนาการสูง</span>
          <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-amber-400 inline-block" />g 0.3–0.7 = ปานกลาง</span>
          <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-red-400 inline-block" />g &lt;0.3 = ต้องช่วยเหลือเร่งด่วน</span>
        </div>
      </div>

    </div>
  );
}
