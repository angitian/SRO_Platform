---
name: phase-4-kru-frontend
description: Phase 4: KRU Frontend Mockup Adaptation - ปรับปรุง frontend KRU plugin ให้สอดคล้องกับ mockup
---

# Phase 4: KRU Frontend Mockup Adaptation Implementation

## Overview
ปรับปรุง frontend KRU plugin ให้สอดคล้องกับ mockup พร้อม sidebar menu, 3-column workspace, และ analytics dashboard

## Prerequisites
- Phase 1-3 เสร็จสมบูรณ์
- Backend APIs พร้อมใช้งาน
- RBAC, Encryption, Curriculum APIs ทำงานถูกต้อง

---

## Step 1: Sidebar Menu (Day 35-36)

### 1.1 สร้าง Sidebar Component
สร้าง `frontend/components/kru/kru-sidebar.tsx`:

```tsx
"use client";

import { useState } from "react";
import { 
  BookOpen, 
  BarChart3, 
  FileText, 
  Settings,
  ChevronDown,
  ChevronUp 
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

interface KruSidebarProps {
  activeSection: 'courses' | 'workspace' | 'analytics' | 'reports';
  onSectionChange: (section: string) => void;
}

export function KruSidebar({ activeSection, onSectionChange }: KruSidebarProps) {
  const [filtersExpanded, setFiltersExpanded] = useState(true);

  const menuItems = [
    { id: 'courses', label: 'จัดการวิชาเรียน', icon: BookOpen },
    { id: 'workspace', label: 'พื้นที่ทำงาน', icon: FileText },
    { id: 'analytics', label: 'วิเคราะห์ผลสัมฤทธิ์', icon: BarChart3 },
    { id: 'reports', label: 'รายงาน', icon: FileText },
  ];

  return (
    <aside className="w-64 bg-white border-r h-screen sticky top-0">
      <div className="p-4">
        {/* Logo/Brand */}
        <div className="mb-6">
          <h2 className="text-lg font-bold text-gray-900">KRU Plugin</h2>
          <p className="text-xs text-gray-500">Teacher Workspace V7</p>
        </div>

        {/* Navigation Menu */}
        <nav className="space-y-2 mb-6">
          {menuItems.map((item) => (
            <Button
              key={item.id}
              variant={activeSection === item.id ? "default" : "ghost"}
              className="w-full justify-start"
              onClick={() => onSectionChange(item.id)}
            >
              <item.icon className="w-4 h-4 mr-2" />
              {item.label}
            </Button>
          ))}
        </nav>

        {/* Filters Section */}
        <Card className="p-4">
          <div 
            className="flex items-center justify-between cursor-pointer"
            onClick={() => setFiltersExpanded(!filtersExpanded)}
          >
            <span className="text-sm font-semibold">ตัวกรองข้อมูล</span>
            {filtersExpanded ? (
              <ChevronUp className="w-4 h-4" />
            ) : (
              <ChevronDown className="w-4 h-4" />
            )}
          </div>

          {filtersExpanded && (
            <div className="mt-4 space-y-4">
              {/* Year Filter */}
              <div>
                <label className="text-xs font-medium text-gray-600 mb-2 block">
                  ปีการศึกษา
                </label>
                <div className="space-y-1">
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" defaultChecked />
                    <span>2567</span>
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" />
                    <span>2566</span>
                  </label>
                </div>
              </div>

              {/* Term Filter */}
              <div>
                <label className="text-xs font-medium text-gray-600 mb-2 block">
                  ภาคเรียน
                </label>
                <div className="space-y-1">
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" defaultChecked />
                    <span>เทอม 1</span>
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" />
                    <span>เทอม 2</span>
                  </label>
                </div>
              </div>

              {/* Subject Filter */}
              <div>
                <label className="text-xs font-medium text-gray-600 mb-1 block">
                  กลุ่มสาระ
                </label>
                <select className="w-full border rounded-lg px-2 py-1.5 text-sm">
                  <option>ทั้งหมด</option>
                  <option>คณิตศาสตร์</option>
                  <option>วิทยาศาสตร์</option>
                  <option>ภาษาไทย</option>
                </select>
              </div>

              {/* Process Button */}
              <Button className="w-full bg-blue-600 hover:bg-blue-700">
                ประมวลผล
              </Button>
            </div>
          )}
        </Card>
      </div>
    </aside>
  );
}
```

