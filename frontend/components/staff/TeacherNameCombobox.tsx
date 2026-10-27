"use client";

// TeacherNameCombobox — ช่องพิมพ์ชื่อครูพร้อมระบบเดาชื่อครู (autocomplete)
// เดาจากทะเบียนครูของโรงเรียนที่โหลดมาแล้ว (client-side, ไม่เรียก API เพิ่ม)
// เลือกครูเดิม → onSelect ส่งครูทั้งตัวกลับ (parent เติมฟอร์มอัตโนมัติได้)
// พิมพ์ชื่อไม่ตรงใคร → allowNew=true แสดง hint "ครูใหม่", allowNew=false เตือนให้เลือกจากทะเบียน
import { useMemo, useState } from "react";
import { TeacherRosterItem } from "@/types/staff-assignment";
import { cn } from "@/lib/utils";

const norm = (s: string | null | undefined) => (s ?? "").trim().toLowerCase();

interface TeacherNameComboboxProps {
  teachers: TeacherRosterItem[];
  value: string;
  onChange: (name: string) => void;
  /** fired เฉพาะเมื่อผู้ใช้คลิก/เลือกรายการจาก dropdown (ไม่ใช่การพิมพ์) */
  onSelect?: (teacher: TeacherRosterItem) => void;
  placeholder?: string;
  /** เพิ่ม class ที่ wrapper (คุมความกว้าง เช่น w-48) */
  className?: string;
  /** เพิ่ม class ที่ input โดยตรง */
  inputClassName?: string;
  /** true = อนุญาตชื่อใหม่ (แสดง hint ครูใหม่) · false = ต้องเลือกครูที่มีในทะเบียนเท่านั้น */
  allowNew?: boolean;
  disabled?: boolean;
}

export default function TeacherNameCombobox({
  teachers,
  value,
  onChange,
  onSelect,
  placeholder,
  className,
  inputClassName,
  allowNew = true,
  disabled,
}: TeacherNameComboboxProps) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);

  const options = useMemo(() => {
    const q = norm(value);
    const list = q
      ? teachers.filter(
          (t) =>
            norm(t.full_name).includes(q) ||
            norm(t.first_name).includes(q) ||
            norm(t.last_name).includes(q) ||
            norm(`${t.title ?? ""} ${t.full_name}`).includes(q)
        )
      : teachers;
    return list.slice(0, 8);
  }, [teachers, value]);

  /** ชื่อตรงกับครูในทะเบียนพอดี (exact match) — ใช้แสดง hint + parent resolve code */
  const exact = useMemo(
    () => teachers.find((t) => norm(t.full_name) === norm(value)) ?? null,
    [teachers, value]
  );

  const pick = (t: TeacherRosterItem) => {
    onChange(t.full_name);
    onSelect?.(t);
    setOpen(false);
    setActive(-1);
  };

  return (
    <div className={cn("relative", className)}>
      <input
        type="text"
        autoComplete="off"
        className={cn(
          "flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring",
          inputClassName
        )}
        value={value}
        placeholder={placeholder}
        disabled={disabled}
        onFocus={() => setOpen(true)}
        onChange={(e) => {
          onChange(e.target.value);
          setOpen(true);
          setActive(-1);
        }}
        onBlur={() => setTimeout(() => setOpen(false), 120)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setOpen(true);
            setActive((i) => Math.min(i + 1, options.length - 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setActive((i) => Math.max(i - 1, 0));
          } else if (e.key === "Enter") {
            if (open && active >= 0 && options[active]) {
              e.preventDefault();
              pick(options[active]!);
            }
          } else if (e.key === "Escape") {
            setOpen(false);
            setActive(-1);
          }
        }}
      />
      {open && options.length > 0 && (
        <ul className="absolute left-0 top-full z-50 mt-1 max-h-56 w-full min-w-56 overflow-y-auto rounded-md border bg-white py-1 text-sm shadow-md dark:bg-card">
          {options.map((t, i) => (
            <li key={t.id}>
              <button
                type="button"
                className={cn(
                  "flex w-full items-center gap-2 px-3 py-1.5 text-left hover:bg-muted",
                  i === active && "bg-muted"
                )}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => pick(t)}
              >
                <span className="flex-1 truncate">
                  {t.title ? `${t.title} ` : ""}
                  {t.full_name}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {value.trim().length >= 3 && !exact && (
        <p className="mt-1 text-xs text-muted-foreground">
          {allowNew
            ? "ครูใหม่ — บันทึกแล้วระบบจะสร้างทะเบียนครูให้ใหม่"
            : "ไม่พบชื่อนี้ในทะเบียนครู — เลือกจากรายชื่อที่มีอยู่"}
        </p>
      )}
    </div>
  );
}
