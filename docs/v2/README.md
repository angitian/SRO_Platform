# docs/v2 — ศูนย์กลางแผนเวอร์ชันถัดไป (ธีม: v3.0 — School Suite)

> **หมายเหตุชื่อ:** โฟลเดอร์นี้ชื่อ `v2` ตามที่ตั้งไว้แต่แรก แต่แผนภายในคือ **v3.0** — เพราะฟีเจอร์ใหม่ (ตารางสอน/เอกสาร/โครงการ + KRU Suite แยก app) ถือเป็นการแยกเวอร์ชันใหญ่
> ถ้าต้องการ rename โฟลเดอร์เป็น `docs/v3/` ทำได้โดย: `git mv docs/v2 docs/v3` + อัปเดตลิงก์ใน PLAN.md/features/README.md (มีไม่กี่จุด)

## แผนที่ไฟล์

| ไฟล์ | คืออะไร |
|---|---|
| [PLAN.md](PLAN.md) | **แผนแม่ v3.0** — 3 กลุ่ม (ต่อยอด/สร้างใหม่/กติกา) + เฟส A–J + สถานะแผนเดิม |
| [PLAN_V2_MVP_BUILD.md](PLAN_V2_MVP_BUILD.md) | **แผนสร้าง v2.0 MVP (Build Plan)** — Milestone M0–M11 (รอบ 1/รอบ 2/ระยะ 2) + ขึ้นต่อกัน + เกณฑ์ผ่าน + Timeline — เริ่มสร้างระบบ |
| [SYSTEM_OVERVIEW_AND_ROADMAP.md](SYSTEM_OVERVIEW_AND_ROADMAP.md) | **ภาพรวมระบบ + Flow ทั้งหมด + Roadmap (v2.0 MVP → v2.0 → v3.0)** + สถานะฟีเจอร์ + Gap ตามมุมผู้ใช้ + Ed-Tech E2E coverage — เอกสารตัดสินใจทิศทาง |
| [CHECKLIST.md](CHECKLIST.md) | **กลุ่ม 3** — กติกาที่ต้องผ่านทุกจุด (AGENTS/ADR/RBAC/PDPA/testing) |
| [features/](features/) | แผนฟีเจอร์ใหม่ 9 ฉบับ (timetable / official-documents / teacher-projects / suite-dual-mode / ai-teaching-assistant / ux-ui-v2 / govdoc-engine / teacher-reports / sro-v2-gap-analysis) |
| [plans/](plans/) | แผนเดิม 8 ฉบับ (ย้ายมาจากโฟลเดอร์แผนเดิมเดิม + docs root) — สถานะตามตารางล่าง |

## ตารางสถานะ (อัปเดตทุกสิ้นเฟส)

| Feature | สถานะ | แผน/อ้างอิง |
|---|---|---|
| School mode + RBAC | ✅ เสร็จ | `plans/RBAC_SCHOOL_MODE_PLAN.md` (อ้างอิง) |
| Kru plugin (extraction/score/analytics) | ✅ เสร็จ | `plans/KRU_IMPLEMENTATION_PLAN.md` (อ้างอิง) |
| Mockup → UI | ✅ เสร็จ | `plans/KRU_FRONTEND_MOCKUP_ADAPTATION_PLAN.md` |
| FE/BE connection | ✅ เสร็จ | `plans/frontend-backend-connection-plan.md` |
| Student anonymization (PDPA) | 🟡 ค้างบางส่วน | `plans/STUDENT_ANONYMIZATION_PDPA_PLAN.md` |
| Curriculum/OBEC import | 🟡 เหลืองานปลายทาง | `plans/CURRICULUM_STANDARDS_IMPORT_PIPELINE.md` |
| Analytics dashboard v2 | 🟡 ค้างบางส่วน | `plans/ANALYTICS_DASHBOARD_V2_PLAN.md` |
| --- **v3.0 ใหม่** --- | | |
| Suite foundation (mode + entitlement) | 📋 วางแผน | `features/suite-dual-mode.md` (Phase A) |
| ตารางสอน (solver + auto-assign) | 📋 วางแผน (POC ✅) | `features/timetable.md` (Phase B) |
| เอกสารคำสั่ง | 📋 วางแผน → **sub-module ของ GovDoc (Phase I)** | `features/official-documents.md` (Phase C) |
| โครงการครู/งบ | 📋 วางแผน | `features/teacher-projects.md` (Phase D) |
| Portability + standalone deploy | 📋 วางแผน | `features/suite-dual-mode.md` (Phase E) |
| AI Teaching Assistant (ร่างแผน/สื่อ/คศ.4 — flow ข้ามปี) | 📋 วางแผน ⚠️ **debate ยังเป็น stub — ต้อง wiring ใหม่**; ออกแบบครบ (master plan + handoff) | `features/ai-teaching-assistant.md` (Phase F) |
| UX/UI v2 (Page Architecture + Board) | 📋 วางแผน (UX Spec ครบ + mockup board) | `features/ux-ui-v2.md` (Phase G + v2.0 MVP UX) |
| GovDoc Engine (สกัด/แปลงเอกสารราชการ + Smart Hub) | 📋 วางแผน | `features/govdoc-engine.md` (Phase I) |
| เอกสารรายงานของครู (ปพ.1/รายงานวิเคราะห์/ราชการ-วPA) | 📋 วางแผน | `features/teacher-reports.md` (Phase J) |

## วิธีใช้ (ตามกฎ AGENTS 11–12)

1. เริ่มฟีเจอร์ใหม่ → อ่าน `PLAN.md` §2–4 + `features/<feature>.md` + `CHECKLIST.md`
2. ฟีเจอร์ใหม่/ตัดสินใจใหม่ → อัปเดต `features/` + เขียน ADR (ใน `docs/adr/`) ใน PR เดียวกัน
3. สิ้นเฟส → อัปเดตตารางสถานะนี้ + `PLAN.md` §5 (ผ่าน `retro`)
4. แผนเดิมใน `plans/` เป็น reference — ห้ามแก้ถ้า feature นั้นเสร็จแล้ว (แก้ใน features/ ใหม่แทน)

---

*สร้าง: 2026-09-02 · แผนเดิมย้ายมาจากโฟลเดอร์แผนเดิม (ลิงก์ทุกจุดอัปเดตแล้ว)*