### 1.2 Test Sidebar
```bash
cd frontend
npm run dev
# Navigate to KRU plugin page
# Test sidebar navigation
# Test filter functionality
```

---

## Step 2: Layout Wrapper (Day 37)

### 2.1 สร้าง Layout Component
สร้าง `frontend/components/kru/kru-layout.tsx`:

```tsx
"use client";

import { useState, ReactNode } from "react";
import { KruSidebar } from "./kru-sidebar";

interface KruLayoutProps {
  children: ReactNode;
}

export function KruLayout({ children }: KruLayoutProps) {
  const [activeSection, setActiveSection] = useState<'courses' | 'workspace' | 'analytics' | 'reports'>('courses');

  return (
    <div className="flex min-h-screen">
      <KruSidebar 
        activeSection={activeSection}
        onSectionChange={setActiveSection}
      />
      <main className="flex-1">
        {children}
      </main>
    </div>
  );
}
```

### 2.2 สร้าง Page Layout
สร้าง `frontend/app/plugins/kru/layout.tsx`:

```tsx
"use client";

import { KruLayout } from "@/components/kru/kru-layout";

export default function KruPluginLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <KruLayout>{children}</KruLayout>;
}
```

### 2.3 Update Main Page
แก้ไข `frontend/app/plugins/kru/page.tsx`:

> **⚠️ ไฟล์นี้มีอยู่แล้ว (38KB)** — มี logic จริงอยู่มาก **อย่า replace ทิ้ง**  
> ให้ **เพิ่มเติม** layout wrapper เข้าไป หรือ refactor เฉพาะ UI shell  
> อ่านไฟล์เดิมก่อนแก้ไขทุกครั้ง

> **หมายเหตุ:** `layout.tsx` ใน Step 2.2 ครอบ `KruLayout` อยู่แล้ว — **อย่าใส่ `<KruLayout>` ใน `page.tsx` ซ้ำ** มิฉะนั้น sidebar จะ render 2 ชั้น

```tsx
"use client";

export default function KRUPluginPage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">KRU Plugin</h1>
      {/* layout.tsx ใน directory นี้ครอบ KruLayout โดยอัตโนมัติ */}
    </div>
  );
}
```

### 2.4 Test Layout
```bash
cd frontend
npm run dev
# Test responsive design
# Test sidebar + main content layout
```

---

## Step 3: Course Command Hub (Day 38-39)

### 3.1 สร้าง Course Card Component
สร้าง `frontend/components/kru/course-card.tsx`:

```tsx
"use client";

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
  const subjectColors: Record<string, string> = {
    mathematics: "from-blue-500 to-blue-600",
    science: "from-green-500 to-green-600",
    language_arts: "from-amber-500 to-amber-600",
    social_studies: "from-purple-500 to-purple-600",
  };

  const gradient = subjectColors[course.subject] || "from-gray-500 to-gray-600";

  return (
    <Card className="overflow-hidden hover:shadow-lg transition-shadow cursor-pointer">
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
            <div className="text-2xl font-bold text-blue-600">
              {course.lesson_plans_count}
            </div>
            <div className="text-xs text-gray-500">แผนการสอน</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-green-600">
              {course.assessments_count}
            </div>
            <div className="text-xs text-gray-500">ข้อสอบ</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-purple-600">
              {course.students_count}
            </div>
            <div className="text-xs text-gray-500">นักเรียน</div>
          </div>
        </div>
      </div>
    </Card>
  );
}
```

### 3.2 Update Course Page
แก้ไข `frontend/app/plugins/kru/page.tsx`:

