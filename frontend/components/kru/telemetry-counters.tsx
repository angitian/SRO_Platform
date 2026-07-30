"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Building2, BookOpen, TrendingUp } from "lucide-react";

interface Course {
  id: string;
  studentCount: number;
}

interface TelemetryCountersProps {
  courses: Course[];
  loading: boolean;
}

const COUNTERS = [
  {
    icon: Building2,
    bg: "bg-blue-50 dark:bg-blue-950/60",
    text: "text-blue-600 dark:text-blue-400",
    label: "ห้องเรียนทั้งหมด",
    getValue: (courses: Course[]) => courses.length,
  },
  {
    icon: BookOpen,
    bg: "bg-emerald-50 dark:bg-emerald-950/60",
    text: "text-emerald-600 dark:text-emerald-400",
    label: "วิชาเรียนทั้งหมด",
    getValue: (courses: Course[]) => courses.length,
  },
  {
    icon: TrendingUp,
    bg: "bg-purple-50 dark:bg-purple-950/60",
    text: "text-purple-600 dark:text-purple-400",
    label: "นักเรียน SRO",
    getValue: (courses: Course[]) => courses.reduce((sum, c) => sum + c.studentCount, 0),
  },
] as const;

export function TelemetryCounters({ courses, loading }: TelemetryCountersProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
      {COUNTERS.map((counter) => {
        const Icon = counter.icon;
        return (
          <Card key={counter.label} className="bg-card border-border shadow-sm">
            <CardContent className="p-5">
              <div className="flex items-center gap-3">
                <div className={`w-12 h-12 ${counter.bg} rounded-xl flex items-center justify-center`}>
                  <Icon className={`w-6 h-6 ${counter.text}`} />
                </div>
                <div>
                  {loading ? (
                    <div className="h-8 w-16 bg-muted rounded animate-pulse" />
                  ) : (
                    <p className="text-2xl font-bold text-foreground">{counter.getValue(courses)}</p>
                  )}
                  <p className="text-xs text-muted-foreground">{counter.label}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
