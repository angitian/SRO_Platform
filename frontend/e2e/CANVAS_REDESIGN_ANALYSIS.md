# รายงานการวิเคราะห์แนวคิด Lean & Spatial Canvas Redesign
# สำหรับ SRO Platform V2

**วันที่จัดทำ:** 10 สิงหาคม 2026
**โดย:** Devin AI Assistant
**โปรเจกต์:** SRO_app_V2 (Frontend)
**เวอร์ชันเอกสาร:** 1.0
**สถานะ:** เอกสารวิเคราะห์ — ยังไม่เริ่มดำเนินการ (เก็บไว้สำหรับ Roadmap)

---

## สารบัญ

1. [บทสรุปผู้บริหาร](#1-บทสรุปผู้บริหาร)
2. [แนวคิดที่เสนอ](#2-แนวคิดที่เสนอ)
3. [โครงสร้าง Layout สไตล์ Lean-Spatial](#3-โครงสร้าง-layout-สไตล์-lean-spatial)
4. [การทำงานบนกระดาน Node-Based Interaction](#4-การทำงานบนกระดาน-node-based-interaction)
5. [วิธีการทำ HITL บนหน้ากระดาน](#5-วิธีการทำ-hitl-บนหน้ากระดาน)
6. [การวิเคราะห์ Scope of Change](#6-การวิเคราะห์-scope-of-change)
7. [ประเมินการลด Friction](#7-ประเมินการลด-friction)
8. [Effort Estimate](#8-effort-estimate)
9. [ทางเลือกในการดำเนินการ](#9-ทางเลือกในการดำเนินการ)
10. [คำแนะนำ](#10-คำแนะนำ)

---

## 1. บทสรุปผู้บริหาร

### แนวคิด

เปลี่ยน UI หน้าอัปโหลดจาก **Tab-based Form** เป็น **Node-based Canvas** ที่ให้ครูลากไฟล์มาวางบนกระดาน แล้วลากเส้นเชื่อมโยงแผนการสอน → ข้อสอบ → คะแนน เพื่อผูก Context โดยอัตโนมัติ

### ผลการวิเคราะห์

| มิติ | คะแนน | หมายเหตุ |
|------|:---:|---------|
| ลด Friction จาก audit | ⭐⭐⭐⭐⭐ | แก้ปัญหาแทบทุกจุดที่พบจาก audit |
| Feasibility ทางเทคนิค | ⭐⭐⭐⭐ | React Flow ทำได้, API layer ใช้ซ้ำได้ |
| Effort | 🔴 สูงมาก | 9-13 สัปดาห์, รื้อ ~7,500 บรรทัด |
| ความเสี่ยง | 🔴 สูง | Learning curve, mobile, accessibility |
| Timing | 🟡 ยังไม่ควรทำตอนนี้ | ควรแก้บั๊ก + ปล่อย MVP ก่อน |

### คำแนะนำหลัก

**เก็บแนวคิดนี้ไว้สำหรับเวอร์ชัน 3.0** — ตอนนี้เน้นแก้บั๊กจาก audit report และปล่อย MVP ก่อน แล้วใช้ **Incremental Improvements** (ทางเลือก C) เพื่อลด friction โดยไม่ต้องรื้อ architecture

---

## 2. แนวคิดที่เสนอ

### 2.1 ภาพรวม

จากโครงสร้าง UI และฟิลด์ต่าง ๆ ในปัจจุบัน ถ้าเปลี่ยนหน้า UI ใหม่ให้เหลือ Sidebar และ Top Menu Bar ส่วนพื้นที่ทำงานเป็นกระดานโล่ง ๆ โดยมีแนวคิดดังนี้:

1. **Canvas-based workspace** — กระดานโล่งที่ให้ครูลากวัตถุ (Nodes) มาวางและเชื่อมโยงกัน
2. **Node-based interaction** — แทนการกรอก Form ยาว ๆ ใช้การลากการ์ดมาวาง
3. **Visual HITL** — Badge สถานะบนการ์ด + Side Drawer แทน Pop-up Modal
4. **Integrated analytics** — ปุ่มวิเคราะห์บนกระดาน วิ่งตามเส้นสายพานที่ครูลากไว้

### 2.2 Wireframe

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 📍 หน้ากระดาน (Canvas)                                                       │
│                                                                             │
│   [ 📋 การ์ดแผนการสอน ]                                                     │
│            │                                                                │
│            ▼                                                                │
│   [ 📝 การ์ดชุดข้อสอบ ] ──( สกัดพบ 20 ข้อ )                                    │
│            │                                                                │
│            ▼                                                                │
│   [ ⚠️ การ์ดคะแนนสอบ ] ──► [ 🟡 HITL Badge: รอครูยืนยัน 3 จุด ]                │
│            │                       │                                        │
│            │                       └──► คลิกการ์ดแล้วสไลด์ Drawer ขวา         │
│            ▼                            เพื่อแก้ Column / ชื่อเด็ก           │
│   [ ⚡ ปุ่มวิเคราะห์รายเทอม ]                                                │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. โครงสร้าง Layout สไตล์ Lean-Spatial

### 3.1 Top Menu (มินิมอล)

| Element | รายละเอียด |
|---------|-----------|
| Dropdown เลือกปีการศึกษา/เทอม | แทนการสลับ course context ปัจจุบัน |
| ➕ สร้างห้อง/วิชาใหม่ | Quick action สำหรับสร้าง classroom |
| Status กุญแจ Zero-Knowledge 🔒 | แสดงสถานะ keyring (มีกุญแจ/ไม่มีกุญแจ) |

### 3.2 Left Sidebar (Lean)

- โชว์รายชื่อ "ห้องเรียน / รายวิชา" ที่ครูสร้างไว้ (เช่น คณิตศาสตร์ ป.6/1)
- เมื่อกดเลือกห้อง หน้าจอหลักจะกลายเป็น "กระดานทำงานโล่ง ๆ (Workspace Canvas)" ของวิชานั้นทันที

### 3.3 Main Canvas (กระดานโล่ง)

- หน้ากระดานว่าง ๆ ที่ให้ครูลากวัตถุ (Nodes) มาวางและเชื่อมโยงกัน
- รองรับการซูม (zoom) และเลื่อน (pan) สำหรับจัดการหลาย nodes

---

## 4. การทำงานบนกระดาน (Node-Based Interaction)

### 4.1 Node Types

| Node | Trigger | สิ่งที่เกิด |
|------|---------|------------|
| 📋 **การ์ดแผนการสอน** (Lesson Plan Node) | ลากไฟล์ PDF/DOCX มาวางบนกระดาน | เกิดเป็นการ์ดแผนการสอน พร้อม metadata ที่ AI scan |
| 📝 **การ์ดชุดข้อสอบ** (Exam/Assessment Node) | ลากไฟล์ข้อสอบมาวาง | เกิดเป็นการ์ดชุดข้อสอบ พร้อม Wave 1 scan |
| 📊 **การ์ดตารางคะแนน** (Score Node) | ลากไฟล์ Excel คะแนนมาวาง | เกิดเป็นการ์ดตารางคะแนน พร้อม score preview |

### 4.2 การลากเส้นเชื่อมโยง (Connecting Nodes)

```
[ 📋 การ์ดแผนการสอน ] ────► [ 📝 การ์ดชุดข้อสอบ ] ────► [ 📊 การ์ดคะแนนสอบ ]
         │                            │                           │
         │ การผูก context             │ การผูก exam_batch        │ การผูก classroom
         │ อัตโนมัติ                  │ อัตโนมัติ                 │ อัตโนมัติ
```

การลากเส้นนี้คือการ "ผูก Context โดยอัตโนมัติ" — ไม่ต้องนั่งกดเลือก Dropdown ผูกแผนใน Modal อีกต่อไป

### 4.3 เปรียบเทียบกับปัจจุบัน

| ขั้นตอน | ปัจจุบัน (Form-based) | Canvas |
|---------|----------------------|--------|
| อัปโหลดแผนการสอน | กรอก planName → เลือกไฟล์ → กด scan → เลือก OBEC → กดอัปโหลด | ลากไฟล์วาง → การ์ดเกิดอัตโนมัติ → แก้ไขบนการ์ด → ยืนยัน |
| ผูกข้อสอบกับแผน | คลิกปุ่ม → Modal เปิด → เลือกแผน → กดยืนยัน → ปิด Modal | ลากเส้นจากข้อสอบไปแผน |
| ผูกคะแนนกับข้อสอบ | เลือก examBatch จาก dropdown | ลากเส้นจากคะแนนไปข้อสอบ (auto-select exam_batch_id) |
| ดูภาพรวม | สลับ Tab ไปมา | เห็นทุกอย่างบน Canvas เดียว |

---

## 5. วิธีการทำ HITL บนหน้ากระดาน

### 5.1 Badge Status System

| Badge | ความหมาย | Trigger |
|-------|---------|---------|
| 🟢 เขียว (Ready) | สกัดรหัสนักเรียนและจับคู่ Column คะแนนครบ 100% | Auto หลัง AI ประมวลผลสำเร็จ |
| 🟡 เหลือง (HITL Needed) | มีรายชื่อที่ถอดรหัสไม่ตรง หรือ Column คะแนนที่ยังไม่ได้ผูกตัวชี้วัด | Auto หลัง AI ประมวลผลพบปัญหา |
| 🔴 แดง (Error) | ไฟล์เสียหาย, scan ไม่สำเร็จ, API error | Auto หลัง error |

### 5.2 Side Drawer Inspection

- ครูคลิกที่การ์ดใบที่มีป้ายสีเหลือง
- แผงควบคุมสไลด์ (Side Drawer) สั้น ๆ จะเด้งออกมาทางขวามือ
- ให้ครูตรวจดูชื่อเด็ก หรือกดเลือก Column คะแนนให้ถูกต้อง
- เมื่อครูกด [ยืนยัน] ป้ายบนการ์ดจะเปลี่ยนเป็น 🟢 สีเขียวทันที

### 5.3 Trigger AI Analysis

- เมื่อการ์ดทุกใบที่ลากเชื่อมกันขึ้นป้ายสีเขียวเรียบร้อย
- ครูแค่กดปุ่ม [⚡ สรุปผลสัมฤทธิ์ภาพรวม] บนกระดาน
- AI จะวิ่งตามเส้นสายพานที่ครูลากเชื่อมไว้ รวบรวมข้อมูล [แผน + ข้อสอบ + คะแนน] ไปประมวลผลเป็นรายงานรายเทอม

---

## 6. การวิเคราะห์ Scope of Change

### 6.1 ขนาดโค้ดที่เกี่ยวข้อง

| Layer | Component | ขนาด | ต้องเปลี่ยน? |
|-------|-----------|------|:---:|
| **Page** | `page.tsx` | 2,050 บรรทัด | 🔴 เขียนใหม่ทั้งหมด |
| **Tabs** | TabUploadLesson + TabAssessment + TabPerformance + TabAnswerKey | 1,591 บรรทัด | 🔴 เขียนใหม่เป็น Node Cards |
| **Preview/Form** | SmartPreviewPanel + OBECSelector | 700 บรรทัด | 🔴 เขียนใหม่เป็น Card UI |
| **HITL Modals** | ScoreMappingModal + LpHitlPopup + PlanSelectorModal | 1,481 บรรทัด | 🔴 เขียนใหม่เป็น Side Drawer |
| **Analytics** | analytics-dashboard + ScoreAnalyticsPanel + DetailedReportModal | 1,763 บรรทัด | 🟡 ปรับปรุงบางส่วน |
| **API Layer** | `kru-api.ts` | 676 บรรทัด | 🟢 ใช้ซ้ำได้เกือบหมด |
| **Lib** | keyring, obec.ts, pdpa-utils | ~500 บรรทัด | 🟢 ใช้ซ้ำได้ 100% |
| **รวมที่ต้องเปลี่ยน** | | **~7,500 บรรทัด** | **≈ เขียนใหม่ 80% ของ workspace module** |

### 6.2 สิ่งที่ใช้ซ้ำได้ (ไม่ต้องเปลี่ยน)

- ✅ Backend API ทั้งหมด (18 endpoints)
- ✅ `kru-api.ts` — API client layer
- ✅ `keyring.ts` — Encryption key management
- ✅ `obec.ts` — OBEC canonical subjects
- ✅ `pdpa-utils.ts` — PDPA helper functions
- ✅ Database models และ schema
- ✅ Authentication flow

### 6.3 สิ่งที่ต้องสร้างใหม่

- 🔴 Canvas engine (React Flow / xyflow)
- 🔴 Node Card components (3-4 types)
- 🔴 Connection/Edge logic + validation
- 🔴 Side Drawer component
- 🔴 Badge Status system
- 🔴 Canvas-level state orchestration
- 🔴 Drag-and-drop file upload handler
- 🔴 Canvas-based analytics trigger

---

## 7. ประเมินการลด Friction

### 7.1 Friction ที่แก้ได้ (เทียบกับ Audit Report)

| Friction ปัจจุบัน | แนวคิดใหม่แก้ได้? | หมายเหตุ |
|------------------|:---:|---------|
| `sourceType` ไม่ถูกส่ง → ส่วน UI ไม่แสดง | ✅ | ไม่มี prop ให้ลืมส่ง — card type กำหนด UI โดยอัตโนมัติ |
| ต้องเลือกแผนใน Modal เพื่อผูกข้อสอบ | ✅✅ | ลากเส้นเชื่อม = ผูก context อัตโนมัติ ดีกว่า Modal มาก |
| `exam_name` / `exam_title` ซ้ำซ้อน | ✅ | node มี metadata ชุดเดียว ไม่มี duplicate |
| Dropdown ประเภทการสอบไม่สอดคล้อง | ✅ | node type กำหนดประเภท — ไม่ต้องมี dropdown แยก |
| `weekNo` เป็น dead state | ✅ | ไม่ต้องมีฟิลด์ที่ไม่ใช้ |
| ต้องสลับ Tab เพื่อดูภาพรวม | ✅✅ | Canvas เห็นทุกอย่างในหน้าเดียว |
| Score HITL ผ่าน Modal ใหญ่ | ✅ | Side Drawer เบากว่า Modal จริง |
| ต้องกลับไปหน้า Analytics แยก | ✅ | ปุ่มวิเคราะห์อยู่บน canvas เลย |
| `year`/`semester` ใน SmartPreviewPanel เป็น dead state | ✅ | node inherit จาก course context โดยตรง |
| `academic_year`/`semester` ใน TabAssessment ไม่ส่งไป API | ✅ | node metadata ถูก sync อัตโนมัติเมื่อเชื่อมกับ course |

**สรุป: แก้ friction ที่พบจาก audit ได้ 100%** — นี่คือจุดแข็งที่สุดของแนวคิดนี้

### 7.2 Friction ใหม่ที่อาจเกิดขึ้น

| Friction ใหม่ | รายละเอียด | ระดับ |
|--------------|------------|-------|
| **Learning Curve** | ครูไทยส่วนใหญ่คุ้นกับ Form > Canvas — อาจใช้เวลาเรียนรู้ 1-2 สัปดาห์ | สูง |
| **Spatial Management** | ครูต้องจัดระเบียบ node เอง — ถ้ามี 10 แผน + 5 ข้อสอบ + 3 ชุดคะแนน พื้นที่จะรก | ปานกลาง |
| **Mobile ไม่รองรับ** | Canvas + drag-and-drop เป็น mouse-first interaction — บนมือถือ/แท็บเล็ตใช้งานยาก | สูง |
| **Accessibility (WCAG)** | Screen reader ไม่สามารถอ่าน canvas node ได้ — ผิดมาตรฐาน accessibility | ปานกลาง |
| **Overkill สำหรับ use case ง่าย** | ถ้าครูแค่อยากอัปโหลดแผนการสอน 1 แผน — form 3 ช่องเร็วกว่าลากการ์ด + จัดวาง | ปานกลาง |
| **State persistence ซับซ้อน** | ต้องบันทึกตำแหน่ง node, การเชื่อมต่อ, zoom level ลง database | ปานกลาง |

---

## 8. Effort Estimate

### 8.1 Timeline (1 Developer)

| Phase | งาน | เวลา |
|-------|-----|:---:|
| 1 | Setup React Flow/xyflow + Canvas พื้นฐาน + Top Menu + Sidebar | 2 สัปดาห์ |
| 2 | Node Cards: LessonPlanNode, ExamNode, ScoreNode + Drag-and-drop upload handler | 2-3 สัปดาห์ |
| 3 | Connection Lines + Auto-context linking + Validation rules | 1-2 สัปดาห์ |
| 4 | HITL Side Drawer + Badge Status System + Auto-refresh | 2 สัปดาห์ |
| 5 | Analytics Trigger + Pipeline orchestration บน canvas | 1-2 สัปดาห์ |
| 6 | Testing + Edge Cases + Accessibility fallback + Mobile responsive | 1-2 สัปดาห์ |
| **รวม** | | **9-13 สัปดาห์** |

### 8.2 Dependencies

| Dependency | สถานะ | หมายเหตุ |
|-----------|--------|---------|
| React Flow / xyflow | ต้องติดตั้ง | MIT license, เหมาะกับงานนี้ |
| Backend API | ไม่ต้องเปลี่ยน | API ปัจจุบันรองรับอยู่แล้ว |
| Design System | ต้องออกแบบใหม่ | Node card design, badge system, drawer |
| User Testing | จำเป็น | ต้องทดสอบกับครูจริงก่อน release |

---

## 9. ทางเลือกในการดำเนินการ

### 9.1 ทางเลือก A: Full Rewrite (ตามแนวคิดทั้งหมด)

- **Effort:** 9-13 สัปดาห์
- **ข้อดี:** UI ล้ำสมัย, แก้ทุก friction point, สร้างความแตกต่างจากคู่แข่ง
- **ข้อเสีย:** ใช้เวลานาน, เสี่ยงสูง, ผู้ใช้ปัจจุบันอาจต่อต้าน, mobile ไม่รองรับ
- **เหมาะถ้า:** นี่คือ product หลักที่จะขาย และกลุ่มเป้าหมายเป็น power users ที่ใช้ desktop

### 9.2 ทางเลือก B: Hybrid — Canvas เฉพาะ Analytics Overview (แนะนำ)

- **Effort:** 3-4 สัปดาห์
- **แนวทาง:**
  - คง form-based upload ไว้ (มันทำงานได้ดีสำหรับการอัปโหลดทีละรายการ)
  - เพิ่ม **Canvas Overview หน้าใหม่** ที่แสดง nodes ของข้อมูลที่อัปโหลดแล้ว + เส้นเชื่อม + ปุ่ม Trigger AI
  - Canvas เป็น read-only visualization + trigger — ไม่ใช่ input method
  - HITL ยังใช้ Side Drawer แทน Modal (ปรับปรุงแยก)
- **ข้อดี:** ได้ visual overview + connection lines โดยไม่ต้องรื้อ upload flow ทั้งหมด
- **ข้อเสีย:** ยังต้องใช้ form อัปโหลด, ยังต้องใช้ modal เลือกแผน (แต่แก้แยกได้)
- **เหมาะถ้า:** ต้องการ visual overview เป็นตัวเสริม ไม่ใช่ตัวหลัก

### 9.3 ทางเลือก C: Incremental — แก้ friction ทีละจุด ไม่เปลี่ยน architecture (แนะนำสำหรับ MVP)

- **Effort:** 2-3 สัปดาห์
- **แนวทาง:**
  1. แก้บั๊ก `sourceType` (1 บรรทัด)
  2. รวม `exam_name`/`exam_title` (30 นาที)
  3. สร้าง enum ร่วมประเภทการสอบ (2-3 ชม.)
  4. เปลี่ยน PlanSelectorModal เป็น inline dropdown แทน (1-2 วัน)
  5. เปลี่ยน ScoreMappingModal เป็น Side Drawer (3-5 วัน)
  6. เพิ่ม Badge Status บน uploaded items (1-2 วัน)
  7. ตัดฟิลด์ dead state (1-2 วัน)
  8. เพิ่ม Pre-test/Post-test ใน TabAssessment dropdown (1 ชม.)
- **ข้อดี:** เสี่ยงต่ำ, ใช้เวลาไม่นาน, แก้ปัญหาจริงที่พบจาก audit, ปล่อย MVP ได้เร็ว
- **ข้อเสีย:** ยังเป็น tab-based, ไม่มี canvas visual overview
- **เหมาะสำหรับ:** ตอนนี้ — ก่อนปล่อย MVP

---

## 10. คำแนะนำ

### 10.1 คำแนะนำสำหรับตอนนี้ (Short-term)

**ทำทางเลือก C: Incremental Improvements** — แก้บั๊กจาก Audit Report ก่อน:

| Priority | งาน | Effort |
|:---:|------|:---:|
| 🔴 | แก้ `sourceType` prop ใน TabUploadLesson | 1 บรรทัด |
| 🔴 | อัปเดต SmartPreviewPanel subject list เป็น OBEC canonical | 30 นาที |
| 🟡 | รวม `exam_name`/`exam_title` | 30 นาที |
| 🟡 | สร้าง enum ร่วมประเภทการสอบ + เพิ่ม Pre/Post-test ใน TabAssessment | 2-3 ชม. |
| 🟡 | เพิ่ม Badge Status บน uploaded items list | 1-2 วัน |
| 🟢 | เปลี่ยน ScoreMappingModal เป็น Side Drawer | 3-5 วัน |
| 🟢 | ตัดฟิลด์ dead state (weekNo, lessonTitle, year, semester) | 1-2 วัน |

**รวม effort: ~2 สัปดาห์ → ปล่อย MVP ได้**

### 10.2 คำแนะนำสำหรับระยะกลาง (Medium-term)

**ทำทางเลือก B: Canvas Overview** — หลังจาก MVP stable แล้ว:

- เพิ่มหน้า Canvas Overview แบบ read-only
- แสดง nodes + connections จากข้อมูลที่อัปโหลดแล้ว
- ปุ่ม Trigger AI Analysis บน canvas
- **Effort:** 3-4 สัปดาห์

### 10.3 คำแนะนำสำหรับระยะยาว (Long-term)

**ประเมินทางเลือก A: Full Canvas Redesign** — หลังจาก:
- ได้ feedback จากผู้ใช้จริงบน MVP
- ได้ข้อมูลว่า teachers ใช้ feature ไหนบ่อยที่สุด
- ได้ข้อมูลว่า mobile usage เป็นสัดส่วนเท่าไหร่
- มีทีมพัฒนาเพียงพอ (2+ developers)

---

## จบรายงาน

**รายงานฉบับนี้จัดทำโดย Devin AI Assistant สำหรับ SRO Platform V2**
**วันที่:** 10 สิงหาคม 2026
**เวอร์ชัน:** 1.0
**สถานะ:** เอกสารวิเคราะห์ — ยังไม่เริ่มดำเนินการ
**หมายเหตุ:** เก็บไว้สำหรับ Roadmap หลังจากปล่อย MVP
