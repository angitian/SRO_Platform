# KRU Frontend Mockup Adaptation Plan

## วัตถุประสงค์ (Objectives)
ปรับปรุงส่วน frontend ของ KRU plugin ให้สอดคล้องกับรูปแบบจาก frontend-mockup โดยยังคง sidebar menu แบบเดิมไว้

## การวิเคราะห์ไฟล์ใน frontend-mockup

### ไฟล์ที่พบและใช้งาน
1. **index.html** - หน้าหลักที่รวมทุกฟังก์ชัน (Course Command Hub, Workspace, Analytics)
2. **dashboard_v2.html** - Analytics Hub ขั้นสูงพร้อม workspace 2 แบบ
3. **courses.html** - หน้าจัดการวิชาเรียน (Course Management Hub)
4. **workspace.html** - พื้นที่ทำงานครู (Teacher Workspace)
5. **analytics.html** - ศูนย์วิเคราะห์ผลสัมฤทธิ์
6. **executive.html** - ทัศนะผู้บริหาร
7. **classroom-report.html** - รายงานห้องเรียน
8. **mockup.js** - Mock data และฟังก์ชัน JavaScript
9. **styles.css** - Styles พื้นฐาน

### รูปแบบการออกแบบหลัก (Key Design Patterns)

#### 1. Navigation Structure
```
┌─────────────────────────────────────────────────┐
│  Header Navigation (Role Switch)                 │
│  [Teacher Workspace] [Executive Dashboard]      │
└─────────────────────────────────────────────────┘
```

#### 2. Sidebar Menu Pattern (จาก dashboard_v2.html)
```
┌──────────┬──────────────────────────────────────┐
│          │                                      │
│ Sidebar  │  Main Content Area                   │
│          │                                      │
│ Filters: │  - Tab Bar                           │
│ - Year   │  - Content Sections                  │
│ - Term   │  - Charts/Tables                     │
│ - Subject│                                      │
│ - Class  │                                      │
│ - Exams  │                                      │
│          │                                      │
└──────────┴──────────────────────────────────────┘
```

#### 3. 3-Column Workspace Layout
```
┌─────────┬─────────┬─────────┐
│ Left    │ Center  │ Right   │
│ (3 col) │ (4 col) │ (5 col) │
│ Context │ Upload  │ AI HITL │
└─────────┴─────────┴─────────┘
```