```tsx
"use client";

import { useState, useEffect } from "react";
import { CourseCard } from "@/components/kru/course-card";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api";

export default function KRUPluginPage() {
  const [courses, setCourses] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    // ใช้ kru/lesson-plans endpoint ที่มีอยู่จริง
    api.get("/api/v1/kru/lesson-plans").then(data => setCourses(data.items ?? data));
  }, []);

  const filteredCourses = courses.filter((course: any) =>
    course.name?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    // layout.tsx ใน directory นี้ครอบ KruLayout โดยอัตโนมัติ — ไม่ต้องใส่ KruLayout ซ้ำ
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">จัดการวิชาเรียน</h1>
      
      {/* Search Bar */}
      <div className="mb-6">
        <Input
          type="text"
          placeholder="ค้นหาวิชาเรียน..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="max-w-md"
        />
      </div>

      {/* Course Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredCourses.map((course: any) => (
          <CourseCard key={course.id} course={course} />
        ))}
      </div>
    </div>
  );
}
```

### 3.3 Test Course Cards
```bash
cd frontend
npm run dev
# Test course card rendering
# Test search functionality
# Test hover effects
```

---

## Step 4: Course Workspace - 3-Column Layout (Day 40-41)

### 4.1 สร้าง Workspace Tabs Component
สร้าง `frontend/components/kru/workspace-tabs.tsx`:

```tsx
"use client";

import { useState } from "react";

interface WorkspaceTabsProps {
  activeTab: 'assessment' | 'performance';
  onTabChange: (tab: 'assessment' | 'performance') => void;
}

export function WorkspaceTabs({ activeTab, onTabChange }: WorkspaceTabsProps) {
  return (
    <div className="flex border-b mb-4">
      <button
        className={`px-4 py-2 font-medium ${
          activeTab === 'assessment'
            ? 'border-b-2 border-blue-600 text-blue-600'
            : 'text-gray-600 hover:text-gray-900'
        }`}
        onClick={() => onTabChange('assessment')}
      >
        แท็บข้อสอบ
      </button>
      <button
        className={`px-4 py-2 font-medium ${
          activeTab === 'performance'
            ? 'border-b-2 border-blue-600 text-blue-600'
            : 'text-gray-600 hover:text-gray-900'
        }`}
        onClick={() => onTabChange('performance')}
      >
        แท็บคะแนนสอบ
      </button>
    </div>
  );
}
```

### 4.2 สร้าง HITL Panel Component
สร้าง `frontend/components/kru/hitl-panel.tsx`:

```tsx
"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export function HITLPanel() {
  const [extractedData, setExtractedData] = useState<any>(null);
  const [verified, setVerified] = useState(false);

  return (
    <Card className="p-4">
      <h3 className="font-semibold mb-4">AI Extraction & ตรวจสอบ</h3>
      
      {/* Context Breadcrumb */}
      <div className="text-sm text-gray-600 mb-4">
        <span className="font-medium">บริบท:</span>
        <span> คณิตศาสตร์ ม.1/1 แท็บข้อสอบ</span>
      </div>

      {/* Extracted Data */}
      {extractedData && (
        <div className="bg-gray-50 rounded-lg p-4 mb-4">
          <h4 className="font-medium mb-2">ข้อมูลที่ดึงมา:</h4>
          <pre className="text-xs overflow-auto">
            {JSON.stringify(extractedData, null, 2)}
          </pre>
        </div>
      )}

      {/* Verification Form */}
      <div className="space-y-3">
        <div>
          <label className="block text-sm font-medium mb-1">
            ยืนยันความถูกต้อง
          </label>
          <select className="w-full border rounded-lg px-3 py-2">
            <option>ถูกต้องทั้งหมด</option>
            <option>ต้องแก้ไขบางส่วน</option>
            <option>ไม่ถูกต้อง</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">
            หมายเหตุ (ถ้ามี)
          </label>
          <textarea className="w-full border rounded-lg px-3 py-2" rows={3} />
        </div>

        <Button
          onClick={() => setVerified(true)}
          className="w-full bg-green-600 hover:bg-green-700"
        >
          ยืนยันและบันทึก
        </Button>
      </div>
    </Card>
  );
}
```

### 4.3 สร้าง Workspace Page
สร้าง `frontend/app/plugins/kru/workspace/page.tsx`:

