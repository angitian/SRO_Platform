"use client";

import { useRouter } from "next/navigation";
import { BookOpen, BarChart3, GraduationCap, ArrowRight } from "lucide-react";

const TOOLS = [
  {
    href: "/plugins/kru/curriculum-auditor",
    icon: BookOpen,
    title: "ตรวจสอบหลักสูตร",
    desc: "ดูตัวชี้วัด OBEC ตามสาระและชั้น",
    color: "blue",
    inDevelopment: false,
  },
  {
    href: "/plugins/kru/exam-analyzer",
    icon: BarChart3,
    title: "วิเคราะห์ข้อสอบ",
    desc: "AI ตรวจความครอบคลุมตัวชี้วัด",
    color: "violet",
    inDevelopment: true,
  },
  {
    href: "/plugins/kru/gradebook",
    icon: GraduationCap,
    title: "สมุดคะแนน",
    desc: "คะแนนตามตัวชี้วัดรายนักเรียน",
    color: "teal",
    inDevelopment: true,
  },
] as const;

const COLOR_MAP: Record<string, {
  border: string;
  bg: string;
  text: string;
  hoverBg: string;
  hoverBorder: string;
  hoverText: string;
}> = {
  blue: {
    border: "hover:border-blue-300 dark:hover:border-blue-600",
    bg: "bg-blue-50 dark:bg-blue-950/60",
    text: "text-blue-600 dark:text-blue-400",
    hoverBg: "group-hover:bg-blue-100 dark:group-hover:bg-blue-900/60",
    hoverBorder: "",
    hoverText: "group-hover:text-blue-500 dark:group-hover:text-blue-400",
  },
  violet: {
    border: "hover:border-violet-300 dark:hover:border-violet-600",
    bg: "bg-violet-50 dark:bg-violet-950/60",
    text: "text-violet-600 dark:text-violet-400",
    hoverBg: "group-hover:bg-violet-100 dark:group-hover:bg-violet-900/60",
    hoverBorder: "",
    hoverText: "group-hover:text-violet-500 dark:group-hover:text-violet-400",
  },
  teal: {
    border: "hover:border-teal-300 dark:hover:border-teal-600",
    bg: "bg-teal-50 dark:bg-teal-950/60",
    text: "text-teal-600 dark:text-teal-400",
    hoverBg: "group-hover:bg-teal-100 dark:group-hover:bg-teal-900/60",
    hoverBorder: "",
    hoverText: "group-hover:text-teal-500 dark:group-hover:text-teal-400",
  },
};

export function OBECTools() {
  const router = useRouter();

  return (
    <div className="mb-6">
      <h2 className="text-sm font-semibold text-muted-foreground mb-3 uppercase tracking-wider">เครื่องมือหลักสูตร OBEC</h2>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {TOOLS.map((tool) => {
          const c = COLOR_MAP[tool.color]!;
          const Icon = tool.icon;
          return (
            <div
              key={tool.href}
              onClick={() => router.push(tool.href)}
              className={`bg-card border border-border rounded-xl p-4 cursor-pointer hover:shadow-md ${c.border} transition-all group relative overflow-hidden`}
            >
              {tool.inDevelopment && (
                <span className="absolute top-2.5 right-2.5 inline-flex items-center gap-1 text-[10px] font-semibold bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/30 px-2 py-0.5 rounded-full z-10">
                  🚧 อยู่ระหว่างพัฒนา
                </span>
              )}
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 ${c.bg} rounded-lg flex items-center justify-center shrink-0 ${c.hoverBg} transition-colors`}>
                  <Icon className={`w-5 h-5 ${c.text}`} />
                </div>
                <div className="pr-16">
                  <h3 className="text-sm font-semibold text-foreground">{tool.title}</h3>
                  <p className="text-xs text-muted-foreground">{tool.desc}</p>
                </div>
                <ArrowRight className={`w-4 h-4 text-muted-foreground/40 ml-auto ${c.hoverText} group-hover:translate-x-1 transition-all shrink-0`} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
