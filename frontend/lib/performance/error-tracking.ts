// Error tracking and logging
//
// Phase 3.1: integrates Sentry SDK when NEXT_PUBLIC_SENTRY_DSN is set.
// Falls back to console + in-memory logs when Sentry is not configured or
// the @sentry/react package is not installed.

const SENTRY_DSN = process.env.NEXT_PUBLIC_SENTRY_DSN;
let sentryInitialized = false;

function tryInitSentry(): boolean {
  if (sentryInitialized || typeof window === "undefined") return false;
  if (!SENTRY_DSN) return false;
  try {
    // Use eval to avoid a hard TypeScript dependency on @sentry/react.
    // The package is optional — if not installed, we fall back to in-memory logs.
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const Sentry: any = (eval("require") as typeof require)("@sentry/react");
    if (!Sentry?.init) return false;
    Sentry.init({
      dsn: SENTRY_DSN,
      environment: process.env.NODE_ENV || "development",
      tracesSampleRate: 0.1,
      sendDefaultPii: false, // PDPA: never send PII
    });
    sentryInitialized = true;
    (window as any).Sentry = Sentry;
    return true;
  } catch {
    // @sentry/react not installed — fall back to in-memory logging.
    return false;
  }
}

// Attempt initialization on first import in the browser.
if (typeof window !== "undefined") {
  tryInitSentry();
}

export interface ErrorLog {
  message: string;
  stack?: string;
  timestamp: number;
  url: string;
  userAgent: string;
  userId?: string;
  additionalInfo?: Record<string, any>;
}

export class ErrorTracker {
  private errorLogs: ErrorLog[] = [];

  constructor() {
    if (typeof window !== "undefined") {
      this.setupGlobalErrorHandlers();
    }
  }

  private setupGlobalErrorHandlers() {
    // Unhandled errors
    window.addEventListener("error", (event) => {
      this.logError({
        message: event.message,
        stack: event.error?.stack,
        timestamp: Date.now(),
        url: window.location.href,
        userAgent: navigator.userAgent,
      });
    });

    // Unhandled promise rejections
    window.addEventListener("unhandledrejection", (event) => {
      this.logError({
        message: event.reason?.message || "Unhandled Promise Rejection",
        stack: event.reason?.stack,
        timestamp: Date.now(),
        url: window.location.href,
        userAgent: navigator.userAgent,
      });
    });
  }

  logError(error: Partial<ErrorLog>): void {
    const errorLog: ErrorLog = {
      message: error.message || "Unknown error",
      stack: error.stack,
      timestamp: error.timestamp || Date.now(),
      url: error.url || (typeof window !== "undefined" ? window.location.href : ""),
      userAgent: error.userAgent || (typeof window !== "undefined" ? navigator.userAgent : ""),
      userId: error.userId,
      additionalInfo: error.additionalInfo,
    };

    this.errorLogs.push(errorLog);

    // Send to error tracking service
    this.sendToErrorTrackingService(errorLog);

    // Log to console in development
    if (process.env.NODE_ENV === "development") {
      console.error("[Error Tracker]", errorLog);
    }
  }

  private sendToErrorTrackingService(errorLog: ErrorLog): void {
    // Implement error tracking service integration (e.g., Sentry, LogRocket)
    if (typeof window !== "undefined" && (window as any).Sentry) {
      (window as any).Sentry.captureException(new Error(errorLog.message), {
        extra: errorLog,
      });
    }
  }

  getErrorLogs(): ErrorLog[] {
    return this.errorLogs;
  }

  clearLogs(): void {
    this.errorLogs = [];
  }
}

// Global error tracker instance (lazy initialization)
let errorTrackerInstance: ErrorTracker | null = null;

export const errorTracker = {
  get instance(): ErrorTracker {
    if (!errorTrackerInstance) {
      errorTrackerInstance = new ErrorTracker();
    }
    return errorTrackerInstance;
  },

  logError(error: Partial<ErrorLog>): void {
    this.instance.logError(error);
  },

  getErrorLogs(): ErrorLog[] {
    return this.instance.getErrorLogs();
  },

  clearLogs(): void {
    this.instance.clearLogs();
  },
};

// Convenience function to track errors
export function trackError(
  error: Error | string,
  additionalInfo?: Record<string, any>
): void {
  if (typeof error === "string") {
    errorTracker.logError({ message: error, additionalInfo });
  } else {
    errorTracker.logError({
      message: error.message,
      stack: error.stack,
      additionalInfo,
    });
  }
}
