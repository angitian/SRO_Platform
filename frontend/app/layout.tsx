import type { Metadata } from "next";
import "./globals.css";
import { LocaleProvider } from "@/lib/i18n/locale-provider";
import { FocusVisibleProvider } from "@/components/accessibility/focus-visible-provider";
import { SkipNavigation } from "@/components/accessibility/skip-navigation";
import { WebVitalsReporter } from "@/lib/performance/web-vitals";
import { ServiceWorkerRegister } from "@/components/service-worker-register";
import { AppShell } from "@/components/layout/app-shell";

export const metadata: Metadata = {
  title: "SRO App - Intelligent Multi-Agent System",
  description: "SRO extraction with AI debate system",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="th" suppressHydrationWarning>
      <body className="min-h-screen bg-background antialiased">
        <FocusVisibleProvider />
        <SkipNavigation />
        <LocaleProvider>
          <AppShell>{children}</AppShell>
        </LocaleProvider>
        <WebVitalsReporter />
        <ServiceWorkerRegister />
      </body>
    </html>
  );
}
