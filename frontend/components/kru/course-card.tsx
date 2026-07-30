"use client";

import { useRouter } from "next/navigation";
import { BookOpen, FileText, Users } from "lucide-react";
import { Card } from "@/components/ui/card";

interface CourseCardProps {
  course: {
    id: string;
    name: string;
    subject: string;
    grade_level: number;
    classroom: string;
    lesson_plans_count: number;
    assessments_count: number;
    students_count: number;
  };
}

export function CourseCard({ course }: CourseCardProps) {
  const router = useRouter();

  const subjectColors: Record<string, string> = {
    mathematics: "from-blue-500 to-blue-600",
    science: "from-green-500 to-green-600",
    language_arts: "from-amber-500 to-amber-600",
    social_studies: "from-purple-500 to-purple-600",
  };

  const gradient = subjectColors[course.subject] || "from-gray-500 to-gray-600";

  const handleClick = () => {
    router.push(`/plugins/kru/workspace?course=${course.id}`);
  };

  return (
    <Card
      onClick={handleClick}
      className="overflow-hidden hover:shadow-xl hover:scale-[1.02] transition-all duration-200 cursor-pointer border-0 shadow-sm"
    >
      <div className={`bg-gradient-to-r ${gradient} p-4 text-white`}>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-lg">{course.name}</h3>
            <p className="text-sm opacity-90">{course.classroom}</p>
          </div>
          <BookOpen className="w-8 h-8 opacity-80" />
        </div>
      </div>
      <div className="p-4">
        <div className="grid grid-cols-3 gap-4 text-center">
          <div>
            <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">
              {course.lesson_plans_count}
            </div>
            <div className="text-xs text-muted-foreground">แผนการสอน</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-green-600 dark:text-green-400">
              {course.assessments_count}
            </div>
            <div className="text-xs text-muted-foreground">ข้อสอบ</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-purple-600 dark:text-purple-400">
              {course.students_count}
            </div>
            <div className="text-xs text-muted-foreground">นักเรียน</div>
          </div>
        </div>
      </div>
    </Card>
  );
}
