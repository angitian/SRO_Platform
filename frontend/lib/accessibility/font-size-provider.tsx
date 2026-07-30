"use client";

import React, { createContext, useContext, useEffect, useState, ReactNode } from "react";

export type ScaleLevel = "normal" | "large" | "extra";

export const scaleValues: Record<ScaleLevel, number> = {
  normal: 1.0,
  large: 1.15,
  extra: 1.30,
};

interface FontSizeContextType {
  systemScale: ScaleLevel;
  contentScale: ScaleLevel;
  setSystemScale: (scale: ScaleLevel) => void;
  setContentScale: (scale: ScaleLevel) => void;
  systemScaleValue: number;
  contentScaleValue: number;
}

const FontSizeContext = createContext<FontSizeContextType | undefined>(undefined);

export function FontSizeProvider({ children }: { children: ReactNode }) {
  const [systemScale, setSystemScaleState] = useState<ScaleLevel>("normal");
  const [contentScale, setContentScaleState] = useState<ScaleLevel>("normal");

  useEffect(() => {
    // Load from localStorage if available
    const savedSystem = localStorage.getItem("accessibility-system-scale") as ScaleLevel;
    const savedContent = localStorage.getItem("accessibility-content-scale") as ScaleLevel;

    if (savedSystem && scaleValues[savedSystem] !== undefined) {
      setSystemScaleState(savedSystem);
    }
    if (savedContent && scaleValues[savedContent] !== undefined) {
      setContentScaleState(savedContent);
    }
  }, []);

  const setSystemScale = (scale: ScaleLevel) => {
    setSystemScaleState(scale);
    localStorage.setItem("accessibility-system-scale", scale);
  };

  const setContentScale = (scale: ScaleLevel) => {
    setContentScaleState(scale);
    localStorage.setItem("accessibility-content-scale", scale);
  };

  return (
    <FontSizeContext.Provider
      value={{
        systemScale,
        contentScale,
        setSystemScale,
        setContentScale,
        systemScaleValue: scaleValues[systemScale],
        contentScaleValue: scaleValues[contentScale],
      }}
    >
      {children}
    </FontSizeContext.Provider>
  );
}

export function useFontSize() {
  const context = useContext(FontSizeContext);
  if (!context) {
    throw new Error("useFontSize must be used within a FontSizeProvider");
  }
  return context;
}
