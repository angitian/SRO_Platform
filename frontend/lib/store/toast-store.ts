"use client";

import { create } from "zustand";

// ── Types ────────────────────────────────────────────────────────────────────
export type ToastType = "info" | "success" | "warning" | "error";

export interface Toast {
  id: string;
  type: ToastType;
  title: string;
  message: string;
  duration?: number; // 0 = persistent (no auto-dismiss)
  action?: {
    label: string;
    onClick: () => void;
  };
}

interface ToastState {
  toasts: Toast[];
  addToast: (toast: Omit<Toast, "id">) => string;
  removeToast: (id: string) => void;
  clearAll: () => void;
}

// ── Store ────────────────────────────────────────────────────────────────────
export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  addToast: (toast) => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    set((state) => ({
      toasts: [...state.toasts, { ...toast, id }],
    }));
    return id;
  },
  removeToast: (id) => {
    set((state) => ({
      toasts: state.toasts.filter((t) => t.id !== id),
    }));
  },
  clearAll: () => set({ toasts: [] }),
}));

// ── Convenience helpers (can be called from anywhere) ────────────────────────
export const toast = {
  success: (title: string, message: string, duration = 5000) =>
    useToastStore.getState().addToast({ type: "success", title, message, duration }),
  error: (title: string, message: string, duration = 0) =>
    useToastStore.getState().addToast({ type: "error", title, message, duration }),
  warning: (title: string, message: string, duration = 7000) =>
    useToastStore.getState().addToast({ type: "warning", title, message, duration }),
  info: (title: string, message: string, duration = 5000) =>
    useToastStore.getState().addToast({ type: "info", title, message, duration }),
  withAction: (
    type: ToastType,
    title: string,
    message: string,
    action: { label: string; onClick: () => void },
    duration = 0
  ) =>
    useToastStore.getState().addToast({ type, title, message, action, duration }),
};

// ── Error mapping helpers (per-failure-mode) ─────────────────────────────────
// Maps backend error responses to user-friendly Thai messages with actionable advice.
export function mapApiErrorToToast(err: any): { title: string; message: string } {
  const status = err?.response?.status;
  const detail = err?.response?.data?.detail || err?.message || "";
  const detailStr = String(detail).toLowerCase();

  // Network / offline
  if (!err?.response || status === 0 || err?.code === "ERR_NETWORK") {
    return {
      title: "ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์",
      message: "ตรวจสอบการเชื่อมต่ออินเทอร์เน็ตแล้วลองอีกครั้ง หรือระบบอาจออฟไลน์ชั่วคราว",
    };
  }

  // Auth
  if (status === 401) {
    return {
      title: "เซสชันหมดอายุ",
      message: "กรุณาเข้าสู่ระบบอีกครั้งเพื่อใช้งานต่อ",
    };
  }
  if (status === 403) {
    return {
      title: "ไม่มีสิทธิ์เข้าถึง",
      message: "บัญชีของคุณไม่มีสิทธิ์ดำเนินการนี้ หากคิดว่าเป็นข้อผิดพลาด กรุณาติดต่อผู้ดูแลระบบ",
    };
  }

  // File upload errors
  if (detailStr.includes("file too large") || detailStr.includes("oversized") || detailStr.includes("413")) {
    return {
      title: "ไฟล์ใหญ่เกินขีดจำกัด",
      message: "ขนาดไฟล์เกินกว่าที่ระบบรองรับ กรุณาบีบอัดไฟล์หรือแบ่งเป็นไฟล์ย่อยแล้วอัปโหลดใหม่",
    };
  }
  if (detailStr.includes("invalid file") || detailStr.includes("unsupported") || detailStr.includes("file type")) {
    return {
      title: "ประเภทไฟล์ไม่รองรับ",
      message: "ระบบรองรับเฉพาะไฟล์ .docx, .pdf, .xlsx, .csv กรุณาแปลงไฟล์แล้วลองใหม่",
    };
  }
  if (detailStr.includes("corrupt") || detailStr.includes("invalid docx") || detailStr.includes("invalid pdf")) {
    return {
      title: "ไฟล์เสียหรือเปิดไม่ได้",
      message: "ไฟล์อาจเสียหรือรูปแบบไม่ถูกต้อง ลองเปิดไฟล์บนคอมพิวเตอร์ก่อน หากเปิดได้ให้อัปโหลดใหม่",
    };
  }

  // LLM / extraction errors
  if (detailStr.includes("llm") || detailStr.includes("openai") || detailStr.includes("extraction failed")) {
    return {
      title: "สกัดข้อมูลด้วย AI ไม่สำเร็จ",
      message: "ระบบ AI ไม่สามารถสกัดข้อมูลจากเอกสารนี้ได้ คุณสามารถลองใหม่หรือแก้ไขด้วยตนเองได้",
    };
  }
  if (detailStr.includes("rate limit") || detailStr.includes("429")) {
    return {
      title: "ระบบ AI ใช้งานหนัก",
      message: "มีการร้องขอมากเกินไปในขณะนี้ กรุณารอ 1-2 นาทีแล้วลองใหม่",
    };
  }

  // Encryption / key errors
  if (detailStr.includes("key") && (detailStr.includes("not found") || detailStr.includes("missing"))) {
    return {
      title: "ไม่พบกุญแจเข้ารหัส",
      message: "กรุณานำเข้าหรือสร้างกุญแจเข้ารหัสที่หน้าจัดการ Encryption Keys ก่อนถอดรหัสชื่อนักเรียน",
    };
  }
  if (detailStr.includes("decrypt") || detailStr.includes("invalid key")) {
    return {
      title: "กุญแจเข้ารหัสไม่ถูกต้อง",
      message: "กุญแจที่นำเข้าไม่ตรงกับข้อมูลที่เข้ารหัสไว้ ตรวจสอบกุญแจและลองใหม่",
    };
  }

  // OBEC / curriculum
  if (detailStr.includes("obec") && detailStr.includes("not found")) {
    return {
      title: "ไม่พบมาตรฐาน OBEC ที่ตรงกัน",
      message: "ระบบไม่พบตัวชี้วัด/สายการเรียนที่ตรงกับแผนการสอนนี้ ตรวจสอบระดับชั้นและกลุ่มสาระ",
    };
  }

  // Duplicate
  if (detailStr.includes("duplicate") || detailStr.includes("already exists") || status === 409) {
    return {
      title: "ข้อมูลซ้ำ",
      message: "ไฟล์หรือข้อมูลนี้มีอยู่ในระบบแล้ว หากต้องการอัปเดต ให้ลบของเดิมก่อน",
    };
  }

  // Validation
  if (status === 422) {
    return {
      title: "ข้อมูลไม่ถูกต้อง",
      message: detailStr.slice(0, 200) || "กรุณาตรวจสอบข้อมูลที่กรอกและลองใหม่",
    };
  }

  // Server error
  if (status && status >= 500) {
    return {
      title: "ระบบขัดข้อง",
      message: "เซิร์ฟเวอร์มีปัญหาชั่วคราว กรุณารอสักครู่แล้วลองใหม่ หากยังไม่ได้ให้ติดต่อผู้ดูแล",
    };
  }

  // Generic fallback
  return {
    title: "เกิดข้อผิดพลาด",
    message: detailStr.slice(0, 200) || "กรุณาลองอีกครั้ง หากยังไม่ได้ให้ติดต่อผู้ดูแลระบบ",
  };
}

// Convenience: show a toast from a caught API error
export function showApiErrorToast(err: any) {
  const { title, message } = mapApiErrorToToast(err);
  toast.error(title, message);
}
