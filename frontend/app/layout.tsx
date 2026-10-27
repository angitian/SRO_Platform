import type { Metadata } from "next";
import { Prompt, Inter } from "next/font/google";
import "./globals.css";
import { LocaleProvider } from "@/lib/i18n/locale-provider";
import { FocusVisibleProvider } from "@/components/accessibility/focus-visible-provider";
import { SkipNavigation } from "@/components/accessibility/skip-navigation";
import { WebVitalsReporter } from "@/lib/performance/web-vitals";
import { ServiceWorkerRegister } from "@/components/service-worker-register";
import { FontSizeProvider } from "@/lib/accessibility/font-size-provider";
import { AppShell } from "@/components/layout/AppShell";
import { AppModeProvider } from "@/lib/context/app-mode-context";
import { AdminSchoolProvider } from "@/lib/context/admin-school-context";
import { GoogleAuthProvider } from "@/components/providers/google-auth-provider";
import SessionTimeoutWarning from "@/components/SessionTimeoutWarning";
import { SentryErrorBoundary } from "@/components/sentry-error-boundary";
import { ToastProvider } from "@/components/shared/toast-provider";

const prompt = Prompt({
  subsets: ["latin", "thai"],
  weight: ["300", "400", "500", "600", "700"],
  variable: "--font-prompt",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "SRO Platform - Intelligent Multi-Agent System",
  description: "SRO extraction with AI debate system",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="th" suppressHydrationWarning className={`${prompt.variable} ${inter.variable}`}>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `(function(){try{var s=localStorage.getItem('sro-app-ui');if(s){var d=JSON.parse(s);var t=d.state.theme;var dark=t==='dark'||(t==='system'&&window.matchMedia('(prefers-color-scheme: dark)').matches);if(dark)document.documentElement.classList.add('dark');}}catch(e){}})();`,
          }}
        />
      </head>
      <body className="min-h-screen bg-background font-sans antialiased">
        <SentryErrorBoundary>
          <FocusVisibleProvider />
          <SkipNavigation />
          <LocaleProvider>
            <FontSizeProvider>
              <GoogleAuthProvider>
                <AppModeProvider>
                  <AdminSchoolProvider>
                    <AppShell>{children}</AppShell>
                  </AdminSchoolProvider>
                </AppModeProvider>
              </GoogleAuthProvider>
            </FontSizeProvider>
          </LocaleProvider>
          <ToastProvider />
          <WebVitalsReporter />
          <ServiceWorkerRegister />
          <SessionTimeoutWarning />
        </SentryErrorBoundary>
      </body>
    </html>
  );
}
