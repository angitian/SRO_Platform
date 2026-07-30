"use client";

import { useFontSize } from "./font-size-provider";

export function useChartFont() {
  const { contentScaleValue } = useFontSize();
  const chartFont = (base: number) => Math.round(base * contentScaleValue);
  return { chartFont, contentScaleValue };
}
