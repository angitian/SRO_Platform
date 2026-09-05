"use client";

import { useEffect } from "react";

export function WebVitalsReporter() {
  useEffect(() => {
    if (typeof window === "undefined" || !("PerformanceObserver" in window)) {
      return;
    }

    // Report Web Vitals to analytics
    const reportWebVital = (metric: any) => {
      const value = metric.value;
      const name = metric.name;

      // Send to Google Analytics
      if ((window as any).gtag) {
        (window as any).gtag("event", name, {
          value: Math.round(name === "CLS" ? value * 1000 : value),
          event_label: metric.id,
          non_interaction: true,
        });
      }

      // Send to custom analytics
      console.log(`[Web Vital] ${name}:`, value);
    };

    // Observe Core Web Vitals
    try {
      // LCP
      const lcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const lastEntry = entries[entries.length - 1];
        if (!lastEntry) return;
        reportWebVital({
          name: "LCP",
          value: lastEntry.startTime,
          id: `lcp-${Date.now()}`,
        });
      });
      lcpObserver.observe({ entryTypes: ["largest-contentful-paint"] });

      // FID
      const fidObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        for (const entry of entries) {
          reportWebVital({
            name: "FID",
            value: (entry as any).processingStart - entry.startTime,
            id: `fid-${Date.now()}`,
          });
        }
      });
      fidObserver.observe({ entryTypes: ["first-input"] });

      // CLS
      const clsObserver = new PerformanceObserver((list) => {
        let clsValue = 0;
        for (const entry of list.getEntries()) {
          clsValue += (entry as any).value;
        }
        reportWebVital({
          name: "CLS",
          value: clsValue,
          id: `cls-${Date.now()}`,
        });
      });
      clsObserver.observe({ entryTypes: ["layout-shift"] });

      return () => {
        lcpObserver.disconnect();
        fidObserver.disconnect();
        clsObserver.disconnect();
      };
    } catch (error) {
      console.error("Error observing Web Vitals:", error);
    }
  }, []);

  return null;
}
