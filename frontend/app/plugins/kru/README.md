# app/plugins/kru — Kru Plugin UI (หน้าครู)

## วัตถุประสงค์
หน้าจอทั้งหมดของครู: workspace (อัปโหลดข้อสอบ/แผน + HITL edit), students, courses, gradebook, exam-analyzer, classroom-report, curriculum-auditor, analytics, executive, profile

## ทำไมมีโมดูลนี้
เดียวกับ ADR-0001 ฝั่งโค้ด: หน้า Kru แยกจาก core UI (dashboard/admin) เพื่อให้งานครูใหม่ไม่พังหน้าอื่น และหา context ได้ในที่เดียว

## เป็นเจ้าของอะไร (ไฟล์หลัก)
- `workspace/page.tsx` (⚠️ **2,514 บรรทัด — ใหญ่สุดในโปรเจค**) — หน้าทำงานหลัก
- `workspace/modals/` — `LpHitlPopup.tsx` (994), `ExamDetailModal.tsx` (659), `TermSummaryReportModal.tsx` (657)
- `workspace/tabs/` — `TabPerformance.tsx` (661), `TabAssessment.tsx` (605)
- `students/page.tsx` (1,134), `courses/page.tsx` (727), `gradebook/page.tsx` (631)

## สัญญากับโมดูลอื่น
- เรียก API ผ่าน `lib/kru-api.ts` เท่านั้น (ไม่เรียก axios ตรง)
- component ย่อยอยู่ใน `components/kru/`
- ข้อมูลแสดงผลต้องตรงกับ schema `plugins/kru/schemas.py` (AGENTS.md ข้อ 5)

## จุดที่เคยพัง (จำไว้)
- **ไฟล์ยักษ์ทั้งโฟลเดอร์** — `workspace/page.tsx` 2,514 บรรทัดคือหนี้แรกที่ต้องแยก (MODULARIZATION_PLAN.md มี blueprint แล้ว)
- score upload tab ถูก restructure หลายรอบ (git log ส.ค. 2026) — อ่าน `docs/SCORE_UPLOAD_ANALYSIS_WORKFLOW.md` ก่อนแตะ
- ตอนต่อ API อย่าลืม: ห้าม trailing slash (AGENTS.md ข้อ 7)
