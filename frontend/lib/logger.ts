const isDev = process.env.NODE_ENV !== "production";

export const logger = {
  log: (...args: unknown[]) => {
    if (isDev) {
      console.log(...args);
    }
  },
  warn: (...args: unknown[]) => {
    if (isDev) {
      console.warn(...args);
    }
  },
  error: (...args: unknown[]) => {
    console.error(...args);
    // Send to error tracking in production
    if (typeof window !== "undefined") {
      const errorMessage = args[0] instanceof Error ? args[0].message : String(args[0]);
      const stack = args[0] instanceof Error ? args[0].stack : undefined;
      
      // Lazy import error tracker to avoid circular dependencies
      import("./performance/error-tracking").then(({ errorTracker }) => {
        errorTracker.logError({
          message: errorMessage,
          stack,
          additionalInfo: args.length > 1 ? { details: args.slice(1) } : undefined,
        });
      }).catch(() => {
        // Silently fail if error tracking module is not available
      });
    }
  },
  info: (...args: unknown[]) => {
    if (isDev) {
      console.info(...args);
    }
  },
  debug: (...args: unknown[]) => {
    if (isDev && process.env.DEBUG === "true") {
      console.debug(...args);
    }
  },
};
