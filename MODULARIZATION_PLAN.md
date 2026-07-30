# Modularization & Refactoring Plan — SRO Platform V2

เอกสารนี้ระบุแผนการย่อยไฟล์ซอร์สโค้ดที่มีขนาดเกิน 500 บรรทัด เพื่อให้อยู่ในช่วงมาตรฐาน **200–500 Lines of Code (LOC)** ตามเกณฑ์ Pre-Deployment Master Checklist

---

## 🖥️ 1. ฝั่ง Backend (Python Services & Logging)

### 1.1 `core_system/pipeline/logging.py` (ขนาดปัจจุบัน ~730 บรรทัด)
จะแยกออกเป็น 3 โมดูลย่อยภายใต้ `backend/core_system/pipeline/logging/`:
- 📄 `structured_logger.py` (~250 บรรทัด): คลาส Log Formatter และ Context Enrichment
- 📄 `audit_logger.py` (~220 บรรทัด): คลาสบันทึก Audit Logs ลง Database และ Log Files
- 📄 `query_filter.py` (~260 บรรทัด): ฟังก์ชันค้นหาและกรอง Log Data

### 1.2 `backend/app/services/sro_core.py` (ขนาดปัจจุบัน ~638 บรรทัด)
จะแยกออกเป็น 3 โมดูลย่อยภายใต้ `backend/app/services/sro/`:
- 📄 `entity_extractor.py` (~250 บรรทัด): สกัดคำศัพท์และแนวคิดทางวิทยาศาสตร์
- 📄 `relationship_builder.py` (~200 บรรทัด): สร้างความสัมพันธ์ Subject-Relation-Object (SRO)
- 📄 `graph_generator.py` (~188 บรรทัด): ก่อสร้างและตรวจสอบ Knowledge Graph

### 1.3 `backend/app/api/v1/kru.py` (ขนาดปัจจุบัน ~545 บรรทัด)
จะแยกออกเป็น 3 Endpoints Router ภายใต้ `backend/app/api/v1/kru/`:
- 📄 `lesson_plan_api.py` (~180 บรรทัด): API สำหรับสแกนและวิเคราะห์แผนการเรียนรู้
- 📄 `assessment_api.py` (~180 บรรทัด): API สำหรับอัปโหลดและประมวลผลข้อสอบ
- 📄 `analytics_api.py` (~185 บรรทัด): API สำหรับรายงานผลสถิติและวินิจฉัยผู้เรียน

---

## 🎨 2. ฝั่ง Frontend (React Components)

### 2.1 `frontend/components/kru/workspace/tab-exam-analysis.tsx` (ขนาดปัจจุบัน ~914 บรรทัด)
จะแยกออกเป็น Sub-components ภายใต้ `frontend/components/kru/workspace/exam-analysis/`:
- 📄 `ExamUploadZone.tsx` (~220 บรรทัด): UI สำหรับ Drag-and-drop อัปโหลดไฟล์ข้อสอบ
- 📄 `QuestionBreakdownTable.tsx` (~280 บรรทัด): ตารางวิเคราะห์ระดับ Bloom และตัวชี้วัด สพฐ.
- 📄 `StudentScoreGrid.tsx` (~250 บรรทัด): ตารางแมปและกรอกคะแนนนักเรียน
- 📄 `tab-exam-analysis.tsx` (~164 บรรทัด): Container หลักสำหรับประกอบ Layout

### 2.2 `frontend/components/kru/tabs/tab-analytics.tsx` (ขนาดปัจจุบัน ~891 บรรทัด)
จะแยกออกเป็น Sub-components ภายใต้ `frontend/components/kru/tabs/analytics/`:
- 📄 `ClassroomOverviewCards.tsx` (~220 บรรทัด): การ์ดสรุปตัวเลขสถิติภาพรวมชั้นเรียน
- 📄 `OBECCompetencyChart.tsx` (~250 บรรทัด): กราฟวิเคราะห์สมรรถนะตามเกณฑ์ สพฐ.
- 📄 `BloomTaxonomyHeatmap.tsx` (~240 บรรทัด): Heatmap แสดงระดับพฤติกรรมเรียนรู้
- 📄 `tab-analytics.tsx` (~181 บรรทัด): Container หลักสำหรับสลับมุมมอง Dashboard

### 2.3 `frontend/components/kru/tabs/tab-data-browser.tsx` (ขนาดปัจจุบัน ~884 บรรทัด)
จะแยกออกเป็น Sub-components ภายใต้ `frontend/components/kru/tabs/data-browser/`:
- 📄 `StudentDataFilterBar.tsx` (~200 บรรทัด): แถบกรองข้อมูล ค้นหา และสวิตช์ Anonymize
- 📄 `StudentTableList.tsx` (~320 บรรทัด): ตารางแสดงผลงานและระดับการพัฒนาของนักเรียน
- 📄 `StudentDetailDrawer.tsx` (~230 บรรทัด): Drawer สไลด์แสดงบทวินิจฉัยรายบุคคล
- 📄 `tab-data-browser.tsx` (~134 บรรทัด): Container หลักของ Data Browser

---

## 📌 สถานะปัจจุบัน
แผนงานนี้ถูกจัดทำไว้เป็นแนวทาง **Refactoring Blueprint** สำหรับการย่อยไฟล์ขนาดใหญ่ หากต้องการให้เริ่มทำการสร้างไฟล์และย่อยโค้ดจริง สามารถแจ้งเพื่อดำเนินการสร้างไฟล์ทั้งหมดตามโครงสร้างนี้ได้ทันทีครับ
