"use client";

import { ChevronDown, ChevronUp, AlertTriangle, BarChart2, Filter, Loader2, SearchX, CheckCircle2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { SUBJECT_TH } from "@/lib/constants/kru-education";
import type { AnalyticsTab, FilterContext } from "./analytics-dashboard";
import { AccordionFilter } from "./sidebar-filter/accordion-filter";
import { QuickStats } from "./sidebar-filter/quick-stats";

export interface SidebarFilterProps {
  tab: AnalyticsTab;
  year: string;
  semester: string;
  subject: string;
  dimension: string;
  selClassrooms: string[];
  selExams: string[];
  clsOpen: boolean;
  examOpen: boolean;
  filterError: boolean;
  contextLocked: boolean;
  selectedCourseId: string;
  onYearChange: (v: string) => void;
  onSemesterChange: (v: string) => void;
  onSubjectChange: (v: string) => void;
  onCourseChange: (v: string) => void;
  onDimensionChange: (v: string) => void;
  onToggleCls: (v: string) => void;
  onToggleExam: (v: string) => void;
  onClsOpenChange: (v: boolean) => void;
  onExamOpenChange: (v: boolean) => void;
  contextOptions: { academic_years: string[]; semesters: string[]; subject_areas: string[] };
  optionsLoading: boolean;
  classrooms: string[];
  clsLoading: boolean;
  classroomsRes: any;
  exams: Array<{ id: string; name: string }>;
  exLoading: boolean;
  examsRes: any;
  courseOptions: Array<{ id: string; name: string }>;
  coursesLoading: boolean;
  procLoading: boolean;
  procError: string | null;
  appliedFilter: FilterContext | null;
  onProcess: () => void;
  isMobileOpen?: boolean;
  onMobileClose?: () => void;
}

export function SidebarFilter({
  tab, year, semester, subject, dimension,
  selClassrooms, selExams, clsOpen, examOpen, filterError, contextLocked, selectedCourseId,
  onYearChange, onSemesterChange, onSubjectChange, onCourseChange, onDimensionChange,
  onToggleCls, onToggleExam, onClsOpenChange, onExamOpenChange,
  contextOptions, optionsLoading, classrooms, clsLoading, classroomsRes,
  exams, exLoading, examsRes, courseOptions, coursesLoading,
  procLoading, procError, appliedFilter, onProcess, isMobileOpen, onMobileClose,
}: SidebarFilterProps) {
  const showComplexFilters = tab !== "overview" && tab !== "data-browser";

  return (
    <>
      {isMobileOpen && (
        <div onClick={onMobileClose} className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm lg:hidden transition-opacity" />
      )}

      <div
        className={cn(
          "fixed inset-y-0 left-0 z-50 w-[300px] bg-card border-r border-border shadow-2xl p-4 overflow-y-auto transform transition-transform duration-300 ease-in-out lg:static lg:z-0 lg:w-auto lg:shadow-none lg:border-none lg:p-0 lg:transform-none lg:overflow-visible lg:col-span-3",
          isMobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="bg-card border border-border rounded-2xl p-4 shadow-sm lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto pr-1">

          {/* Mobile Header */}
          <div className="flex items-center justify-between lg:hidden pb-3 mb-3 border-b border-border/50">
            <span className="font-bold text-foreground text-sm">📁 ตัวกรองสถิติ</span>
            <button onClick={onMobileClose} className="p-1.5 hover:bg-muted rounded-lg text-muted-foreground font-bold">✕</button>
          </div>

          <p className="text-xs font-semibold text-muted-foreground uppercase mb-4 flex items-center gap-2">
            <Filter className="w-3.5 h-3.5" /> ตัวกรองสำหรับวิเคราะห์
          </p>

          {filterError && showComplexFilters && (
            <div className="mb-3 bg-destructive/10 border border-destructive/30 rounded-xl p-3 flex items-start gap-2 animate-pulse">
              <AlertTriangle className="w-4 h-4 text-destructive shrink-0 mt-0.5" />
              <p className="text-xs font-semibold text-destructive">กรุณาเลือก ปีการศึกษา และ ภาคเรียน ก่อนประมวลผล</p>
            </div>
          )}

          {contextLocked && showComplexFilters && (
            <div className="mb-3 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl p-2 text-center">
              <div className="text-xs font-semibold text-emerald-700 dark:text-emerald-400">✓ ล็อกข้อมูลแล้ว</div>
              <div className="text-xs text-emerald-500 dark:text-emerald-600 mt-0.5">{year} เทอม {semester} · {selClassrooms.length} ห้อง</div>
            </div>
          )}

          {/* Subject Area */}
          <div className="mb-3">
            <label className="text-xs font-semibold text-foreground mb-1.5 block">📚 กลุ่มสาระ</label>
            <select value={subject} onChange={(e) => onSubjectChange(e.target.value)} disabled={optionsLoading || contextOptions.subject_areas.length === 0}
              className="w-full border border-input bg-transparent rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none disabled:bg-muted disabled:text-muted-foreground">
              <option value="">ทั้งหมด</option>
              {contextOptions.subject_areas.map((s) => <option key={s} value={s}>{SUBJECT_TH[s] || s}</option>)}
            </select>
          </div>

          {/* Year + Semester */}
          <div className="grid grid-cols-2 gap-2 mb-3">
            <div>
              <label className="text-xs font-semibold text-foreground mb-1.5 flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" /> ปีการศึกษา *
              </label>
              <select value={year} onChange={(e) => onYearChange(e.target.value)} disabled={optionsLoading || contextOptions.academic_years.length === 0}
                className={cn("w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-transparent disabled:bg-muted disabled:text-muted-foreground", filterError && showComplexFilters ? "border-red-400" : "border-input")}>
                {optionsLoading ? <option>กำลังโหลด...</option> : contextOptions.academic_years.length === 0 ? <option disabled>ไม่มีข้อมูลในระบบ</option> : contextOptions.academic_years.map((y) => <option key={y} value={y}>{y}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs font-semibold text-foreground mb-1.5 flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" /> ภาคเรียน *
              </label>
              <select value={semester} onChange={(e) => onSemesterChange(e.target.value)} disabled={optionsLoading || contextOptions.semesters.length === 0}
                className={cn("w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-transparent disabled:bg-muted disabled:text-muted-foreground", filterError && showComplexFilters ? "border-red-400" : "border-input")}>
                {optionsLoading ? <option>กำลังโหลด...</option> : contextOptions.semesters.length === 0 ? <option disabled>ไม่มีข้อมูลในระบบ</option> : contextOptions.semesters.map((s) => <option key={s} value={s}>ภาค {s}</option>)}
              </select>
            </div>
          </div>

          {/* Course / Lesson Plan */}
          <div className="mb-3">
            <label className="text-xs font-semibold text-foreground mb-1.5 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" /> วิชา/แผนการสอน *
            </label>
            <select value={selectedCourseId} onChange={(e) => onCourseChange(e.target.value)} disabled={coursesLoading || courseOptions.length === 0}
              className={cn("w-full border rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none bg-transparent disabled:bg-muted disabled:text-muted-foreground", filterError && showComplexFilters ? "border-red-400" : "border-input")}>
              {coursesLoading ? <option>กำลังโหลด...</option> : courseOptions.length === 0 ? <option value="">ไม่มีวิชาในระบบ</option> : courseOptions.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            {!coursesLoading && courseOptions.length === 0 && year && semester && (
              <p className="text-xs text-amber-500 mt-1">ยังไม่มีแผนการสอนสำหรับเงื่อนไขนี้</p>
            )}
          </div>

          {showComplexFilters && (
            <>
              {/* Dimension */}
              <div className="mb-3">
                <label className="text-xs font-semibold text-foreground mb-1.5 block">📐 มิติการวิเคราะห์</label>
                <select value={dimension} onChange={(e) => onDimensionChange(e.target.value)}
                  className="w-full border border-input bg-transparent rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none">
                  <option value="classroom">รายห้องเรียน</option>
                  <option value="individual">รายบุคคล</option>
                  <option value="grade_level">รายระดับชั้น</option>
                </select>
              </div>

              <AccordionFilter
                label="ห้องเรียน" icon="🏫" selectedCount={selClassrooms.length}
                isOpen={clsOpen} onToggleOpen={() => onClsOpenChange(!clsOpen)}
                selectedTags={selClassrooms.map((c) => ({ key: c, label: c }))}
                onRemoveTag={onToggleCls}
                options={classrooms.map((c) => ({ key: c, label: c }))}
                isSelected={(key) => selClassrooms.includes(key)}
                onToggle={onToggleCls}
                loading={clsLoading && !classroomsRes}
                hasData={classrooms.length > 0}
                emptyMessage="ไม่มีข้อมูลห้องเรียน"
              />

              <AccordionFilter
                label="ชุดข้อสอบ" icon="📝" selectedCount={selExams.length}
                isOpen={examOpen} onToggleOpen={() => onExamOpenChange(!examOpen)}
                selectedTags={selExams.map((id) => ({ key: id, label: exams.find((e) => e.id === id)?.name || id }))}
                onRemoveTag={onToggleExam}
                options={exams.map((ex) => ({ key: ex.id, label: ex.name }))}
                isSelected={(key) => selExams.includes(key)}
                onToggle={onToggleExam}
                loading={exLoading && !examsRes}
                hasData={exams.length > 0}
                emptyMessage={selectedCourseId ? "ไม่มีชุดข้อสอบสำหรับวิชานี้" : "เลือกวิชาก่อนเพื่อดูชุดข้อสอบ"}
              />

              {!optionsLoading && contextOptions.academic_years.length === 0 && (
                <div className="mb-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 rounded-xl p-3 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                  <p className="text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
                    ยังไม่มีข้อมูลบริบทการเรียนในระบบ<br />กรุณาสร้างข้อมูลก่อนใช้งาน
                  </p>
                </div>
              )}

              <button onClick={onProcess} disabled={procLoading || optionsLoading || contextOptions.academic_years.length === 0}
                className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:opacity-60 text-white font-bold text-sm py-3 rounded-xl flex items-center justify-center gap-2 transition-all shadow-md">
                {procLoading ? <><Loader2 className="w-4 h-4 animate-spin" /> กำลังโหลด…</> : <><BarChart2 className="w-4 h-4" /> ▶ ประมวลผล</>}
              </button>

              {procError && (
                <div className="mt-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-xl p-3 flex items-start gap-2">
                  <SearchX className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                  <p className="text-xs font-semibold text-amber-700 dark:text-amber-300">{procError}</p>
                </div>
              )}

              {appliedFilter && (
                <div className="mt-3 bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 rounded-xl p-3">
                  <div className="flex items-center gap-1.5 mb-1">
                    <CheckCircle2 className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
                    <span className="text-xs font-semibold text-indigo-700 dark:text-indigo-300">ชุดข้อมูลที่เลือก</span>
                  </div>
                  <p className="text-xs text-indigo-600 dark:text-indigo-400 font-mono truncate">{appliedFilter.courseId}</p>
                </div>
              )}
            </>
          )}

          <QuickStats
            courseOptions={courseOptions}
            selectedCourseId={selectedCourseId}
            selClassroomsCount={selClassrooms.length}
            selExamsCount={selExams.length}
            year={year}
            semester={semester}
          />

        </div>
      </div>
    </>
  );
}