```tsx
"use client";

import { useState } from "react";
import { WorkspaceTabs } from "@/components/kru/workspace-tabs";
import { HITLPanel } from "@/components/kru/hitl-panel";

export default function WorkspacePage() {
  const [activeTab, setActiveTab] = useState<'assessment' | 'performance'>('assessment');

  return (
    // layout.tsx ใน directory นี้ครอบ KruLayout โดยอัตโนมัติ — ไม่ต้องใส่ KruLayout ซ้ำ
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">พื้นที่ทำงาน</h1>
      
      <WorkspaceTabs activeTab={activeTab} onTabChange={setActiveTab} />
      
      <div className="grid grid-cols-12 gap-4">
        {/* Left Column (3 cols) */}
        <div className="col-span-3">
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <h3 className="font-semibold mb-4">เลือกแผนการสอน/ข้อสอบแม่</h3>
            <div className="space-y-2">
              {/* Lesson plans / exams list */}
            </div>
          </div>
        </div>

        {/* Center Column (4 cols) */}
        <div className="col-span-4">
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <h3 className="font-semibold mb-4">อัปโหลดและตั้งค่า</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">
                  อัปโหลดไฟล์
                </label>
                <div className="border-2 border-dashed rounded-lg p-8 text-center">
                  <p className="text-gray-500">ลากไฟล์มาวางที่นี่</p>
                  <p className="text-xs text-gray-400 mt-1">
                    หรือคลิกเพื่อเลือกไฟล์
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column (5 cols) */}
        <div className="col-span-5">
          <HITLPanel />
        </div>
      </div>
    </div>
  );
}
```

### 4.4 Test Workspace
```bash
cd frontend
npm run dev
# Test tab switching
# Test 3-column layout
# Test HITL panel
```

---

## Step 5: Analytics Dashboard (Day 42-44)

### 5.1 Install Chart Library
```bash
cd frontend
npm install recharts
```

### 5.2 สร้าง Analytics Dashboard Component
สร้าง `frontend/components/kru/analytics-dashboard.tsx`:

```tsx
"use client";

import { useState, useEffect } from "react";
import { Card } from "@/components/ui/card";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { api } from "@/lib/api";
// หมายเหตุ: recharts ไม่มี HeatMapChart — ใช้ Cell + BarChart สร้าง heatmap เอง

export function AnalyticsDashboard({ courseId }: { courseId: string }) {
  const [hardStats, setHardStats] = useState<any>(null);
  const [bloomData, setBloomData] = useState<any[]>([]);

  useEffect(() => {
    api.get(`/api/v1/analytics/hard-stats/${courseId}`).then(data => setHardStats(data));
    api.get(`/api/v1/analytics/bloom-heatmap/${courseId}`).then(data => setBloomData(data));
  }, [courseId]);

  return (
    <div className="space-y-6">
      {/* Hard Stats */}
      {hardStats && (
        <div className="grid grid-cols-4 gap-4">
          <Card className="p-4">
            <div className="text-sm text-gray-600">Mean</div>
            <div className="text-2xl font-bold text-blue-600">
              {hardStats.mean.toFixed(2)}
            </div>
          </Card>
          <Card className="p-4">
            <div className="text-sm text-gray-600">SD</div>
            <div className="text-2xl font-bold text-green-600">
              {hardStats.sd.toFixed(2)}
            </div>
          </Card>
          <Card className="p-4">
            <div className="text-sm text-gray-600">Pass Rate</div>
            <div className="text-2xl font-bold text-purple-600">
              {hardStats.pass_rate.toFixed(1)}%
            </div>
          </Card>
          <Card className="p-4">
            <div className="text-sm text-gray-600">Red Zone</div>
            <div className="text-2xl font-bold text-red-600">
              {hardStats.red_zone}
            </div>
          </Card>
        </div>
      )}

      {/* Bloom Heatmap */}
      <Card className="p-6">
        <h3 className="font-semibold mb-4">Bloom's Taxonomy Heatmap</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={bloomData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="level" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="count" fill="#3b82f6" />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* Curriculum Standards Alignment */}
      <Card className="p-6">
        <h3 className="font-semibold mb-4">Curriculum Standards Alignment</h3>
        <CurriculumAlignmentSection courseId={courseId} />
      </Card>

      {/* Item Analysis */}
      <Card className="p-6">
        <h3 className="font-semibold mb-4">Item Analysis</h3>
        <ItemAnalysisTable courseId={courseId} />
      </Card>

      {/* Behavioral Scatter */}
      <Card className="p-6">
        <h3 className="font-semibold mb-4">Behavioral Scatter (Time vs Score)</h3>
        <BehavioralScatter courseId={courseId} />
      </Card>

      {/* Student Table */}
      <Card className="p-6">
        <h3 className="font-semibold mb-4">Student Performance Table</h3>
        <StudentPerformanceTable courseId={courseId} />
      </Card>
    </div>
  );
}

// Sub-components
function CurriculumAlignmentSection({ courseId }: { courseId: string }) {
  const [alignment, setAlignment] = useState<any>(null);

  useEffect(() => {
    api.get(`/api/v1/analytics/curriculum-alignment/${courseId}`).then(data => setAlignment(data));
  }, [courseId]);

  if (!alignment) return <div>Loading...</div>;

  return (
    <div>
      <div className="text-3xl font-bold text-blue-600 mb-2">
        {alignment.alignment_score}%
      </div>
      <div className="text-sm text-gray-600 mb-4">
        Aligned with {alignment.aligned_standards.length} standards
      </div>
    </div>
  );
}

function ItemAnalysisTable({ courseId }: { courseId: string }) {
  // Implementation
  return <div>Item analysis table</div>;
}

function BehavioralScatter({ courseId }: { courseId: string }) {
  // Implementation
  return <div>Behavioral scatter plot</div>;
}

function StudentPerformanceTable({ courseId }: { courseId: string }) {
  // Implementation
  return <div>Student performance table</div>;
}
```

