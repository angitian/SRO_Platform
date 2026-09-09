"use client";

import { DataClassrooms } from "./data-browser/data-classrooms";
import { DataStudents } from "./data-browser/data-students";
import { DataLessonPlans } from "./data-browser/data-lesson-plans";
import { DataAssessmentItems } from "./data-browser/data-assessment-items";
import { DataReportCards } from "./data-browser/data-report-cards";
import type { FilterContext } from "../analytics-dashboard";

type DataBrowserView = "classrooms" | "students" | "lesson-plans" | "assessment-items" | "report-cards";

interface TabDataBrowserProps {
  courseId?: string;
  filter?: FilterContext | null;
  view: DataBrowserView;
  initialClassroomId?: string;
}

export function TabDataBrowser({ courseId = "", filter, view, initialClassroomId }: TabDataBrowserProps) {
  return (
    <div className="space-y-4">
      {view === "classrooms" && <DataClassrooms courseId={courseId} filter={filter} />}
      {view === "students" && <DataStudents courseId={courseId} filter={filter} initialClassroomId={initialClassroomId} />}
      {view === "lesson-plans" && <DataLessonPlans courseId={courseId} filter={filter} />}
      {view === "assessment-items" && <DataAssessmentItems courseId={courseId} filter={filter} />}
      {view === "report-cards" && <DataReportCards courseId={courseId} filter={filter} />}
    </div>
  );
}
