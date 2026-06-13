# 📊 Analytics Dashboard — UX/UI Blueprint

> **บทวิเคราะห์การออกแบบหน้าแสดงผล** ที่เป็นมิตรกับผู้ใช้มากที่สุดสำหรับระบบ SRO Analytics Hub  
> **Version:** 2.0 | **Updated:** 2026-05-24 | อัปเดตตาม `KRU_PLUGIN_DATA_STORAGE.md` ครบทุก 11 ตาราง

---

## 🏗️ ภาพรวมสถาปัตยกรรมหน้าเว็บ (Page Architecture Overview)

```
┌─────────────────────────────────────────────────────────────────┐
│  HEADER: ชื่อวิชา · ห้อง · ปีการศึกษา · เทอม                    │
├──────────────┬──────────────────────────────────────────────────┤
│              │  [TAB 1: 🗄️ DB]  [TAB 2: 🤖 AI]  [TAB 3: 👤 SRO] │
│  SHARED      ├──────────────────────────────────────────────────┤
│  SIDEBAR     │                                                  │
│  (Fixed)     │          MAIN CANVAS (Dynamic Swap)              │
│              │                                                  │
│  ─────────   │                                                  │
│  Accordion   │                                                  │
│  Filters     │                                                  │
│              │                                                  │
└──────────────┴──────────────────────────────────────────────────┘
```

---

## 🗂️ หน้าที่ 1: Course Asset Workspace (Group 1 — แกนวัตถุดิบ)

> ตอบโจทย์: ครูเตรียมข้อมูล → สร้างแผน → อัปโหลดคะแนน → ตรวจสอบ SRO Pipeline

### Layout: 3 คอลัมน์แนวราบ

```
┌────────────────────┬─────────────────────────┬───────────────────────────────┐
│  📚 คอลัมน์ซ้าย      │  📋 คอลัมน์กลาง           │  🔗 คอลัมน์ขวา (SRO Pipeline) │
│  แผน + ข้อสอบ       │  ตั้งค่า + อัปโหลด         │                               │
│                    │                         │  SRO Relationship Types:      │
│  ✓ แผน ม.1/1       │  ชื่อชุดข้อสอบ: ___       │  teaches  LO-01→Activity ✅   │
│    หน่วยที่ 1        │  เลือกห้อง: [ม.1/1]       │  assesses LO-02→Item-05 ✅    │
│    extraction: 0.92 │                         │  requires LO-03→LO-01 ✅      │
│    status: ✅ done  │  📎 Drag & Drop           │  builds_on Activity→LO ✅     │
│                    │  ไฟล์คะแนน.csv            │  supports Resource→LO ⚠️     │
│  ✓ แผน ม.1/2       │                         │  demonstrates STD→Skill ✅    │
│    status: ⏳ pending│  [ความมั่นใจ AI: 0.87]    │                               │
│                    │                         │  strength: ████ 0.91          │
│  [lesson_plans     │  [📊 OBEC/MOE Alignment] │  confidence: ████ 0.87        │
│   × objectives     │  curriculum_standards    │                               │
│   × sro_rel]       │  check                  │  [ยืนยันบันทึก DB]             │
└────────────────────┴─────────────────────────┴───────────────────────────────┘
```

**DB Tables involved:**
| คอลัมน์ | Table | Field สำคัญ |
|---|---|---|
| ซ้าย | `lesson_plans` × `learning_objectives` | `processing_status`, `extraction_confidence`, `unit_number`, `unit_title` |
| ซ้าย | `learning_objectives` | `objective_type`, `cognitive_domain`, `psychomotor_domain`, `affective_domain`, `difficulty_level` |
| กลาง | `academic_contexts` | `subject_area`, `grade_level`, `semester`, `class_size` |
| กลาง | `curriculum_standards` | `standard_code`, `standard_name`, `standard_body` (OBEC/MOE) |
| ขวา | `kru_sro_relationships` | `relationship_type` (ทั้ง 6 ประเภท), `relationship_strength`, `confidence_score` |
| ขวา | `assessment_items` | `assessment_type`, `cognitive_demand`, `difficulty_level` |

