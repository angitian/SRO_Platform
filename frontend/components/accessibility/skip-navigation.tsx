"use client";

import { useEffect, useState } from "react";

export function SkipNavigation() {
  const [isFocused, setIsFocused] = useState(false);

  return (
    <>
      <a
        href="#main-content"
        className={`
          fixed top-4 left-4 z-[9999] px-4 py-2 bg-primary text-primary-foreground
          rounded-md font-medium transition-all duration-200
          ${isFocused ? "translate-y-0 opacity-100" : "-translate-y-full opacity-0"}
          focus:translate-y-0 focus:opacity-100 focus:outline-none focus:ring-2 focus:ring-ring
        `}
        onFocus={() => setIsFocused(true)}
        onBlur={() => setIsFocused(false)}
      >
        Skip to main content
      </a>
      <div id="main-content" tabIndex={-1} />
    </>
  );
}
