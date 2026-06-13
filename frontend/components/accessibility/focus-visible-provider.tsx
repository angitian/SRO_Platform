"use client";

import { useEffect } from "react";

export function FocusVisibleProvider() {
  useEffect(() => {
    let isUsingMouse = false;

    const handleMouseDown = () => {
      isUsingMouse = true;
      document.body.classList.remove("focus-visible");
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Tab") {
        isUsingMouse = false;
        document.body.classList.add("focus-visible");
      }
    };

    const handleFocusIn = (e: FocusEvent) => {
      if (isUsingMouse) {
        (e.target as HTMLElement).classList.remove("focus-visible");
      } else {
        (e.target as HTMLElement).classList.add("focus-visible");
      }
    };

    document.addEventListener("mousedown", handleMouseDown);
    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("focusin", handleFocusIn);

    return () => {
      document.removeEventListener("mousedown", handleMouseDown);
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("focusin", handleFocusIn);
    };
  }, []);

  return null;
}
