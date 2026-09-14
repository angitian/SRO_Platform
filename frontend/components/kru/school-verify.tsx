"use client";

import { useEffect, useRef, useState } from "react";
import { postgresApi } from "@/lib/api";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import type { SchoolSuggestion } from "./school-search";

interface SchoolVerifyProps {
  /** รหัสสถานศึกษา 10 หลักที่ต้องการตรวจสอบ */
  schoolId: string;
  /** โรงเรียนที่เลือกจาก autocomplete แล้ว (ข้ามการเรียก API ซ้ำ) */
  presetSchool?: SchoolSuggestion | null;
  /** ผลตรวจสอบ: null = ไม่พบ, SchoolSuggestion = พบ */
  onVerified?: (school: SchoolSuggestion | null) => void;
}

type VerifyState = "idle" | "checking" | "found" | "not_found" | "error";

const DEBOUNCE_MS = 400;

export function SchoolVerify({ schoolId, presetSchool, onVerified }: SchoolVerifyProps) {
  const [state, setState] = useState<VerifyState>("idle");
  const [school, setSchool] = useState<SchoolSuggestion | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const requestSeqRef = useRef(0);

  const isTenDigits = /^\d{10}$/.test(schoolId);

  // When the school was picked from the autocomplete, the server already
  // validated it — show the result without an extra round-trip.
  useEffect(() => {
    if (presetSchool && presetSchool.code === schoolId) {
      if (timerRef.current) clearTimeout(timerRef.current);
      setSchool(presetSchool);
      setState("found");
      return;
    }
  }, [presetSchool, schoolId]);

  useEffect(() => {
    if (timerRef.current) clearTimeout(timerRef.current);
    // Preset (autocomplete) match is handled by the effect above — no API call.
    if (presetSchool && presetSchool.code === schoolId) {
      return;
    }
    if (!isTenDigits) {
      setState("idle");
      setSchool(null);
      return;
    }
    setState("checking");
    const seq = ++requestSeqRef.current;
    timerRef.current = setTimeout(async () => {
      try {
        const res = await postgresApi.get("/schools/verify", {
          params: { school_id: schoolId },
          headers: { "X-Cache": "false" },
        });
        if (seq !== requestSeqRef.current) return; // stale response
        const found = res.data?.found === true;
        const verified: SchoolSuggestion | null = found ? (res.data?.school ?? null) : null;
        setSchool(verified);
        setState(found ? "found" : "not_found");
        onVerified?.(verified);
      } catch (err) {
        if (seq !== requestSeqRef.current) return;
        console.error("School verify failed:", err);
        setState("error");
        onVerified?.(null);
      }
    }, DEBOUNCE_MS);

    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [schoolId, isTenDigits, presetSchool]);

  if (state === "idle") return null;
  if (state === "checking") {
    return (
      <p className="text-xs text-muted-foreground mt-1 flex items-center gap-1">
        <Loader2 className="w-3 h-3 animate-spin" /> กำลังตรวจสอบรหัสสถานศึกษา...
      </p>
    );
  }
  if (state === "error") {
    return (
      <p className="text-xs text-amber-600 mt-1 flex items-center gap-1">
        <AlertCircle className="w-3 h-3" /> ไม่สามารถตรวจสอบได้ในขณะนี้ กรุณาลองอีกครั้ง
      </p>
    );
  }
  if (state === "found" && school) {
    return (
      <p className="text-xs text-emerald-600 dark:text-emerald-400 mt-1 flex items-start gap-1">
        <CheckCircle2 className="w-3 h-3 mt-0.5 shrink-0" />
        <span>
          ตรงกับข้อมูลกระทรวงศึกษาธิการ (MOE 2568):{" "}
          <strong>{school.name}</strong>
          {school.department_name ? ` (${school.department_name})` : ""}
          {school.province ? ` · ${school.province}` : ""}
        </span>
      </p>
    );
  }
  // not_found
  return (
    <p className="text-xs text-amber-600 dark:text-amber-400 mt-1 flex items-start gap-1">
      <AlertCircle className="w-3 h-3 mt-0.5 shrink-0" />
      <span>
        ไม่พบรหัสนี้ในข้อมูล MOE 2568 — ตรวจสอบอีกครั้ง หรือค้นหาจากคลังข้อมูลสถิติ สพฐ. (Power BI)
      </span>
    </p>
  );
}
