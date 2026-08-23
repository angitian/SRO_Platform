"use client";

import { useState, useMemo, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  BookOpen, ChevronDown, ChevronRight, Filter,
  Tag, Lightbulb, AlignLeft, CheckCircle2, Clock, Search,
  ArrowLeft,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { kruApi } from "@/lib/kru-api";
import { OBEC_CANONICAL_SUBJECT_LIST, normalizeSubjectName } from "@/lib/constants/obec";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface Indicator {
  id: string;
  standard_code: string;
  indicator_number: string;
  indicator_description: string;
  indicator_group_id: string;
  main_topics: string;
  core_content_all: string;
  technical_keywords: string;
  math_equations: string;
  has_content: boolean;
}

interface Standard {
  code: string;
  description: string;
  indicators: Indicator[];
}

interface Strand {
  strand_name: string;
  standards: Standard[];
}

// ---------------------------------------------------------------------------
// API data types
// ---------------------------------------------------------------------------

interface ApiIndicator {
  subject_area: string;
  grade_level: string;
  curriculum_year: number;
  standard_code: string;
  strand_name: string;
  standard_description?: string;
  indicator_number: string;
  indicator_description: string;
  indicator_group_id: string;
  main_topics: string;
  core_content_all: string;
  technical_keywords: string;
  math_equations: string;
  has_content: number; // 0 or 1
}

const SUBJECT_OPTIONS = OBEC_CANONICAL_SUBJECT_LIST;
const GRADE_OPTIONS   = ["ป.1","ป.2","ป.3","ป.4","ป.5","ป.6","ม.1","ม.2","ม.3","ม.4","ม.5","ม.6"];
const YEAR_OPTIONS    = [{ label: "2560 (ปัจจุบัน)", value: 2560 }, { label: "2551", value: 2551 }];

// Default curriculum year for each subject (keyed by OBEC canonical Thai name)
const SUBJECT_DEFAULT_YEAR: Record<string, number> = {
  [normalizeSubjectName("คณิตศาสตร์")]: 2560,
  [normalizeSubjectName("วิทยาศาสตร์")]: 2560,
  [normalizeSubjectName("วิทยาศาสตร์เพิ่มเติม")]: 2560,
  [normalizeSubjectName("ภาษาไทย")]: 2551,
  [normalizeSubjectName("สังคมศึกษา")]: 2560,
  [normalizeSubjectName("ภูมิศาสตร์")]: 2560,
  [normalizeSubjectName("ภาษาต่างประเทศ")]: 2551,
  [normalizeSubjectName("ศิลปะ")]: 2551,
  [normalizeSubjectName("สุขศึกษาและพลศึกษา")]: 2551,
  [normalizeSubjectName("การงานอาชีพ")]: 2551,
};

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function KeywordChip({ text }: { text: string }) {
  return (
    <span className="inline-flex items-center gap-1 bg-blue-50 text-blue-700 text-xs px-2 py-0.5 rounded-full border border-blue-100">
      <Tag className="w-2.5 h-2.5" />
      {text.trim()}
    </span>
  );
}

function IndicatorRow({ ind }: { ind: Indicator }) {
  const [open, setOpen] = useState(false);
  const keywords = ind.technical_keywords
    ? ind.technical_keywords.split(",").filter(Boolean)
    : [];

  return (
    <div className="border border-gray-100 rounded-xl overflow-hidden">
      {/* Header row */}
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-start gap-3 p-3 text-left hover:bg-gray-50 transition-colors"
      >
        <span className="mt-0.5 text-gray-400">
          {open ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-mono text-xs font-semibold text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
              {ind.indicator_number}
            </span>
            {ind.has_content ? (
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
            ) : (
              <Clock className="w-3.5 h-3.5 text-amber-400 shrink-0" />
            )}
          </div>
          <p className="text-sm text-gray-800 mt-1 leading-snug">{ind.indicator_description}</p>
        </div>
      </button>

      {/* Expanded detail */}
      {open && (
        <div className="border-t border-gray-100 bg-slate-50 px-4 py-3 space-y-3">
          {ind.main_topics && (
            <div>
              <p className="text-xs font-semibold text-gray-500 mb-1 flex items-center gap-1">
                <BookOpen className="w-3 h-3" /> หัวข้อหลัก
              </p>
              <p className="text-sm text-gray-700">{ind.main_topics.replace(/ \| /g, "  ·  ")}</p>
            </div>
          )}
          {ind.core_content_all && (
            <div>
              <p className="text-xs font-semibold text-gray-500 mb-1 flex items-center gap-1">
                <AlignLeft className="w-3 h-3" /> เนื้อหาแกนกลาง
              </p>
              <ul className="space-y-0.5">
                {ind.core_content_all.split(" | ").map((c, i) => (
                  <li key={i} className="text-sm text-gray-700 flex items-start gap-1.5">
                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-blue-400 shrink-0" />
                    {c}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {ind.math_equations && (
            <div>
              <p className="text-xs font-semibold text-gray-500 mb-1 flex items-center gap-1">
                <Lightbulb className="w-3 h-3" /> สูตร / สมการ
              </p>
              <code className="text-xs bg-gray-100 text-gray-800 px-2 py-1 rounded block">
                {ind.math_equations}
              </code>
            </div>
          )}
          {keywords.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-gray-500 mb-1.5">คำศัพท์สำคัญ</p>
              <div className="flex flex-wrap gap-1.5">
                {keywords.map((kw, i) => <KeywordChip key={i} text={kw} />)}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

function groupByStrand(items: ApiIndicator[]): Strand[] {
  const strandMap = new Map<string, Strand>();
  
  for (const item of items) {
    const strandName = item.strand_name || "ไม่ระบุสาระ";
    const standardCode = item.standard_code;
    
    // Get or create strand
    if (!strandMap.has(strandName)) {
      strandMap.set(strandName, {
        strand_name: strandName,
        standards: [],
      });
    }
    
    const strand = strandMap.get(strandName)!;
    
    // Find or create standard within strand
    let standard = strand.standards.find(s => s.code === standardCode);
    if (!standard) {
      standard = {
        code: standardCode,
        description: item.standard_description || "",
        indicators: [],
      };
      strand.standards.push(standard);
    }
    
    // Add indicator to standard
    standard.indicators.push({
      id: item.indicator_group_id || item.indicator_number,
      standard_code: item.standard_code,
      indicator_number: item.indicator_number,
      indicator_description: item.indicator_description,
      indicator_group_id: item.indicator_group_id,
      main_topics: item.main_topics,
      core_content_all: item.core_content_all,
      technical_keywords: item.technical_keywords,
      math_equations: item.math_equations,
      has_content: Boolean(item.has_content),
    });
  }
  
  // Sort standards within each strand by code
  for (const strand of strandMap.values()) {
    strand.standards.sort((a, b) => a.code.localeCompare(b.code));
  }
  
  return Array.from(strandMap.values());
}

export default function CurriculumAuditorPage() {
  const [subject, setSubject]   = useState("คณิตศาสตร์");
  const [grade, setGrade]       = useState("ป.4");
  const [year, setYear]         = useState(2560);
  const [strand, setStrand]     = useState("");
  const [search, setSearch]     = useState("");
  const [expandAll, setExpandAll] = useState(false);

  const [availableStrands, setAvailableStrands] = useState<string[]>([]);
  const [loadingStrands, setLoadingStrands] = useState(false);

  // API states
  const [rawItems, setRawItems] = useState<ApiIndicator[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError]       = useState<string | null>(null);

  // Auto-select curriculum year when subject changes
  useEffect(() => {
    const defaultYear = SUBJECT_DEFAULT_YEAR[subject];
    if (defaultYear && defaultYear !== year) {
      setYear(defaultYear);
    }
  }, [subject]);

  // Load available strands whenever subject/grade/year changes
  useEffect(() => {
    let cancelled = false;
    async function loadStrands() {
      setLoadingStrands(true);
      try {
        const res = await kruApi.getOBECStrands(subject, grade, year);
        if (!cancelled) {
          setAvailableStrands(res.data?.strands || []);
          setStrand("");
        }
      } catch {
        if (!cancelled) {
          setAvailableStrands([]);
          setStrand("");
        }
      } finally {
        if (!cancelled) setLoadingStrands(false);
      }
    }
    loadStrands();
    return () => { cancelled = true; };
  }, [subject, grade, year]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await kruApi.getOBECIndicators(
          subject, grade, year, search || undefined, strand || undefined
        );
        if (!cancelled) {
          const items: ApiIndicator[] = res.data?.items || [];
          setRawItems(items);
        }
      } catch (err: any) {
        if (!cancelled) {
          setError(err?.response?.data?.detail || err.message || "โหลดข้อมูลไม่สำเร็จ");
          setRawItems([]);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [subject, grade, year, search, strand]);

  const strands = useMemo(() => groupByStrand(rawItems), [rawItems]);

  const filtered = useMemo(() => {
    if (!search) return strands;
    const q = search.toLowerCase();
    return strands.map(strand => ({
      ...strand,
      standards: strand.standards.map(std => ({
        ...std,
        indicators: std.indicators.filter(
          ind =>
            ind.indicator_description.toLowerCase().includes(q) ||
            ind.standard_code.toLowerCase().includes(q) ||
            ind.technical_keywords.toLowerCase().includes(q),
        ),
      })).filter(std => std.indicators.length > 0),
    })).filter(strand => strand.standards.length > 0);
  }, [search, strands]);

  const totalInd   = filtered.reduce((s, strand) => s + strand.standards.reduce((ss, std) => ss + std.indicators.length, 0), 0);
  const withContent = filtered.reduce((s, strand) => s + strand.standards.reduce((ss, std) => ss + std.indicators.filter(i => i.has_content).length, 0), 0);
  const coverage   = totalInd > 0 ? Math.round((withContent / totalInd) * 100) : 0;

  const router = useRouter();

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-5xl mx-auto px-5 py-6">

        {/* Header with back button */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              <BookOpen className="w-6 h-6 text-blue-600" />
              ตรวจสอบหลักสูตร OBEC
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              ดูตัวชี้วัดและเนื้อหาแกนกลางจากฐานข้อมูล OBEC แยกตามสาระ ชั้น และปีหลักสูตร
            </p>
          </div>
          <button
            onClick={() => router.push("/plugins/kru")}
            className="flex items-center gap-2 text-sm font-semibold text-slate-700 bg-white border-2 border-slate-200 hover:border-blue-400 hover:text-blue-600 px-4 py-2.5 rounded-xl shadow-sm hover:shadow-md transition-all"
          >
            <ArrowLeft className="w-4 h-4" />
            กลับสู่หน้าหลัก
          </button>
        </div>

        {/* Filter bar */}
        <Card className="mb-5 border shadow-sm">
          <CardContent className="p-4">
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">กลุ่มสาระ</label>
                <select
                  value={subject}
                  onChange={e => setSubject(e.target.value)}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-blue-400"
                >
                  {SUBJECT_OPTIONS.map(s => <option key={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">ชั้นปี</label>
                <select
                  value={grade}
                  onChange={e => setGrade(e.target.value)}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-blue-400"
                >
                  {GRADE_OPTIONS.map(g => <option key={g}>{g}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">สาระ</label>
                <select
                  value={strand}
                  onChange={e => setStrand(e.target.value)}
                  disabled={loadingStrands || availableStrands.length === 0}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-blue-400 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <option value="">{loadingStrands ? "กำลังโหลด…" : "— ทั้งหมด —"}</option>
                  {availableStrands.map(s => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">ปีหลักสูตร</label>
                <select
                  value={year}
                  onChange={e => setYear(Number(e.target.value))}
                  className="w-full border rounded-lg px-3 py-2 text-sm bg-white focus:ring-2 focus:ring-blue-400"
                >
                  {YEAR_OPTIONS.map(y => <option key={y.value} value={y.value}>{y.label}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium text-gray-600 block mb-1">ค้นหา</label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-gray-400" />
                  <input
                    type="text"
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                    placeholder="ตัวชี้วัด, คำศัพท์…"
                    className="w-full pl-8 pr-3 py-2 border rounded-lg text-sm bg-white focus:ring-2 focus:ring-blue-400"
                  />
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Stats row */}
        <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
          <div className="flex items-center gap-4">
            <div className="text-center">
              <p className="text-2xl font-bold text-gray-900">{totalInd}</p>
              <p className="text-xs text-gray-500">ตัวชี้วัดทั้งหมด</p>
            </div>
            <div className="w-px h-8 bg-gray-200" />
            <div className="text-center">
              <p className="text-2xl font-bold text-emerald-600">{withContent}</p>
              <p className="text-xs text-gray-500">มีเนื้อหาแกนกลาง</p>
            </div>
            <div className="w-px h-8 bg-gray-200" />
            <div className="text-center">
              <p className="text-2xl font-bold text-blue-600">{coverage}%</p>
              <p className="text-xs text-gray-500">ความครบถ้วน</p>
            </div>
          </div>
          <button
            onClick={() => setExpandAll(!expandAll)}
            className="flex items-center gap-1.5 text-xs text-blue-600 hover:underline"
          >
            <Filter className="w-3.5 h-3.5" />
            {expandAll ? "ย่อทั้งหมด" : "ขยายทั้งหมด"}
          </button>
        </div>

        {/* Progress bar */}
        <div className="h-1.5 bg-gray-200 rounded-full mb-6 overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-blue-400 to-emerald-400 rounded-full transition-all duration-700"
            style={{ width: `${coverage}%` }}
          />
        </div>

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center py-12 text-gray-400">
            <span className="w-5 h-5 border-2 border-gray-300 border-t-blue-500 rounded-full animate-spin mr-2" />
            กำลังโหลดข้อมูล…
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600">
            <p className="font-medium">เกิดข้อผิดพลาด</p>
            <p>{error}</p>
          </div>
        )}

        {/* Strands list */}
        <div className="space-y-6">
          {filtered.map(strand => (
            <div key={strand.strand_name} className="space-y-3">
              {/* Strand header */}
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-semibold text-gray-900">{strand.strand_name}</h3>
                <Badge variant="outline" className="text-xs">
                  {strand.standards.length} มาตรฐาน
                </Badge>
              </div>
              
              {/* Standards within strand */}
              <div className="space-y-3 pl-4">
                {strand.standards.map(std => (
                  <Card key={std.code} className="border shadow-sm overflow-hidden">
                    <div className="bg-gradient-to-r from-blue-600 to-blue-500 px-4 py-3 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-bold text-white">{std.code}</span>
                        <span className="text-blue-100 text-sm">{std.description}</span>
                      </div>
                      <Badge className="bg-white/20 text-white text-xs border-0">
                        {std.indicators.length} ตัวชี้วัด
                      </Badge>
                    </div>
                    <CardContent className="p-3 space-y-2">
                      {std.indicators.map(ind => (
                        <IndicatorRow key={ind.id} ind={ind} />
                      ))}
                    </CardContent>
                  </Card>
                ))}
              </div>
            </div>
          ))}
        </div>

        {filtered.length === 0 && (
          <div className="text-center py-16 text-gray-400">
            <BookOpen className="w-10 h-10 mx-auto mb-3 opacity-30" />
            <p className="text-sm">ไม่พบตัวชี้วัดที่ตรงกับเงื่อนไข</p>
          </div>
        )}
      </div>
    </div>
  );
}
