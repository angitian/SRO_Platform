// Performance monitoring utilities

export interface PerformanceMetric {
  name: string;
  value: number;
  timestamp: number;
}

export class PerformanceMonitor {
  private metrics: PerformanceMetric[] = [];
  private observers: PerformanceObserver[];

  constructor() {
    this.observers = [];
    this.setupObservers();
  }

  private setupObservers() {
    // Core Web Vitals
    if (typeof window !== "undefined" && "PerformanceObserver" in window) {
      // LCP (Largest Contentful Paint)
      const lcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const lastEntry = entries[entries.length - 1] as any;
        this.recordMetric("LCP", lastEntry.startTime);
      });
      lcpObserver.observe({ entryTypes: ["largest-contentful-paint"] });
      this.observers.push(lcpObserver);

      // FID (First Input Delay)
      const fidObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        for (const entry of entries) {
          this.recordMetric("FID", (entry as any).processingStart - entry.startTime);
        }
      });
      fidObserver.observe({ entryTypes: ["first-input"] });
      this.observers.push(fidObserver);

      // CLS (Cumulative Layout Shift)
      const clsObserver = new PerformanceObserver((list) => {
        let clsValue = 0;
        for (const entry of list.getEntries()) {
          clsValue += (entry as any).value;
        }
        this.recordMetric("CLS", clsValue);
      });
      clsObserver.observe({ entryTypes: ["layout-shift"] });
      this.observers.push(clsObserver);

      // FCP (First Contentful Paint)
      const fcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const fcpEntry = entries.find((entry) => entry.name === "first-contentful-paint");
        if (fcpEntry) {
          this.recordMetric("FCP", fcpEntry.startTime);
        }
      });
      fcpObserver.observe({ entryTypes: ["paint"] });
      this.observers.push(fcpObserver);
    }
  }

  recordMetric(name: string, value: number): void {
    const metric: PerformanceMetric = {
      name,
      value,
      timestamp: Date.now(),
    };
    this.metrics.push(metric);

    // Send to analytics service
    this.sendToAnalytics(metric);
  }

  private sendToAnalytics(metric: PerformanceMetric): void {
    // Implement analytics integration here
    if (typeof window !== "undefined" && (window as any).gtag) {
      (window as any).gtag("event", "timing_complete", {
        name: metric.name,
        value: Math.round(metric.value),
        event_category: "Web Vitals",
      });
    }
  }

  getMetrics(): PerformanceMetric[] {
    return this.metrics;
  }

  getMetric(name: string): PerformanceMetric | undefined {
    return this.metrics.find((m) => m.name === name);
  }

  clearMetrics(): void {
    this.metrics = [];
  }

  disconnect(): void {
    this.observers.forEach((observer) => observer.disconnect());
  }
}

// Global performance monitor instance (lazy initialization)
let performanceMonitorInstance: PerformanceMonitor | null = null;

export const performanceMonitor = {
  get instance(): PerformanceMonitor {
    if (!performanceMonitorInstance) {
      performanceMonitorInstance = new PerformanceMonitor();
    }
    return performanceMonitorInstance;
  },

  recordMetric(name: string, value: number): void {
    this.instance.recordMetric(name, value);
  },

  getMetrics(): PerformanceMetric[] {
    return this.instance.getMetrics();
  },

  getMetric(name: string): PerformanceMetric | undefined {
    return this.instance.getMetric(name);
  },

  clearMetrics(): void {
    this.instance.clearMetrics();
  },

  disconnect(): void {
    if (performanceMonitorInstance) {
      performanceMonitorInstance.disconnect();
      performanceMonitorInstance = null;
    }
  },
};

// Custom timing utilities
export function measurePerformance<T>(
  name: string,
  fn: () => T
): T {
  const start = performance.now();
  const result = fn();
  const end = performance.now();
  performanceMonitor.recordMetric(name, end - start);
  return result;
}

export async function measureAsyncPerformance<T>(
  name: string,
  fn: () => Promise<T>
): Promise<T> {
  const start = performance.now();
  const result = await fn();
  const end = performance.now();
  performanceMonitor.recordMetric(name, end - start);
  return result;
}
