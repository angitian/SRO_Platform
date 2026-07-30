"use client";

import { useRouter } from "next/navigation";
import { Users, School, BarChart3, ArrowRight } from "lucide-react";
import { getCourseStatus, type CourseStatus } from "@/lib/constants/kru-education";

interface Course {
  id: string;
  name: string;
  studentCount: number;
  plans: number;
  verifiedPlans: number;
  exams: number;
  scores: number;
}

interface ActionCardsProps {
  courses: Course[];
}

export function ActionCards({ courses }: ActionCardsProps) {
  const router = useRouter();
  const totalStudents = courses.reduce((sum, c) => sum + c.studentCount, 0);
  const completedCount = courses.filter((c) => getCourseStatus(c).label === "ครบถ้วน").length;

  const cards = [
    {
      href: "/plugins/kru/students",
      gradient: "from-indigo-500 to-purple-600",
      icon: Users,
      title: "จัดการห้องเรียน",
      subtitle: "และรายชื่อนักเรียน",
      subtitleColor: "text-indigo-100",
      badges: [
        `${courses.length} ห้องเรียน`,
        `${totalStudents} นักเรียน`,
      ],
      cta: "จัดการ Identity Gate",
    },
    {
      href: "/plugins/kru/courses",
      gradient: "from-blue-500 to-cyan-600",
      icon: School,
      title: "จัดการวิชาเรียน",
      subtitle: "แผนการสอน ข้อสอบ คะแนน",
      subtitleColor: "text-blue-100",
      badges: [
        `${courses.length} วิชาเรียน`,
        `ครบถ้วน ${completedCount}/${courses.length}`,
      ],
      cta: "จัดการ Course Assets",
    },
    {
      href: "/plugins/kru/analytics",
      gradient: "from-emerald-500 to-teal-600",
      icon: BarChart3,
      title: "ศูนย์วิเคราะห์ผลการเรียน",
      subtitle: "SRO Analytics Dashboard",
      subtitleColor: "text-emerald-100",
      badges: ["แผนการสอน", "ข้อสอบ", "พฤติกรรม"],
      cta: "ดูรายงานวิเคราะห์",
    },
  ] as const;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.href}
            onClick={() => router.push(card.href)}
            className={`bg-gradient-to-br ${card.gradient} rounded-2xl p-6 cursor-pointer hover:shadow-xl transition-all group`}
          >
            <div className="flex flex-col h-full">
              <div className="w-16 h-16 bg-white/20 backdrop-blur-sm rounded-2xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                <Icon className="w-8 h-8 text-white" />
              </div>
              <h3 className="text-xl font-bold text-white mb-2">{card.title}</h3>
              <p className={`text-sm ${card.subtitleColor} mb-4`}>{card.subtitle}</p>
              <div className="mt-auto">
                <div className="flex items-center gap-2 text-xs text-white/80">
                  {card.badges.map((badge) => (
                    <span key={badge} className="bg-white/20 px-2 py-1 rounded-lg">{badge}</span>
                  ))}
                </div>
                <div className="mt-4 flex items-center text-white text-sm font-medium">
                  <span>{card.cta}</span>
                  <ArrowRight className="w-4 h-4 ml-auto group-hover:translate-x-1 transition-transform" />
                </div>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
