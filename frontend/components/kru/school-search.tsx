"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { postgresApi } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Building2, Loader2, Search } from "lucide-react";

export interface SchoolSuggestion {
  code: string;
  name: string;
  department_code?: string | null;
  department_name?: string | null;
  province?: string | null;
  district?: string | null;
  sub_district?: string | null;
  postcode?: string | null;
  school_type?: string | null;
}

interface SchoolSearchProps {
  /** ชื่อโรงเรียน (controlled) */
  value: string;
  /** เรียกเมื่อเลือกโรงเรียนจากรายการ (null = เคลียร์ตัวเลือก) */
  onSelect: (school: SchoolSuggestion | null) => void;
  placeholder?: string;
  disabled?: boolean;
  /** aria-label สำหรับ input (default: "ชื่อโรงเรียน") */
  ariaLabel?: string;
  className?: string;
  inputClassName?: string;
}

const DEBOUNCE_MS = 300;
const MIN_QUERY_LENGTH = 2;

export function SchoolSearch({
  value,
  onSelect,
  placeholder = "พิมพ์ชื่อโรงเรียนเพื่อค้นหา",
  disabled = false,
  ariaLabel = "ชื่อโรงเรียน",
  className = "",
  inputClassName = "",
}: SchoolSearchProps) {
  const [query, setQuery] = useState(value);
  const [results, setResults] = useState<SchoolSuggestion[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const containerRef = useRef<HTMLDivElement>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Keep the internal query in sync with the parent value (e.g. prefill from backend)
  useEffect(() => {
    setQuery(value);
  }, [value]);

  const runSearch = useCallback(async (term: string) => {
    if (!term.trim() || term.trim().length < MIN_QUERY_LENGTH) {
      setResults([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const res = await postgresApi.get("/schools/search", {
        params: { q: term.trim(), limit: 8 },
        headers: { "X-Cache": "false" },
      });
      const items = (res.data?.results ?? []) as SchoolSuggestion[];
      setResults(items);
      setOpen(true);
      setActiveIndex(-1);
    } catch (err) {
      console.error("School search failed:", err);
      setResults([]);
      setOpen(false);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => {
      runSearch(query);
    }, DEBOUNCE_MS);
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [query, runSearch]);

  // Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelect = (school: SchoolSuggestion) => {
    setQuery(school.name);
    setOpen(false);
    onSelect(school);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const next = e.target.value;
    setQuery(next);
    setOpen(next.trim().length >= MIN_QUERY_LENGTH);
    // Parent treats any manual edit as "not selected" until they pick again
    onSelect(null);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open || results.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((i) => (i + 1) % results.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((i) => (i - 1 + results.length) % results.length);
    } else if (e.key === "Enter") {
      if (activeIndex >= 0 && results[activeIndex]) {
        e.preventDefault();
        handleSelect(results[activeIndex]);
      }
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground pointer-events-none" />
        <Input
          type="text"
          value={query}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          onFocus={() => {
            if (query.trim().length >= MIN_QUERY_LENGTH) setOpen(true);
          }}
          placeholder={placeholder}
          disabled={disabled}
          aria-label={ariaLabel}
          aria-autocomplete="list"
          aria-expanded={open}
          role="combobox"
          className={`pl-9 ${inputClassName}`}
        />
        {loading && (
          <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 animate-spin text-muted-foreground" />
        )}
      </div>

      {open && results.length > 0 && (
        <ul
          role="listbox"
          aria-label="ผลการค้นหาโรงเรียน"
          className="absolute z-30 mt-1 w-full max-h-64 overflow-auto rounded-md border border-border bg-background shadow-lg"
        >
          {results.map((school, idx) => (
            <li key={school.code}>
              <button
                type="button"
                role="option"
                aria-selected={idx === activeIndex}
                onMouseDown={(e) => {
                  e.preventDefault();
                  handleSelect(school);
                }}
                onMouseEnter={() => setActiveIndex(idx)}
                className={`w-full text-left px-3 py-2 flex items-start gap-2 hover:bg-accent ${
                  idx === activeIndex ? "bg-accent" : ""
                }`}
              >
                <Building2 className="w-4 h-4 text-muted-foreground mt-0.5 shrink-0" />
                <span className="min-w-0">
                  <span className="block text-sm font-medium truncate">{school.name}</span>
                  <span className="block text-xs text-muted-foreground truncate">
                    {school.code}
                    {school.department_name ? ` · ${school.department_name}` : ""}
                    {school.province ? ` · ${school.province}` : ""}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
