"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Eye, EyeOff, Loader2, LogIn, ShieldCheck, BarChart3, Target, Sparkles, User, Lock } from "lucide-react";
import { GoogleLogin } from "@react-oauth/google";
import { loginApi, googleLoginApi, saveAuthData, getRoleLandingPath } from "@/lib/auth";
import { useUIStore } from "@/lib/store/ui-store";
import { hydrateAuthStore } from "@/lib/store/auth-store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export default function LoginPage() {
  const router = useRouter();
  const { setActivePlugin } = useUIStore();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!identifier || !password) {
      setError("Please fill in all fields.");
      return;
    }

    setLoading(true);
    try {
      const data = await loginApi(identifier, password);
      saveAuthData(data);
      hydrateAuthStore(data);
      setActivePlugin(null);
      router.push(getRoleLandingPath(data.user?.role));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Login failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSuccess = async (credentialResponse: { credential?: string }) => {
    if (!credentialResponse.credential) {
      setError("Google sign-in did not return a valid credential.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await googleLoginApi(credentialResponse.credential);
      saveAuthData(data);
      hydrateAuthStore(data);
      setActivePlugin(null);
      router.push(getRoleLandingPath(data.user?.role));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Google Login failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-slate-50 dark:bg-slate-950">
      {/* Left Panel (Hero Section) */}
      <div className="relative hidden lg:flex flex-col justify-between p-12 bg-gradient-to-br from-slate-900 via-indigo-950 to-blue-900 text-white overflow-hidden">
        {/* Background Decorative Elements */}
        <div className="absolute -top-24 -left-24 w-96 h-96 bg-indigo-500/20 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -right-24 w-96 h-96 bg-blue-500/20 rounded-full blur-3xl pointer-events-none" />

        {/* Top Branding */}
        <div className="relative z-10 flex items-center space-x-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-blue-500 to-indigo-400 flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <span className="text-xl font-bold tracking-tight bg-gradient-to-r from-white via-slate-100 to-slate-300 bg-clip-text text-transparent">
              SRO Platform V2
            </span>
            <span className="text-xs text-indigo-300 block font-medium">Intelligent Multi-Agent System</span>
          </div>
        </div>

        {/* Hero Content */}
        <div className="relative z-10 max-w-xl space-y-8 my-auto py-12">
          <div className="space-y-4">
            <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-indigo-500/20 border border-indigo-400/30 text-indigo-200 text-xs font-semibold uppercase tracking-wider">
              <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
              <span>Educational Intelligence</span>
            </div>
            <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-5xl leading-tight">
              SRO ENGINE FOR EDUCATION
            </h1>
            <p className="text-base text-slate-300 leading-relaxed font-normal">
              Deterministic AI Platform ช่วยจัดการข้อมูลและลดงานเอกสารครู เปลี่ยนข้อมูลการเรียนรู้ให้กลายเป็น Insight ได้ในไม่กี่วินาที
            </p>
          </div>

          {/* Feature Highlights */}
          <div className="space-y-5 pt-2">
            <div className="flex items-start space-x-4 p-4 rounded-xl bg-white/5 border border-white/10 backdrop-blur-sm transition-all hover:bg-white/10">
              <div className="p-2.5 rounded-lg bg-emerald-500/20 text-emerald-400 shrink-0">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-white flex items-center gap-1.5">
                  Zero Data Leakage
                </h4>
                <p className="text-xs text-slate-300 mt-0.5">
                  ปลอดภัย ปกป้องข้อมูลนักเรียน 100%
                </p>
              </div>
            </div>

            <div className="flex items-start space-x-4 p-4 rounded-xl bg-white/5 border border-white/10 backdrop-blur-sm transition-all hover:bg-white/10">
              <div className="p-2.5 rounded-lg bg-blue-500/20 text-blue-400 shrink-0">
                <BarChart3 className="h-5 w-5" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-white flex items-center gap-1.5">
                  Automated Reports
                </h4>
                <p className="text-xs text-slate-300 mt-0.5">
                  สร้างรายงานและเอกสารวิเคราะห์อัตโนมัติ
                </p>
              </div>
            </div>

            <div className="flex items-start space-x-4 p-4 rounded-xl bg-white/5 border border-white/10 backdrop-blur-sm transition-all hover:bg-white/10">
              <div className="p-2.5 rounded-lg bg-indigo-500/20 text-indigo-400 shrink-0">
                <Target className="h-5 w-5" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-white flex items-center gap-1.5">
                  Precision SRO Engine
                </h4>
                <p className="text-xs text-slate-300 mt-0.5">
                  ประมวลผลแม่นยำ ปราศจาก AI หลอน (Hallucination)
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Footer Note */}
        <div className="relative z-10 text-xs text-slate-400">
          © {new Date().getFullYear()} SRO Platform V2. All rights reserved.
        </div>
      </div>

      {/* Right Panel (Form Section) */}
      <div className="flex items-center justify-center p-6 lg:p-12 bg-white dark:bg-slate-900">
        <div className="w-full max-w-md space-y-8">
          {/* Mobile Header */}
          <div className="lg:hidden text-center space-y-2">
            <div className="inline-flex h-12 w-12 rounded-xl bg-indigo-600 items-center justify-center text-white shadow-md mb-2">
              <Sparkles className="h-6 w-6" />
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">SRO Platform V2</h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">Intelligent Multi-Agent System</p>
          </div>

          <div className="space-y-2">
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              Sign in to your account
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Sign in with your Google account or credentials
            </p>
          </div>

          {error && (
            <div className="rounded-lg bg-destructive/10 border border-destructive/30 p-4 text-sm text-destructive font-medium flex items-center">
              {error}
            </div>
          )}

          <div className="space-y-6">
            {/* Google OAuth Login at Top */}
            <div className="flex justify-center w-full min-h-[44px] [&>div]:w-full [&>div>iframe]:!w-full [&>div>iframe]:!max-w-full">
              <GoogleLogin
                onSuccess={handleGoogleSuccess}
                onError={() => setError("Google Sign-In was cancelled or failed.")}
                shape="rectangular"
                size="large"
                width="400"
                logo_alignment="left"
              />
            </div>

            {/* Divider */}
            <div className="relative w-full">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-slate-200 dark:border-slate-800" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-white dark:bg-slate-900 px-3 text-slate-400 font-semibold tracking-wider">
                  OR CONTINUE WITH EMAIL
                </span>
              </div>
            </div>

            {/* Email/Password Login Form */}
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700 dark:text-slate-300" htmlFor="identifier">
                  Username or Email
                </label>
                <div className="relative">
                  <User className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
                  <Input
                    id="identifier"
                    type="text"
                    placeholder="admin or admin@example.com"
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    disabled={loading}
                    autoComplete="username"
                    autoFocus
                    className="pl-10"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-sm font-medium text-slate-700 dark:text-slate-300" htmlFor="password">
                    Password
                  </label>
                </div>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
                  <Input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    disabled={loading}
                    autoComplete="current-password"
                    className="pl-10 pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                    tabIndex={-1}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <Button type="submit" className="w-full h-11 text-sm font-semibold shadow-md" disabled={loading}>
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin mr-2" />
                ) : (
                  <LogIn className="h-4 w-4 mr-2" />
                )}
                {loading ? "Signing in…" : "Sign in"}
              </Button>
            </form>

            <p className="text-sm text-center text-slate-500 dark:text-slate-400 pt-2">
              Don&apos;t have an account?{" "}
              <Link href="/register" className="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline">
                Register
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}


