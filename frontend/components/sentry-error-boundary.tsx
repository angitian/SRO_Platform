"use client";

/**
 * Sentry Error Boundary (Phase 3.1)
 *
 * Wraps the app in a Sentry error boundary when @sentry/react is installed.
 * Falls back to a plain React error boundary with a user-friendly fallback UI
 * when Sentry is not configured.
 */

import React, { Component, ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

// Try to load Sentry's ErrorBoundary dynamically. If not available, we use
// our own class-based boundary below.
let SentryErrorBoundaryComponent: React.ComponentType<{ children: ReactNode; fallback?: ReactNode }> | null = null;

try {
  // Use eval to avoid a hard TypeScript dependency on @sentry/react.
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const Sentry: any = (eval("require") as typeof require)("@sentry/react");
  if (Sentry?.ErrorBoundary) {
    SentryErrorBoundaryComponent = Sentry.ErrorBoundary;
  }
} catch {
  // @sentry/react not installed — use fallback boundary.
}

class FallbackErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    console.error("[ErrorBoundary]", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-background p-6">
          <div className="max-w-md text-center">
            <h1 className="text-xl font-bold text-foreground">
              เกิดข้อผิดพลาด
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              แอปพลิเคชันพบข้อผิดพลาดที่ไม่คาดคิด กรุณารีเฟรชหน้าเพจ
            </p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-4 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
            >
              รีเฟรชหน้า
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export function SentryErrorBoundary({ children }: Props) {
  if (SentryErrorBoundaryComponent) {
    const SentryEB = SentryErrorBoundaryComponent;
    return (
      <SentryEB
        fallback={
          <div className="flex min-h-screen items-center justify-center bg-background p-6">
            <div className="max-w-md text-center">
              <h1 className="text-xl font-bold text-foreground">เกิดข้อผิดพลาด</h1>
              <p className="mt-2 text-sm text-muted-foreground">
                แอปพลิเคชันพบข้อผิดพลาดที่ไม่คาดคิด กรุณารีเฟรชหน้าเพจ
              </p>
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="mt-4 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                รีเฟรชหน้า
              </button>
            </div>
          </div>
        }
      >
        {children}
      </SentryEB>
    );
  }
  return <FallbackErrorBoundary>{children}</FallbackErrorBoundary>;
}
