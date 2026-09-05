"use client";

import { useState, useRef, useEffect, useMemo } from "react";

export interface SearchableOption {
  value: string;
  label: string;
  subLabel?: string;
}

interface SearchableSelectProps {
  options: SearchableOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  loading?: boolean;
  emptyText?: string;
  ariaLabel?: string;
}

/**
 * Lightweight combobox — filters options by label/subLabel, keyboard
 * navigable (Up/Down/Enter/Escape), closes on outside click or selection.
 * Why: admins previously had to paste raw UUIDs for teacher/school IDs;
 * this binds the human-readable name in the UI while submitting the UUID.
 */
export function SearchableSelect({
  options,
  value,
  onChange,
  placeholder = "ค้นหา...",
  loading = false,
  emptyText = "ไม่พบข้อมูล",
  ariaLabel,
}: SearchableSelectProps) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [highlight, setHighlight] = useState(0);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const selected = useMemo(
    () => options.find((o) => o.value === value) || null,
    [options, value],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter(
      (o) =>
        o.label.toLowerCase().includes(q) ||
        (o.subLabel?.toLowerCase().includes(q) ?? false),
    );
  }, [options, query]);

  useEffect(() => {
    if (!open) return;
    const onDocClick = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [open]);

  useEffect(() => {
    setHighlight(0);
  }, [query, open]);

  const displayValue = open ? query : selected?.label ?? "";

  const choose = (opt: SearchableOption) => {
    onChange(opt.value);
    setOpen(false);
    setQuery("");
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!open) setOpen(true);
      else setHighlight((h) => Math.min(h + 1, filtered.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlight((h) => Math.max(h - 1, 0));
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (open && filtered[highlight]) choose(filtered[highlight]);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  return (
    <div ref={wrapperRef} className="relative">
      <input
        ref={inputRef}
        type="text"
        value={displayValue}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
          if (value) onChange(""); // clear stale selection when user types
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKeyDown}
        placeholder={selected ? selected.label : placeholder}
        aria-label={ariaLabel}
        className="w-full border border-input bg-background rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-300 outline-none"
      />

      {open && (
        <div className="absolute z-20 mt-1 w-full bg-card border border-border rounded-lg shadow-lg max-h-60 overflow-auto">
          {loading ? (
            <div className="p-3 text-sm text-muted-foreground text-center">
              <span className="animate-spin inline-block w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full mr-2" />
              กำลังโหลด...
            </div>
          ) : filtered.length === 0 ? (
            <div className="p-3 text-sm text-muted-foreground text-center">{emptyText}</div>
          ) : (
            filtered.map((opt, i) => (
              <button
                key={opt.value}
                type="button"
                onMouseEnter={() => setHighlight(i)}
                onClick={() => choose(opt)}
                className={`w-full text-left px-3 py-2 text-sm transition-colors ${
                  i === highlight ? "bg-indigo-50 dark:bg-indigo-950/40" : "hover:bg-muted/50"
                }`}
              >
                <div className="font-medium text-foreground">{opt.label}</div>
                {opt.subLabel && (
                  <div className="text-xs text-muted-foreground truncate">{opt.subLabel}</div>
                )}
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}