#### 4. Color Scheme
- Primary: Blue (#3b82f6) to Indigo (#6366f1) gradient
- Success: Emerald (#10b981)
- Warning: Amber (#f59e0b)
- Danger: Red (#ef4444)
- Subject colors: Mathematics (blue), Science (green), Thai (amber), Social (purple)

#### 5. Component Patterns
- **Course Cards**: รูปแบบการ์ดแสดงวิชาเรียนพร้อมสถิติ
- **Upload Zones**: พื้นที่ drag & drop สำหรับอัปโหลด
- **HITL Panels**: Human-in-the-Loop verification panels
- **Expandable Lists**: Accordion-style สำหรับ lesson plans/exams
- **Modal Dialogs**: สำหรับการสร้างวิชาใหม่
- **Tab System**: สลับระหว่าง views ต่างๆ

## สถานะปัจจุบันของ KRU Frontend

### ไฟล์: `frontend/app/plugins/kru/page.tsx`
- ✅ มี CourseCommandHub component (หน้าจัดการวิชา)
- ✅ มี CourseWorkspace component (พื้นที่ทำงาน)
- ✅ ใช้ shadcn/ui components (Card, Button, Badge)
- ✅ มี course cards, lesson plans, exams sections
- ❌ **ไม่มี Sidebar menu** สำหรับ navigation
- ❌ ยังไม่มี Tab system แบบ mockup
- ❌ ยังไม่มี 3-column workspace layout

## แผนการปรับปรุง (Implementation Plan)

### Phase 1: เพิ่ม Sidebar Menu (สำคัญที่สุด)

#### 1.1 สร้าง Sidebar Component
สร้าง `frontend/components/kru/kru-sidebar.tsx`

```typescript
interface KruSidebarProps {
  activeSection: 'courses' | 'workspace' | 'analytics' | 'reports';
  onSectionChange: (section: string) => void;
  filters?: {
    year?: string[];
    term?: string[];
    subject?: string;
    classrooms?: string[];
  };
}
```

**Features:**
- Navigation menu items:
  - 📚 จัดการวิชาเรียน (Courses)
  - 📋 พื้นที่ทำงาน (Workspace)
  - 📊 วิเคราะห์ผลสัมฤทธิ์ (Analytics)
  - 📄 รายงาน (Reports)
- Filter section (collapsible):
  - ปีการศึกษา (multi-select)
  - ภาคเรียน (multi-select)
  - กลุ่มสาระ (dropdown)
  - ห้องเรียน (multi-select)
- Quick stats summary
- Context lock badge (เมื่อ filter ถูกตั้งค่า)

#### 1.2 ปรับ Layout หลัก
แก้ไข `frontend/app/plugins/kru/layout.tsx` (สร้างใหม่ถ้ายังไม่มี)

```typescript
// Layout structure:
<div className="flex min-h-screen">
  <KruSidebar />
  <main className="flex-1">
    {children}
  </main>
</div>
```

### Phase 2: ปรับ Course Command Hub

#### 2.1 ปรับ Course Cards
- ใช้รูปแบบจาก mockup (gradient header, icon, stats)
- เพิ่ม hover effects
- แสดงสถิติ: แผนการสอน, ข้อสอบ, คะแนน

#### 2.2 ปรับ Search Bar
- ใช้รูปแบบจาก mockup (icon ภายใน input)
- เพิ่ม filter dropdowns

#### 2.3 ปรับ Modal
- ใช้รูปแบบจาก mockup (backdrop blur, rounded corners)
- เพิ่ม fields: ประเภทหลักสูตร, ห้องเรียน tags

### Phase 3: ปรับ Course Workspace

#### 3.1 เพิ่ม Tab System
สร้าง component สำหรับสลับระหว่าง:
- แท็บข้อสอบ (Assessment)
- แท็บคะแนนสอบ (Performance)

#### 3.2 ปรับเป็น 3-Column Layout
```
Left Column (3 cols):
- เลือกแผนการสอน/ข้อสอบแม่
- List ของ lesson plans หรือ exams

Center Column (4 cols):
- อัปโหลดและตั้งค่า
- Upload zone
- Form inputs

Right Column (5 cols):
- AI Extraction & ตรวจสอบ
- Context breadcrumb
- HITL form
- Confirm button
```

#### 3.3 เพิ่ม Inline Live Editing Panel
- Student list (sorted by risk)
- Inline edit form
- Toggle expand/collapse

### Phase 4: เพิ่ม Analytics Dashboard

#### 4.1 สร้าง Analytics Page
สร้าง `frontend/app/plugins/kru/analytics/page.tsx`

**Sections:**
1. **Hard Stats** - สถิติมูลฐาน (Mean, SD, Pass Rate, Red Zone)
2. **Bloom Heatmap** - Heatmap matrix ตามระดับ Bloom's
3. **Curriculum Standards** - Alignment กับมาตรฐานหลักสูตร
4. **Item Analysis** - p-value, r-value, distractor analysis
5. **Behavioral Scatter** - Time vs Score scatter plot
6. **Assessment Gap** - วัตถุประสงค์ที่ยังไม่มีข้อสอบ
7. **SRO Knowledge Map** - Graph visualization
8. **Student Table** - ตารางผลสัมฤทธิ์นักเรียน

#### 4.2 เพิ่ม AI Macro Workspace
- Block 1: AI Classroom Summary (short/long-term toggle)
- Block 2: AI Grade Analysis + Discrepancy Alert
- Block 3: Cross-Class Comparison

#### 4.3 เพิ่ม Individual SRO Report
- Student list (left)
- SRO report form (right)
- AI narrative generation

### Phase 5: ปรับ Styles และ Theme

#### 5.1 ปรับ Tailwind Config
เพิ่ม custom colors ใน `tailwind.config.ts`:
```typescript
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
    }
  }
}
```

#### 5.2 ปรับ Global Styles
เพิ่ม animations ใน `app/globals.css`:
```css
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.fade-in {
  animation: fadeIn 0.22s ease-out;
}
```

### Phase 6: Integration กับ Backend

#### 6.1 API Endpoints
ตรวจสอบและเชื่อมต่อกับ:
- `GET /api/courses` - รายการวิชา
- `GET /api/lesson-plans` - แผนการสอน
- `GET /api/assessment-items` - ข้อสอบ
- `GET /api/student-performances` - คะแนน
- `GET /api/analytics/*` - ข้อมูลวิเคราะห์

#### 6.2 State Management
พิจารณาใช้:
- React Context สำหรับ global state
- Zustand หรือ Jotai สำหรับ complex state
- React Query สำหรับ data fetching

## ไฟล์ที่ต้องสร้าง/แก้ไข

### สร้างใหม่
1. `frontend/components/kru/kru-sidebar.tsx` - Sidebar component
2. `frontend/components/kru/kru-layout.tsx` - Layout wrapper
3. `frontend/components/kru/course-card.tsx` - Course card component
4. `frontend/components/kru/workspace-tabs.tsx` - Tab system
5. `frontend/components/kru/analytics-dashboard.tsx` - Analytics dashboard
6. `frontend/components/kru/hitl-panel.tsx` - HITL verification panel
7. `frontend/app/plugins/kru/layout.tsx` - Page layout
8. `frontend/app/plugins/kru/analytics/page.tsx` - Analytics page

### แก้ไข
1. `frontend/app/plugins/kru/page.tsx` - ปรับใช้ layout ใหม่
2. `frontend/tailwind.config.ts` - เพิ่ม custom colors
3. `frontend/app/globals.css` - เพิ่ม animations

## ลำดับความสำคัญ (Priority)

### High Priority (ต้องทำก่อน)
1. ✅ **สร้าง Sidebar Menu** - สิ่งที่ user ระบุว่าต้องมี
2. ✅ **ปรับ Layout หลัก** - รองรับ sidebar
3. ✅ **ปรับ Course Cards** - ให้สวยงามตาม mockup

### Medium Priority
4. ปรับ Workspace เป็น 3-column layout
5. เพิ่ม Tab system
6. ปรับ Modal และ forms

### Low Priority
7. เพิ่ม Analytics dashboard
8. เพิ่ม AI features
9. ปรับ styles และ animations

## ตัวอย่าง Code Structure

### KruSidebar Component
```typescript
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

export function KruSidebar({ 
  activeSection, 
  onSectionChange 
}: KruSidebarProps) {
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

## Testing Plan

### Unit Tests
- Test sidebar navigation
- Test filter functionality
- Test course card rendering
- Test tab switching

### Integration Tests
- Test full workflow: select course → workspace → analytics
- Test data flow from backend
- Test responsive design

### E2E Tests
- Test user journey from login to analytics
- Test file upload workflow
- Test report generation

## เวลาโดยประมาณ (Estimated Time)

- Phase 1 (Sidebar): 4-6 hours
- Phase 2 (Course Hub): 3-4 hours
- Phase 3 (Workspace): 6-8 hours
- Phase 4 (Analytics): 8-10 hours
- Phase 5 (Styles): 2-3 hours
- Phase 6 (Integration): 4-6 hours

**Total: 27-37 hours**

## Dependencies

### External Libraries
- lucide-react (icons) - มีอยู่แล้ว
- chart.js (charts) - ต้องเพิ่ม
- recharts (React chart library) - แนะนำใช้แทน chart.js

### Internal Components
- shadcn/ui components - มีอยู่แล้ว
- Custom KRU components - ต้องสร้าง

## Notes

- รักษา functionality ที่มีอยู่ในปัจจุบัน
- ใช้ TypeScript ทั้งหมด
- รักษา responsive design
- ใช้ Thai language ทั้งหมด
- ทดสอบ accessibility (WCAG AA)