---

## 📊 หน้าที่ 2: Executive & AI Analytics Hub (Group 2 + Group 3)

### Layout: Shared Sidebar + 3-Tab Canvas

```
┌──────────────────────────────────────────────────────────────────────┐
│ SHARED SIDEBAR (ล็อกค่าตลอด — ไม่รีเซ็ตเมื่อสลับแท็บ)                  │
│                                                                      │
│ [▼ กลุ่มสาระ]   คณิตศาสตร์ ✕                                         │
│ [▼ ปี/เทอม ]   2567/1 ✕                                              │
│ [▼ ห้องเรียน]  ม.1/1 ✕  ม.1/2 ✕                                     │
│ [▼ ชุดข้อสอบ]  ปลายภาค ✕                                             │
│                                                                      │
│ [ประมวลผล] ← กดเพื่อ Refresh ทุก Tab พร้อมกัน                        │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 🗄️ TAB 1: สถิติดิบฐานข้อมูล (Instant DB Dashboard)

> **Data Latency:** < 2 วินาที | **Source:** SQL + Materialized Views

### UX Priority: Zero AI — ตัวเลขอย่างเดียว เห็นปั๊บรู้ปั๊บ

```
┌──────────────────────────────────────────────────────────────────┐
│ 📊 SECTION 1: สถิติมูลฐาน (Hard Stats)                           │
│                                                                  │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────────────┐ │
│  │ Mean   │ │  SD    │ │ Pass%  │ │Red Zone│ │ class_size     │ │
│  │ 76.4%  │ │ 11.2   │ │ 72.5%  │ │  8 คน │ │  35 คน        │ │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────────────┘ │
│                                                                  │
│  [Bar Chart: Score Distribution]                                 │
│  [Hake's Gain Index Chart — diagnostic(Pre) vs summative(Post)]  │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 🧠 SECTION 2: Bloom's Heatmap Matrix — 3 พิสัย × Assessment Type │
│                                                                  │
│  [Tab: 🧠 พุทธิพิสัย] [🖐 ทักษะพิสัย] [❤️ จิตพิสัย]               │
│                                                                  │
│  Level      │ Formative │ Midterm  │ Final   │ Difficulty       │
│  Remember   │ 🟢 92%   │ 🟢 88%  │ 🟢 95%  │ ⭐⭐             │
│  Understand │ 🟢 85%   │ 🟢 82%  │ 🟢 88%  │ ⭐⭐⭐           │
│  Apply      │ 🟡 72%   │ 🟡 68%  │ 🟡 75%  │ ⭐⭐⭐           │
│  Analyze    │ 🟡 65%   │ 🔴 58%  │ 🟡 68%  │ ⭐⭐⭐⭐         │
│  Evaluate   │ 🔴 58%   │ 🔴 52%  │ 🔴 62%  │ ⭐⭐⭐⭐⭐       │
│  Create     │ 🔴 45%   │ 🔴 42%  │ 🔴 55%  │ ⭐⭐⭐⭐⭐       │
│                                                                  │
│  * สีเซลล์: 🟢 ≥80% · 🟡 60–79% · 🔴 <60%                       │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 📏 SECTION 3: Curriculum Standards Alignment (OBEC/MOE)          │
│                                                                  │
│  มาตรฐาน           │ ห้อง  │ Covered │ Score  │ Status          │
│  ค1.1 (OBEC)       │ ม.1/1 │ 3/4 LO │ 75%   │ 🟡 ต้องปรับ      │
│  ค1.2 (OBEC)       │ ม.1/1 │ 2/2 LO │ 100%  │ 🟢 ผ่าน          │
│  ค2.1 (MOE)        │ ม.1/1 │ 1/3 LO │ 33%   │ 🔴 ไม่ผ่าน        │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 🔬 SECTION 4: Item Analysis + Distractor Analysis               │
│                                                                  │
│  ข้อสอบ              │ p-val │ r-val │ Difficulty │ Status       │
│  ข้อ 1: บวกเศษส่วน   │  92%  │  88%  │ ⭐⭐        │ ง่ายเกิน🟡   │
│  ข้อ 4: การแก้สมการ  │  45%  │  52%  │ ⭐⭐⭐⭐     │ ปกติ 🟢      │
│  ข้อ 5: กำลังสอง     │  25%  │  35%  │ ⭐⭐⭐⭐⭐   │ ยากเกิน 🔴   │
│                                                                  │
│  Distractor: ข้อ 5 ตัวเลือก C ไม่มีคนเลือก (0 คน) ⚠️              │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 📉 SECTION 5: Behavioral Scatter (เวลา vs คะแนน + attempts)     │
│                                                                  │
│  Y%                                                              │
│  100│         ● ●(อาจเดา)                                       │
│   75│    ●●●●●                                                   │
│   50│  ●●    ●●                                                  │
│   25│●          ●(สับสน)                                        │
│     └─────────────────── time(min)                              │
│                                                                  │
│  [Filter: attempts=1 / attempts>1 (ทำซ้ำ)]                      │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 🌳 SECTION 6: SRO Knowledge Map (prerequisite chain)             │
│                                                                  │
│  [Color by relationship_type]                                    │
│  🔵 teaches  🟢 assesses  🟡 requires                            │
│  🟠 builds_on  🔴 supports  🟣 demonstrates                     │
│                                                                  │
│  Node opacity = relationship_strength (0.0–1.0)                 │
│  ! ไอคอน = extraction_confidence < 0.7                          │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 📋 SECTION 7: รายชื่อนักเรียน + Risk Badge                      │
│                                                                  │
│  STD-001  76%  🟢  ♿special_needs: none  [🤖]                   │
│  STD-003  45%  🔴  ♿special_needs: dyslexia  [🤖]               │
│  STD-007  58%  🟡  [🤖] ← คลิก → auto-select Tab 3             │
│                                                                  │
│           [🔮 เปิดศูนย์วิเคราะห์ AI] ← → Tab 2                 │
└──────────────────────────────────────────────────────────────────┘
```

**DB Fields — Tab 1:**
| Widget | Table | Field |
|---|---|---|
| Mean, SD, class_size | `student_performances`, `academic_contexts` | `percentage`, `class_size` |
| Bloom Heatmap (พุทธิพิสัย) | `learning_objectives` × `student_performances` | `bloom_taxonomy_level`, `score`, `cognitive_domain` |
| Bloom Heatmap (ทักษะพิสัย) | `learning_objectives` × `student_performances` | `psychomotor_domain` |
| Bloom Heatmap (จิตพิสัย) | `learning_objectives` × `student_performances` | `affective_domain` |
| Difficulty column | `learning_objectives`, `assessment_items` | `difficulty_level` (1–5) |
| Curriculum Alignment | `curriculum_standards` × `learning_objectives` | `standard_code`, `standard_name`, `standard_body` |
| Item Analysis | `assessment_items` × `student_performances` | `student_response`, `correct_answer`, `difficulty_level` |
| Behavioral Scatter | `student_performances` | `time_taken_minutes`, `percentage`, `attempts` |
| Knowledge Map | `kru_sro_relationships` | `relationship_type` (6 ประเภท), `relationship_strength`, `confidence_score` |
| special_needs badge | `students` | `special_needs` |

---

## 🤖 TAB 2: บอร์ดวิเคราะห์ AI (AI Macro Workspace)

> **Data Latency:** 3–10 วินาที (AI processing) | **Source:** `ai_analysis_reports`  
> **Prompt Types:** `classroom_summary` · `grade_analysis` · `curriculum_alignment` · `discrepancy_check`

### UX Priority: Editable Textarea — ครูแก้ไขได้สด ๆ หน้าจอ

```
┌──────────────────────────────────────────────────────────────────┐
│ 🏫 BLOCK 1: AI Classroom Summary (Short-term + Long-term)        │
│                                                                  │
│  [▶ รัน AI] [✍️ Edit] [🔄 Short-term | 📅 Long-term]             │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ ห้อง ม.1/1 คะแนนเฉลี่ย 76.4% — พุทธิพิสัยผ่าน Remember/  │  │
│  │ Understand ดี แต่ขาดทักษะ Analyze และ ทักษะพิสัย (Apply)  │  │
│  │ โดยเฉพาะหัวข้อสมการกำลังสอง (Curriculum ค2.1 ยังไม่ผ่าน)  │  │
│  └────────────────────────────────────────────────────────────┘  │
│  [Long-term: กราฟเส้น Hake's g ข้ามเทอม 2565→2566→2567]         │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 📚 BLOCK 2: AI Grade Analysis & Discrepancy Alert               │
│                                                                  │
│  [▶ รัน AI] [✍️ Edit] [🔄 Short-term | 📅 Long-term]             │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ สายชั้น ม.1: ห้อง ม.1/3 ค่าเฉลี่ยต่ำสุด 68.5% และ SD สูง │  │
│  │ Curriculum Alignment ค2.1 เพียง 33% แนะนำปรับแผนฯ ก่อน   │  │
│  │ สอบปลายภาค + ตรวจสอบ objective_type=skill ทั้งหมด        │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ⚠️ Discrepancy Alert (alignment < 60%):                         │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ ห้อง ม.1/3: มาตรฐาน ค2.1 (MOE) Alignment 33% — ต้องแก้ไข │  │
│  └────────────────────────────────────────────────────────────┘  │
│  [Long-term: กราฟเส้นเปรียบเทียบข้ามปีการศึกษา]                 │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ 📈 BLOCK 3: Grade Comparison Chart (Cross-class)                │
│                                                                  │
│  ม.1/1 ███████████ 76.4%  🟢   Alignment: 88%  🟢               │
│  ม.1/2 ██████████  74.2%  🟢   Alignment: 80%  🟢               │
│  ม.1/3 ████████    68.5%  🟡   Alignment: 55%  🔴 ← flagged      │
│                                                                  │
│  [Curriculum Standards Table: OBEC/MOE standard_code per class]  │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│  [💾 บันทึกลง DB]  [📄 Export PDF รายห้อง / รายสายชั้น]          │
└──────────────────────────────────────────────────────────────────┘
```

**DB Fields — Tab 2:**
| Block | Table | Field |
|---|---|---|
| AI Classroom Summary | `ai_analysis_reports` | `narrative_text`, `report_type='classroom_summary'`, `teacher_edited_text` |
| AI Grade Analysis | `ai_analysis_reports` | `narrative_text`, `report_type='grade_analysis'` |
| Discrepancy Alert | `ai_analysis_reports` | `report_type='discrepancy_alert'` |
| Curriculum Standards | `curriculum_standards` | `standard_code`, `standard_name`, `standard_body`, `performance_indicators` |
| Alignment Score | `learning_objectives` × `kru_sro_relationships` | `curriculum_standards` JSON field, `relationship_type='assesses'` |
| Long-term Chart | `student_performances` × `academic_contexts` | `percentage`, `semester`, `academic_year` |

---

## 👤 TAB 3: รายงานรายบุคคล AI (Individual SRO Report)

> **Data Latency:** On-demand | **Source:** `student_performances` JSON + AI narrative  
> **Prompt Type:** `performance_analysis` — วิเคราะห์ผลการเรียน จุดแข็ง/ปรับปรุง/แนวโน้ม

### UX Priority: Split-Screen — คลิกซ้าย → เนื้อหาขวาเปิดทันที

```
┌────────────────────────┬───────────────────────────────────────────────┐
│  LEFT PANEL            │  RIGHT PANEL                                  │
│  รายชื่อนักเรียน         │  ฟอร์มวินิจฉัยรายบุคคล (Full SRO Report)      │
│  (Badge + special)     │                                               │
│                        │  ┌─────────────────────────────────────────┐  │
│  🔴 STD-003  45%  ♿   │  │ STD-003 — 45% — 🔴 เสี่ยงสูง             │  │
│  🔴 STD-007  52%       │  │ classroom: ม.1/1 | attempts: 1           │  │
│  🟡 STD-005  65%  ←    │  │ learning_preferences: visual learner     │  │
│  🟡 STD-009  68%       │  ├─────────────────────────────────────────┤  │
│  🟢 STD-001  86%       │  │ 🤖 AI Narrative (performance_analysis):  │  │
│  🟢 STD-002  90%       │  │ "STD-003 ได้คะแนน 45% ในสอบปลายภาค      │  │
│                        │  │ (summative) พบว่าผ่านระดับ Remember 95% │  │
│  [🔍 Filter by risk]   │  │ แต่ตกเกณฑ์ Analyze ทำข้อ 4 ผิด ใช้เวลา  │  │
│  [🔄 Short | 📅 Long]  │  │ 25 นาที confidence: 0.91..."            │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ 📊 Bloom Breakdown — 3 พิสัย            │  │
│                        │  │  [🧠 พุทธิพิสัย][🖐 ทักษะ][❤️ จิตพิสัย]   │  │
│                        │  │  Remember  ██████████ 95%  🟢           │  │
│                        │  │  Understand ████████   88%  🟢          │  │
│                        │  │  Apply     ██████      72%  🟡          │  │
│                        │  │  Analyze   ████        45%  🔴          │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ 💪 จุดแข็ง (strengths JSON)             │  │
│                        │  │  • จำได้ดีทุกสูตร (Remember 95%)       │  │
│                        │  │  • เข้าใจแนวคิดหลัก (Understand 88%)   │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ ⚠️ จุดอ่อน (weaknesses JSON)            │  │
│                        │  │  • Analyze ต่ำ 45% (ใช้เวลา 25 นาที)   │  │
│                        │  │  • ทักษะพิสัย: ยังต้องฝึกเพิ่ม          │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ 💡 ข้อเสนอแนะ (improvement_suggestions) │  │
│                        │  │  • ฝึกโจทย์ประยุกต์ Analyze เพิ่ม       │  │
│                        │  │  • จัดกลุ่มซ่อมเสริมกับ STD-007, +3    │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ 🚀 ขั้นตอนถัดไป (next_steps JSON)       │  │
│                        │  │  • ทำแบบฝึกหัด LO-02 เพิ่มเติม         │  │
│                        │  │  • สอบซ่อม diagnostic ก่อนปลายภาค      │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ 📋 Failed Objective Detail               │  │
│                        │  │  LO-02: เลขยกกำลัง                      │  │
│                        │  │  objective_type: knowledge              │  │
│                        │  │  bloom: Analyze | difficulty: ⭐⭐⭐⭐    │  │
│                        │  │  หน่วยที่ 1 — ข้อสอบข้อ 4 ผิด          │  │
│                        │  │  เวลาที่ใช้: 25 นาที | attempts: 1     │  │
│                        │  │  feedback: "ตรวจสอบวิธีคำนวณใหม่"      │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ ♿ Special Needs & Accommodations         │  │
│                        │  │  special_needs: dyslexia               │  │
│                        │  │  accommodations: extended time (+15min) │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ 👥 กลุ่มซ่อมเสริม (same Analyze deficit) │  │
│                        │  │  STD-007, STD-012, STD-015, STD-018    │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ ✍️ Teacher's Note (teacher_comments)     │  │
│                        │  │ ┌───────────────────────────────────┐  │  │
│                        │  │ │ [inline editable — autosave 30s]  │  │  │
│                        │  │ └───────────────────────────────────┘  │  │
│                        │  ├─────────────────────────────────────────┤  │
│                        │  │ [💾 บันทึก]  [📄 Export PDF รายคน]      │  │
│                        │  └─────────────────────────────────────────┘  │
└────────────────────────┴───────────────────────────────────────────────┘
```

**DB Fields — Tab 3:**
| Section | Table | Field |
|---|---|---|
| Header info | `students` | `anonymized_id` (PDPA), `classroom`, `learning_preferences` |
| AI Narrative | `ai_analysis_reports` | `narrative_text`, `confidence_score` via `performance_analysis` prompt |
| attempts | `student_performances` | `attempts` |
| Bloom 3 พิสัย | `learning_objectives` × `student_performances` | `bloom_taxonomy_level`, `cognitive_domain`, `psychomotor_domain`, `affective_domain` |
| จุดแข็ง | `student_performances` | `strengths` (JSON array) |
| จุดอ่อน | `student_performances` | `weaknesses` (JSON array) |
| ข้อเสนอแนะ | `student_performances` | `improvement_suggestions` (JSON array) |
| ขั้นตอนถัดไป | `student_performances` | `next_steps` (JSON array) |
| Failed Objective | `learning_objectives` | `title`, `objective_type`, `bloom_taxonomy_level`, `difficulty_level`, `position_in_lesson` |
| Failed Item | `assessment_items` × `student_performances` | `student_response`, `correct_answer`, `time_taken_minutes`, `attempts` |
| feedback | `student_performances` | `feedback` (AI feedback — แยกจาก teacher_comments) |
| Special Needs | `students` × `student_performances` | `special_needs`, `accommodations` |
| Teacher's Note | `student_performances` | `teacher_comments` via PATCH |
| Export PDF | API | `POST /api/reports/student/{id}/pdf` |

---

## 🔗 Cross-Tab Hyperlinking Logic (Zero Friction Navigation)

```
Tab 1 (DB Stats)
   │
   ├─ [🔮 เปิดศูนย์ AI] ──────────────────────► Tab 2 (AI Workspace)
   │   โดยที่ Sidebar Filter ไม่หลุด              โหลด Classroom Summary
   │   (context carry-over)                       ของห้องนั้นทันที
   │
   └─ [🤖 ปุ่มรายชื่อ STD-003] ───────────────► Tab 3 (SRO Report)
                                                   Auto-select STD-003
                                                   ในแถบซ้าย
                                                   เนื้อหาขวากางออกทันที

Tab 2 (AI Workspace)
   │
   └─ [📋 ดูรายบุคคล STD-003] ───────────────► Tab 3 (SRO Report)
                                                   Auto-select + scroll
```

**JavaScript Functions:**
```javascript
switchMainTab('ai-workspace')          // Tab 1 → Tab 2
switchToSROReport('STD-003')           // Tab 1/2 → Tab 3 + auto-select
selectStudentInTab3('STD-003')         // highlight ในรายชื่อซ้าย
renderSROStudentForm('STD-003')        // กาง AI narrative ฝั่งขวา
```

---

## 🎨 UX Design Principles (หลักออกแบบเพื่อความเป็นมิตรกับผู้ใช้)

### 1. ⚡ Zero Loading Surprise
- แสดง Loading Skeleton ระหว่างรอ AI
- ข้อมูล DB (Tab 1) โหลดก่อนเสมอ → ไม่มี Empty State
- AI content แสดง Spinner เล็ก ๆ ไม่บล็อก UI

### 2. 🔒 Context Lock (ไม่ให้ข้อมูลหาย)
- Sidebar Filter ล็อก state ผ่าน JavaScript variable
- สลับ Tab ไม่ทำให้ filter reset
- Teacher's Note Auto-save ทุก 30 วินาที

### 3. 🚦 Traffic Light System (สีเดียวทั้งระบบ)
| สี | ความหมาย | Performance Level |
|---|---|---|
| 🟢 เขียว | ผ่านเกณฑ์ดี | excellent / proficient |
| 🟡 เหลือง | ต้องเฝ้าระวัง | satisfactory |
| 🔴 แดง | เสี่ยงสูง | needs_improvement / unsatisfactory |

### 4. 📱 Progressive Disclosure (ไม่แสดงทุกอย่างพร้อมกัน)
- Accordion collapsible สำหรับรายละเอียดที่ไม่ต้องการทุกวัน
- Default: แสดง Summary View → คลิก Expand เพื่อดูละเอียด
- Bloom Breakdown: collapsible ในฟอร์มนักเรียนรายคน

### 5. ✍️ Inline Live Editing (แก้ได้ที่นี่ เดี๋ยวนี้)
- ทุก AI Text Block มีปุ่ม Edit → Toggle Textarea สด ๆ
- Teacher's Note: คลิกได้เลย ไม่ต้องผ่านโหมด Edit
- Auto-save State: แสดง "บันทึกแล้ว ✓" หลังพิมพ์หยุด 2 วินาที

### 6. 🎯 One-Click Action ที่ทรงพลังที่สุด
| Action | คลิกเดียว | ผลลัพธ์ |
|---|---|---|
| กดปุ่ม 🤖 ท้ายรายชื่อ | 1 คลิก | ข้ามไป Tab 3 พร้อม AI narrative |
| กดปุ่ม 📄 Export | 1 คลิก | ได้ PDF รายคนออกมาทันที |
| กดปุ่ม 🔄 ซ่อมเสริม | 1 คลิก | จัดกลุ่มนักเรียนอัตโนมัติ |
| กดปุ่ม ▶ Run AI | 1 คลิก | สร้าง narrative ใหม่ + บันทึก cache |

---

## 📐 Full Data Flow Diagram (ครบ 11 ตาราง)

```
schools
  └── teachers ────────────────────────────────────────────► Sidebar: ชื่อครู/แผนก
  └── academic_contexts ──────────────────────────────────► Sidebar Filter
        ├── class_size ───────────────────────────────────► Tab 1: Stats header
        └── lesson_plans
              ├── processing_status / extraction_confidence► Asset Workspace
              ├── unit_number / unit_title ───────────────► Knowledge Map label
              ├── learning_objectives
              │     ├── bloom_taxonomy_level ─────────────► Tab 1: Bloom Heatmap (พุทธิ)
              │     ├── cognitive_domain ──────────────────► Tab 1: Bloom Heatmap (พุทธิ)
              │     ├── psychomotor_domain ─────────────── ► Tab 1: Bloom Heatmap (ทักษะ)
              │     ├── affective_domain ───────────────── ► Tab 1: Bloom Heatmap (จิตพิสัย)
              │     ├── objective_type ─────────────────── ► Tab 1: Item Analysis filter
              │     ├── difficulty_level ────────────────── ► Tab 1: Difficulty column
              │     ├── prerequisite_objectives ──────────► Tab 1: Knowledge Map
              │     └── curriculum_standards (JSON) ──────► Tab 2: Alignment Score
              └── assessment_items
                    ├── assessment_type ─────────────────── ► Tab 1: Heatmap columns
                    ├── cognitive_demand ─────────────────── ► Tab 1: Over-testing Alert
                    ├── difficulty_level ─────────────────── ► Tab 1: Item Analysis
                    ├── question_type / options ─────────── ► Tab 1: Distractor Analysis
                    └── correct_answer

students
  ├── special_needs / learning_preferences ──────────────── ► Tab 1: badge | Tab 3: form
  └── student_performances
        ├── percentage / performance_level ─────────────── ► Tab 1: Stats, Red Zone
        ├── time_taken_minutes ─────────────────────────── ► Tab 1: Behavioral Scatter
        ├── attempts ──────────────────────────────────── ► Tab 1: Scatter filter
        ├── student_response ──────────────────────────── ► Tab 1: Distractor Analysis
        ├── feedback ───────────────────────────────────── ► Tab 3: Failed item detail
        ├── teacher_comments ──────────────────────────── ► Tab 3: Teacher's Note
        ├── strengths / weaknesses ───────────────────── ► Tab 3: จุดแข็ง/จุดอ่อน
        ├── improvement_suggestions ───────────────────── ► Tab 3: ข้อเสนอแนะ
        ├── next_steps ────────────────────────────────── ► Tab 3: ขั้นตอนถัดไป
        └── accommodations ──────────────────────────── ► Tab 3: Special Needs section

kru_sro_relationships
  ├── relationship_type (teaches/assesses/requires/builds_on/supports/demonstrates)
  │                                                          ► Tab 1: Knowledge Map (สีแต่ละประเภท)
  ├── relationship_strength ────────────────────────────── ► Knowledge Map edge opacity
  └── confidence_score ─────────────────────────────────── ► Knowledge Map node badge

curriculum_standards (OBEC/MOE)
  ├── standard_code / standard_name ──────────────────────► Tab 1: Alignment widget
  └── performance_indicators ─────────────────────────────► Tab 2: Discrepancy check

AI Processing (KRU prompts)
  ├── classroom_summary ────────────────────────────────── ► Tab 2: AI Summary block
  ├── grade_analysis ───────────────────────────────────── ► Tab 2: Grade block
  ├── curriculum_alignment ────────────────────────────── ► Tab 2: Discrepancy Alert
  └── performance_analysis ────────────────────────────── ► Tab 3: AI Narrative
              └── ai_analysis_reports
```

---

## 🚀 Implementation Priority (อัปเดตตาม Gap Analysis)

| Priority | Component | Table/Field | Impact |
|---|---|---|---|
| P0 | Shared Sidebar Filter + Tab Switch | `academic_contexts` | 🔴 Critical |
| P0 | Bloom Heatmap (พุทธิพิสัย) | `learning_objectives.bloom_taxonomy_level` | 🔴 Critical |
| P0 | Red Zone Table + Traffic Light | `student_performances.performance_level` | 🔴 Critical |
| P1 | **Bloom 3 พิสัย (เพิ่มใหม่)** | `.cognitive_domain`, `.psychomotor_domain`, `.affective_domain` | 🔴 High |
| P1 | **Curriculum Standards Alignment** | `curriculum_standards` table (ทั้ง table) | 🔴 High |
| P1 | AI Classroom Summary + Grade (Editable) | `ai_analysis_reports` | 🔴 High |
| P1 | Individual SRO Form + next_steps | `student_performances.next_steps` | 🔴 High |
| P2 | **SRO Knowledge Map (6 relationship types)** | `kru_sro_relationships.relationship_type` + `strength` | 🟡 Medium |
| P2 | **objective_type Breakdown** | `learning_objectives.objective_type` | 🟡 Medium |
| P2 | **difficulty_level in Item Analysis** | `.difficulty_level` (LO + assessment_items) | 🟡 Medium |
| P2 | Behavioral Scatter + attempts filter | `student_performances.attempts` | 🟡 Medium |
| P2 | **special_needs + accommodations** | `students.special_needs`, `student_performances.accommodations` | 🟡 Medium |
| P2 | **extraction_confidence badge** | `lesson_plans.extraction_confidence`, `kru_sro_relationships.confidence_score` | 🟡 Medium |
| P3 | Longitudinal Charts (Cross-term) | `academic_contexts.semester`, `academic_year` | 🟢 Future |
| P3 | **feedback vs teacher_comments (แยก 2 กล่อง)** | `student_performances.feedback` vs `.teacher_comments` | 🟢 Future |
| P3 | PDF Export (server-side) | POST `/api/reports/student/{id}/pdf` | 🟢 Future |
| P3 | peer_assessment / self_assessment widget | `assessment_items.assessment_type` enum variants | 🟢 Future |

---

## 📊 Data Coverage Summary (vs KRU_PLUGIN_DATA_STORAGE.md)

| Table | Coverage | ขาด |
|---|---|---|
| `schools` | — (context only) | — |
| `teachers` | — | department, experience (Sidebar header) |
| `academic_contexts` | 70% ✅ | `class_size`, `special_needs`, `learning_hours` |
| `lesson_plans` | 40% ⚠️ | `processing_status`, `extraction_confidence` |
| `learning_objectives` | 50% ⚠️ | **3 พิสัย**, `objective_type`, `difficulty_level` |
| `assessment_items` | 60% ⚠️ | `difficulty_level`, peer/self/perf types |
| `students` | 60% ⚠️ | `special_needs`, `learning_preferences` |
| `student_performances` | 75% ✅ | `next_steps`, `attempts`, `feedback`, `accommodations` |
| `kru_sro_relationships` | 30% 🔴 | teaches/requires/builds_on/supports, `relationship_strength` |
| `curriculum_standards` | 0% 🔴 | **ทั้ง table — ยังไม่มีใน UI เลย** |
| `kru_metadata` | — (N/A) | — |

---

*สร้างเมื่อ: 2026-05-24 | Version: 2.0 | อัปเดตตาม KRU_PLUGIN_DATA_STORAGE.md Gap Analysis*