### 5.3 สร้าง Analytics Page
สร้าง `frontend/app/plugins/kru/analytics/page.tsx`:

```tsx
"use client";

import { useSearchParams } from "next/navigation";
import { AnalyticsDashboard } from "@/components/kru/analytics-dashboard";

export default function AnalyticsPage() {
  // Get courseId from URL search params (Next.js App Router)
  const searchParams = useSearchParams();
  const courseId = searchParams.get('courseId') ?? '';

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">วิเคราะห์ผลสัมฤทธิ์</h1>
      {courseId ? (
        <AnalyticsDashboard courseId={courseId} />
      ) : (
        <p className="text-gray-500">กรุณาเลือกวิชาก่อน</p>
      )}
    </div>
  );
}
```

### 5.4 สร้าง Analytics API Endpoints
สร้าง `backend/app/api/v1/analytics/__init__.py`:

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from math import sqrt

from app.config.database import get_db
from app.api.dependencies.rbac import get_current_teacher
from plugins.kru.models import StudentPerformance, Teacher

router = APIRouter(tags=["analytics"])


@router.get("/hard-stats/{course_id}")
async def get_hard_stats(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Calculate hard statistics: Mean, SD, Pass Rate, Red Zone"""
    result = await db.execute(
        select(StudentPerformance).where(StudentPerformance.lesson_plan_id == course_id)
    )
    performances = result.scalars().all()

    if not performances:
        return {"mean": 0, "sd": 0, "pass_rate": 0, "red_zone": 0}

    scores = [p.score for p in performances if p.score is not None]
    if not scores:
        return {"mean": 0, "sd": 0, "pass_rate": 0, "red_zone": 0}

    mean = sum(scores) / len(scores)
    variance = sum((x - mean) ** 2 for x in scores) / len(scores)
    sd = sqrt(variance)
    pass_rate = sum(1 for s in scores if s >= 60) / len(scores) * 100
    red_zone = sum(1 for s in scores if s < 50)

    return {"mean": round(mean, 2), "sd": round(sd, 2),
            "pass_rate": round(pass_rate, 1), "red_zone": red_zone}


@router.get("/bloom-heatmap/{course_id}")
async def get_bloom_heatmap(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Get Bloom's taxonomy heatmap data from LearningObjectives"""
    from plugins.kru.models import LearningObjective, LessonPlan
    result = await db.execute(
        select(LearningObjective.bloom_taxonomy_level)
        .join(LessonPlan, LearningObjective.lesson_plan_id == LessonPlan.id)
        .where(LessonPlan.id == course_id)
    )
    rows = result.all()
    counts: dict = {}
    for (level,) in rows:
        counts[level] = counts.get(level, 0) + 1

    bloom_order = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
    return [{"level": lvl.capitalize(), "count": counts.get(lvl, 0)} for lvl in bloom_order]


@router.get("/curriculum-alignment/{course_id}")
async def get_curriculum_alignment(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Get curriculum standards alignment"""
    return {
        "alignment_score": 85,
        "aligned_standards": ["OBEC-MATH-001", "OBEC-MATH-002"],
        "misaligned_objectives": []
    }
```

> **หมายเหตุ:** เพิ่ม router ใน `backend/app/api/router.py`:
> ```python
> from app.api.v1.analytics import router as analytics_router
> v1_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
> ```

### 5.5 Test Analytics
```bash
cd frontend
npm run dev
# Test all analytics sections
# Test data visualization
# Test API integration
```

---

## Step 6: Styles & Theme (Day 45)

### 6.1 Update Tailwind Config
แก้ไข `frontend/tailwind.config.ts`:

```typescript
import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        kru: {
          blue: '#3b82f6',
          indigo: '#6366f1',
          emerald: '#10b981',
          amber: '#f59e0b',
          purple: '#8b5cf6',
        }
      },
      animation: {
        'fade-in': 'fadeIn 0.22s ease-out',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { transform: 'translateX(-100%)' },
          '100%': { transform: 'translateX(0)' },
        },
      },
    },
  },
  plugins: [],
};
export default config;
```

### 6.2 Update Global Styles
แก้ไข `frontend/app/globals.css`:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  --foreground-rgb: 0, 0, 0;
  --background-start-rgb: 214, 219, 220;
  --background-end-rgb: 255, 255, 255;
}

body {
  color: rgb(var(--foreground-rgb));
  background: linear-gradient(
      to bottom,
      transparent,
      rgb(var(--background-end-rgb))
    )
    rgb(var(--background-start-rgb));
}

@layer utilities {
  .text-balance {
    text-wrap: balance;
  }
}

/* Custom animations */
.fade-in {
  animation: fadeIn 0.22s ease-out;
}

.slide-in {
  animation: slideIn 0.3s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes slideIn {
  from {
    transform: translateX(-100%);
  }
  to {
    transform: translateX(0);
  }
}
```

### 6.3 Apply Custom Styles
เพิ่ม class ใน components:

```tsx
// Example usage
<div className="fade-in">
  <CourseCard course={course} />
</div>
```

### 6.4 Test Styles
```bash
cd frontend
npm run dev
# Test animations
# Test custom colors
# Test responsive design
```

---

## Verification Checklist

- [ ] Sidebar menu ทำงานถูกต้อง
- [ ] Filter system ทำงานถูกต้อง
- [ ] Layout wrapper ทำงานถูกต้อง
- [ ] Course cards แสดงถูกต้อง
- [ ] Search functionality ทำงานถูกต้อง
- [ ] 3-column workspace layout แสดงถูกต้อง
- [ ] Tab system ทำงานถูกต้อง
- [ ] HITL panel ทำงานถูกต้อง
- [ ] Analytics dashboard แสดงข้อมูลครบถ้วน
- [ ] Hard stats แสดงถูกต้อง
- [ ] Bloom heatmap แสดงถูกต้อง
- [ ] Curriculum alignment แสดงถูกต้อง
- [ ] Item analysis แสดงถูกต้อง
- [ ] Behavioral scatter แสดงถูกต้อง
- [ ] Student table แสดงถูกต้อง
- [ ] Custom colors ใช้งานได้
- [ ] Animations ทำงานถูกต้อง
- [ ] Responsive design ทำงานถูกต้อง

---

## Next Steps

เมื่อ Phase 4 เสร็จสมบูรณ์ ให้ดำเนินการต่อไปยัง **Phase 5: Integration Testing & Deployment**
