import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";

export type ActivePlugin = "kru" | "paper" | null;

interface UIState {
  sidebarOpen: boolean;
  theme: "light" | "dark" | "system";
  language: string;
  notificationsEnabled: boolean;
  soundEnabled: boolean;
  density: "comfortable" | "compact" | "spacious";
  currentView: string;
  breadcrumbs: Array<{ label: string; path: string }>;
  activePlugin: ActivePlugin;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  setTheme: (theme: "light" | "dark" | "system") => void;
  setLanguage: (language: string) => void;
  setNotificationsEnabled: (enabled: boolean) => void;
  setSoundEnabled: (enabled: boolean) => void;
  setDensity: (density: "comfortable" | "compact" | "spacious") => void;
  setCurrentView: (view: string) => void;
  setBreadcrumbs: (breadcrumbs: Array<{ label: string; path: string }>) => void;
  addBreadcrumb: (breadcrumb: { label: string; path: string }) => void;
  setActivePlugin: (plugin: ActivePlugin) => void;
}

export const useUIStore = create<UIState>()(
  devtools(
    persist(
      (set) => ({
        sidebarOpen: true,
        theme: "system",
        language: "en",
        notificationsEnabled: true,
        soundEnabled: false,
        density: "comfortable",
        currentView: "dashboard",
        breadcrumbs: [],
        activePlugin: null,

        toggleSidebar: () => {
          set((state) => ({ sidebarOpen: !state.sidebarOpen }));
        },

        setSidebarOpen: (open: boolean) => {
          set({ sidebarOpen: open });
        },

        setTheme: (theme: "light" | "dark" | "system") => {
          set({ theme });
        },

        setLanguage: (language: string) => {
          set({ language });
        },

        setNotificationsEnabled: (enabled: boolean) => {
          set({ notificationsEnabled: enabled });
        },

        setSoundEnabled: (enabled: boolean) => {
          set({ soundEnabled: enabled });
        },

        setDensity: (density: "comfortable" | "compact" | "spacious") => {
          set({ density });
        },

        setCurrentView: (view: string) => {
          set({ currentView: view });
        },

        setBreadcrumbs: (breadcrumbs: Array<{ label: string; path: string }>) => {
          set({ breadcrumbs });
        },

        addBreadcrumb: (breadcrumb: { label: string; path: string }) => {
          set((state) => ({
            breadcrumbs: [...state.breadcrumbs, breadcrumb],
          }));
        },

        setActivePlugin: (plugin: ActivePlugin) => {
          set({ activePlugin: plugin });
        },
      }),
      {
        name: "sro-app-ui",
        partialize: (state) => ({
          theme: state.theme,
          language: state.language,
          notificationsEnabled: state.notificationsEnabled,
          soundEnabled: state.soundEnabled,
          density: state.density,
          activePlugin: state.activePlugin,
        }),
      }
    ),
    { name: "UI Store" }
  )
);

// Selectors for selective subscriptions
export const selectSidebarOpen = (state: UIState) => state.sidebarOpen;
export const selectTheme = (state: UIState) => state.theme;
export const selectDensity = (state: UIState) => state.density;
export const selectBreadcrumbs = (state: UIState) => state.breadcrumbs;
