"use client";

/**
 * AppModeProvider — โหมดการใช้งานแอป (SCHOOL | STANDALONE) — frontend-only
 * model (backend ไม่มี role standalone_user — ADR-0019).
 *
 * ค่าเริ่มต้น: ครูที่มี teacher profile + school_id → SCHOOL, ไม่มี → STANDALONE.
 * ผู้ใช้สลับเองได้ (AppHeader ModeSwitcher) — persist ที่ localStorage["sro-app-mode"].
 *
 * re-infer: profile อาจโหลดทีหลัง (AppHeader fetch /teacher-profile/me แบบ async)
 * — เมื่อ profile พร้อม (ผ่าน refreshProfile) โหมดจะอัปเดตเป็น SCHOOL อัตโนมัติ
 * แต่เคารพตัวเลือกที่ผู้ใช้เลือกเอง (มี sro-app-mode ใน localStorage)
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useAuthStore, selectEffectiveRole } from "@/lib/store/auth-store";
import {
  ACADEMIC_YEAR_DEFAULT,
  TERM_DEFAULT,
  type AppContextState,
  type AppMode,
} from "@/types/app-context";

const STORAGE_KEY = "sro-app-mode";

interface TeacherProfileShape {
  school_id?: string | null;
  school_name?: string | null;
}

function readTeacherProfile(): TeacherProfileShape {
  if (typeof window === "undefined") return {};
  try {
    const raw = localStorage.getItem("kru_teacher_profile");
    return raw ? (JSON.parse(raw) as TeacherProfileShape) : {};
  } catch {
    return {};
  }
}

function readPersistedMode(): AppMode | null {
  if (typeof window === "undefined") return null;
  const v = localStorage.getItem(STORAGE_KEY);
  return v === "SCHOOL" || v === "STANDALONE" ? v : null;
}

function inferMode(profile: TeacherProfileShape, persisted: AppMode | null): AppMode {
  if (persisted) return persisted;
  return profile.school_id ? "SCHOOL" : "STANDALONE";
}

const AppModeContext = createContext<AppContextState | null>(null);

export function AppModeProvider({ children }: { children: ReactNode }) {
  const userRole = useAuthStore(selectEffectiveRole);
  const [profile, setProfile] = useState<TeacherProfileShape>({});
  const [currentMode, setCurrentModeState] = useState<AppMode>(() =>
    inferMode(readTeacherProfile(), readPersistedMode())
  );

  // Re-read profile + re-infer โหมด (เฉพาะเมื่อ user ยังไม่เลือกเอง)
  const refreshProfile = useCallback(() => {
    const p = readTeacherProfile();
    setProfile(p);
    setCurrentModeState((prev) => {
      const persisted = readPersistedMode();
      if (persisted) return prev; // user เลือกโหมดเองแล้ว — เคารพ
      return inferMode(p, null);
    });
  }, []);

  // 1) mount — profile อาจถูกเขียนแล้วโดย AppShell/Auth
  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  // 2) login/logout — user เปลี่ยน → re-infer (profile อาจถูกเขียนทีหลัง AppHeader)
  //    และล้างโหมดที่ persist ค้างจากเซสชันก่อน (STANDALONE ที่ค้าง = สาเหตุ
  //    "การ์ด School License ล็อกทุกสิทธิ์" — Fix ADR-0020 follow-up)
  const userId = useAuthStore((s) => s.user?.id);
  const prevUserIdRef = useRef<string | null>(null);
  useEffect(() => {
    const currentId = userId ?? null;
    if (prevUserIdRef.current !== currentId) {
      prevUserIdRef.current = currentId;
      if (currentId) {
        try {
          localStorage.removeItem(STORAGE_KEY);
        } catch {
          // ignore storage errors (private mode etc.)
        }
      }
    }
    refreshProfile();
  }, [userId, refreshProfile]);

  // 3) storage event — profile/mode เปลี่ยนจาก tab อื่น
  useEffect(() => {
    window.addEventListener("storage", refreshProfile);
    return () => window.removeEventListener("storage", refreshProfile);
  }, [refreshProfile]);

  const setMode = useCallback((mode: AppMode) => {
    setCurrentModeState(mode);
    try {
      localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      // ignore storage errors (private mode etc.)
    }
  }, []);

  const value = useMemo<AppContextState>(
    () => ({
      currentMode,
      schoolId: profile.school_id ?? null,
      schoolName: profile.school_name ?? null,
      academicYear: ACADEMIC_YEAR_DEFAULT,
      term: TERM_DEFAULT,
      userRole,
      setMode,
      refreshProfile,
    }),
    [currentMode, profile.school_id, profile.school_name, userRole, setMode, refreshProfile]
  );

  return <AppModeContext.Provider value={value}>{children}</AppModeContext.Provider>;
}

export function useAppMode(): AppContextState {
  const ctx = useContext(AppModeContext);
  if (!ctx) throw new Error("useAppMode ต้องใช้ภายใน <AppModeProvider>");
  return ctx;
}
