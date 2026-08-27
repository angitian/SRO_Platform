"use client";

import { useState, useEffect, useRef } from "react";
import { kruApi } from "@/lib/kru-api";
import { SUBJECT_TH } from "@/lib/constants/kru-education";

// ── Types ───────────────────────────────────────────────────────────────────
export interface OBECSelection {
  strandName: string;
  curriculumYear: number;
  standardCode: string;
  indicatorIds: string[];
}

export interface OBECSelectorProps {
  subject: string;
  grade: string;
  value: OBECSelection;
  onChange: (selection: OBECSelection) => void;
  disabled?: boolean;
  suggestedStandardCode?: string;
  suggestedIndicatorNumbers?: string[];
  suggestedIndicatorIds?: string[];
  skipReset?: boolean;
}

// ── Component ───────────────────────────────────────────────────────────────
export default function OBECSelector({
  subject,
  grade,
  value,
  onChange,
  disabled = false,
  suggestedStandardCode,
  suggestedIndicatorNumbers,
  suggestedIndicatorIds,
  skipReset = false,
}: OBECSelectorProps) {

  const [availableStrands, setAvailableStrands] = useState<{ name: string; year: number }[]>([]);
  const [loadingStrands, setLoadingStrands] = useState(false);

  const [availableStandards, setAvailableStandards] = useState<{ code: string; name: string }[]>([]);
  const [availableIndicators, setAvailableIndicators] = useState<{
    id: string;
    number: string;
    desc: string;
    standardCode: string;
  }[]>([]);

  // Track the previous strand so we only reset standardCode/indicatorIds when
  // the strand ACTUALLY changes — not on every re-render with the same strand.
  // This prevents clearing user/suggestion selections due to effect re-runs.
  const prevStrandRef = useRef<string>("");
  // Track whether suggestions have been applied for the current strand so we
  // don't re-apply them on every effect re-run (which would override user edits).
  const suggestionsAppliedRef = useRef<string>("");

  // Load strands whenever subject / grade change
  useEffect(() => {
    let cancelled = false;
    async function loadStrands() {
      setLoadingStrands(true);
      if (!skipReset) {
        onChange({ strandName: "", curriculumYear: 2560, standardCode: "", indicatorIds: [] });
        setAvailableStandards([]);
        setAvailableIndicators([]);
      }
      try {
        const subjectTh = SUBJECT_TH[subject] || subject;
        const res = await kruApi.getOBECIndicators(subjectTh, grade);
        const items: any[] = res.data?.items || [];
        const strandMap = new Map<string, number>();
        for (const it of items) {
          if (it.strand_name && !strandMap.has(it.strand_name)) {
            strandMap.set(it.strand_name, it.curriculum_year);
          }
        }
        if (!cancelled) {
          const strands = [...strandMap.entries()].map(([name, year]) => ({ name, year }));
          setAvailableStrands(strands);

          // Auto-select strand from suggested standard code
          if (suggestedStandardCode && !value.strandName && items.length > 0) {
            const norm = suggestedStandardCode.replace(/\s+/g, '').trim();
            const match = items.find((it: any) =>
              it.standard_code && it.standard_code.replace(/\s+/g, '').trim() === norm
            );
            if (match && match.strand_name) {
              onChange({
                strandName: match.strand_name,
                curriculumYear: match.curriculum_year || 2560,
                standardCode: "",
                indicatorIds: [],
              });
            }
          }
        }
      } catch {
        if (!cancelled) setAvailableStrands([]);
      } finally {
        if (!cancelled) setLoadingStrands(false);
      }
    }
    loadStrands();
    return () => { cancelled = true; };
  }, [subject, grade, suggestedStandardCode]);

  // Load indicators (and derive standards) when strand changes
  useEffect(() => {
    let cancelled = false;
    async function loadIndicators() {
      const strandChanged = prevStrandRef.current !== value.strandName;
      // Only reset standardCode/indicatorIds when the strand ACTUALLY changed.
      // Resetting on every effect re-run (e.g. when suggestion props change)
      // would wipe valid selections.
      if (strandChanged && !skipReset) {
        onChange({ ...value, standardCode: "", indicatorIds: [] });
        setAvailableStandards([]);
        setAvailableIndicators([]);
        // Mark that suggestions need to be (re)applied for the new strand
        suggestionsAppliedRef.current = "";
      }
      prevStrandRef.current = value.strandName;

      if (!value.strandName) return;

      try {
        const subjectTh = SUBJECT_TH[subject] || subject;
        const res = await kruApi.getOBECIndicators(subjectTh, grade, undefined, undefined, value.strandName);
        const items: any[] = res.data?.items || [];
        if (!cancelled) {
          const stdMap = new Map<string, string>();
          const indList: { id: string; number: string; desc: string; standardCode: string }[] = [];
          const seenIds = new Set<string>();
          for (const it of items) {
            stdMap.set(it.standard_code, it.strand_name || it.standard_code);
            if (!seenIds.has(it.indicator_group_id)) {
              seenIds.add(it.indicator_group_id);
              indList.push({
                id: it.indicator_group_id,
                number: it.indicator_number,
                desc: it.indicator_description,
                standardCode: it.standard_code,
              });
            }
          }
          const standards = Array.from(stdMap.entries()).map(([code, name]) => ({ code, name }));
          setAvailableStandards(standards);
          setAvailableIndicators(indList);

          // Auto-select standard and indicators from suggestions.
          // Only apply once per strand (track via ref) so user edits aren't
          // overridden on subsequent effect re-runs.
          const alreadyApplied = suggestionsAppliedRef.current === value.strandName;
          if (alreadyApplied) return;

          let autoStandard = "";
          let autoIndicators: string[] = [];

          if (suggestedStandardCode) {
            const norm = suggestedStandardCode.replace(/\s+/g, '').trim();
            const stdMatch = standards.find(s => s.code.replace(/\s+/g, '').trim() === norm);
            if (stdMatch) autoStandard = stdMatch.code;
          }

          // Priority 1: exact match by indicator_group_id (UUID) — most reliable
          if (suggestedIndicatorIds?.length) {
            autoIndicators = indList
              .filter((ind: any) => suggestedIndicatorIds.includes(ind.id))
              .map((ind: any) => ind.id);
          }

          // Priority 2: match by indicator number + standard code
          if (!autoIndicators.length && suggestedIndicatorNumbers?.length && autoStandard) {
            autoIndicators = indList
              .filter((ind: any) =>
                suggestedIndicatorNumbers.includes(ind.number) &&
                ind.standardCode === autoStandard
              )
              .map((ind: any) => ind.id);
          }

          if (autoStandard || autoIndicators.length) {
            onChange({
              ...value,
              standardCode: autoStandard || value.standardCode,
              indicatorIds: autoIndicators.length ? autoIndicators : value.indicatorIds,
            });
          }
          // Mark suggestions as applied for this strand so we don't re-apply
          // (and override user edits) on subsequent re-runs.
          suggestionsAppliedRef.current = value.strandName;
        }
      } catch {
        if (!cancelled) {
          setAvailableStandards([]);
          setAvailableIndicators([]);
        }
      }
    }
    loadIndicators();
    return () => { cancelled = true; };
    // Include all suggestion props so the effect re-runs when they arrive
    // asynchronously (e.g. after scan-metadata completes).
  }, [value.strandName, subject, grade, suggestedStandardCode, suggestedIndicatorNumbers, suggestedIndicatorIds]);

  // Determine curriculumYear from selected strand
  const curriculumYear = availableStrands.find(s => s.name === value.strandName)?.year || 2560;

  // Sync curriculumYear back to parent when strand changes
  useEffect(() => {
    if (value.strandName && value.curriculumYear !== curriculumYear) {
      onChange({ ...value, curriculumYear });
    }
  }, [curriculumYear, value.strandName]);

  const visibleIndicators = availableIndicators.filter(
    ind => !value.standardCode || ind.standardCode === value.standardCode
  );

  const allVisibleSelected = visibleIndicators.length > 0 && visibleIndicators.every(ind =>
    value.indicatorIds.includes(ind.id)
  );

  const toggleSelectAll = () => {
    if (allVisibleSelected) {
      onChange({
        ...value,
        indicatorIds: value.indicatorIds.filter(id => !visibleIndicators.some(v => v.id === id)),
      });
    } else {
      onChange({
        ...value,
        indicatorIds: [...new Set([...value.indicatorIds, ...visibleIndicators.map(v => v.id)])],
      });
    }
  };

  const toggleIndicator = (id: string) => {
    const checked = value.indicatorIds.includes(id);
    onChange({
      ...value,
      indicatorIds: checked
        ? value.indicatorIds.filter(x => x !== id)
        : [...value.indicatorIds, id],
    });
  };

  const hasSuggestions = Boolean(suggestedStandardCode || suggestedIndicatorNumbers?.length || suggestedIndicatorIds?.length);

  return (
    <div className="pt-2 border-t border-border">
      <div className="flex items-center gap-2 mb-2">
        <p className="text-xs font-semibold text-purple-700 dark:text-purple-400">📋 ผูกตัวชี้วัดหลักสูตร OBEC</p>
        {hasSuggestions && (
          <span className="text-xxs bg-purple-100 text-purple-600 dark:bg-purple-950 dark:text-purple-300 px-1.5 py-0.5 rounded-full">🤖 สกัดอัตโนมัติ</span>
        )}
      </div>
      <div className="space-y-2">
        {/* Strand */}
        <div>
          <label className="block text-xs font-medium text-muted-foreground mb-1">สาระ</label>
          <select
            value={value.strandName}
            onChange={e => onChange({ ...value, strandName: e.target.value, standardCode: "", indicatorIds: [] })}
            disabled={disabled || loadingStrands || availableStrands.length === 0}
            className="w-full border border-input rounded-lg px-3 py-2 text-sm bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <option value="">{loadingStrands ? "กำลังโหลด…" : "— เลือกสาระ —"}</option>
            {availableStrands.map(s => (
              <option key={s.name} value={s.name}>{s.name} ({s.year})</option>
            ))}
          </select>
        </div>

        {/* Standard */}
        <div>
          <label className="block text-xs font-medium text-muted-foreground mb-1">มาตรฐาน</label>
          <select
            value={value.standardCode}
            onChange={e => onChange({ ...value, standardCode: e.target.value, indicatorIds: [] })}
            disabled={disabled || !value.strandName || availableStandards.length === 0}
            className="w-full border border-input rounded-lg px-3 py-2 text-sm bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <option value="">— เลือกมาตรฐาน —</option>
            {availableStandards.map(std => (
              <option key={std.code} value={std.code}>{std.code} — {std.name}</option>
            ))}
          </select>
        </div>

        {/* Indicators */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-medium text-muted-foreground">ตัวชี้วัด (เลือกได้หลายข้อ)</label>
            {visibleIndicators.length > 0 && (
              <button
                type="button"
                onClick={toggleSelectAll}
                className="text-xs-minus text-purple-600 dark:text-purple-400 hover:text-purple-800 font-medium"
              >
                {allVisibleSelected ? "ยกเลิกทั้งหมด" : "เลือกทั้งหมด"}
              </button>
            )}
          </div>
          <div className="border border-border rounded-lg p-2 max-h-32 overflow-y-auto space-y-1 bg-muted/40">
            {visibleIndicators.map(ind => {
              const checked = value.indicatorIds.includes(ind.id);
              return (
                <label key={ind.id} className="flex items-start gap-2 cursor-pointer hover:bg-accent/60 rounded px-1 py-0.5">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleIndicator(ind.id)}
                    className="mt-0.5 w-3.5 h-3.5 text-purple-600 rounded border-border"
                  />
                  <span className="text-xs text-foreground leading-tight">{ind.number}: {ind.desc}</span>
                </label>
              );
            })}
            {visibleIndicators.length === 0 && (
              <p className="text-xs text-muted-foreground px-1">เลือกสาระและมาตรฐานก่อน</p>
            )}
          </div>
          {value.indicatorIds.length > 0 && (
            <p className="text-xs text-purple-600 dark:text-purple-400 mt-1">เลือกแล้ว {value.indicatorIds.length} ตัวชี้วัด</p>
          )}
        </div>
      </div>
    </div>
  );
}
