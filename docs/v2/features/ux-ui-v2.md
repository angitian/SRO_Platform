# Feature: UX/UI v2 — Board Mockup (จาก board_v2.html)

> แผนย่อยของ [PLAN.md](../PLAN.md) · ต้นแบบ: `frontend-mockup/board_v2.html` (ยังไม่เคยถูกแผน adaptation ใดครอบ — `KRU_FRONTEND_MOCKUP_ADAPTATION_PLAN.md` ครอบแค่ mockup ชุดเก่า)

## 1. วัตถุประสงค์
ปรับ UX/UI ของ KRU workspace จาก "tab-based" เป็น **Board (Kanban) layout** ตาม board_v2.html — sidebar (context) + board (canvas) + การ์ดลากได้ + **AI debate cards** เพื่อให้ครูเห็นภาพรวมงานและสั่งงาน AI ได้ในที่เดียว

## 2. สิ่งที่อยู่ใน mockup (อ่านจาก board_v2.html)

- **Top menu 4 รายการ (Phase 2 IA):** เปิดวิชาเรียน / จัดการและสกัด / วิเคราะห์ไขว้ระบบ + AI / ตั้งค่าระบบ
- **Main layout:** Sidebar (context: ปี/เทอม/ชั้น/วิชา) + Board canvas (หลายคอลัมน์)
- **Card interactions:** `cursor: grab` + `:hover` elevation + `.dragging` + `.batch-selected` (เลือกหลายการ์ด) + `.scrollbar-thin`
- **`.ai-debate-card`:** การ์ด gradient ม่วง (indigo/violet) สำหรับงาน AI debate — pattern การแสดงผล agent
- Responsive grid + Thai font (Prompt/Sarabun) + TH/EN toggle

## 3. งาน Frontend (สิ่งที่ต้อง port)

| จาก mockup | ไปที่ |
|---|---|
| Board layout (sidebar + columns + cards) | `frontend/components/kru/board/` — `Board.tsx`, `BoardColumn.tsx`, `BoardCard.tsx`, `BoardSidebar.tsx` |
| Drag & drop + batch select | `frontend/components/kru/board/use-board-dnd.ts` (ใช้ dnd lib ที่มีหรือ implement เอง) |
| AI debate card | `frontend/components/kru/board/AiDebateCard.tsx` — ต่อกับ `/api/v1/debate/*` ที่มีอยู่ |
| หน้าใหม่ | `frontend/app/plugins/kru/board/` (หรือโหมดสลับภายใน workspace — ต้องตัดสินใจกับ UX) |

**กติกา:** ไฟล์ใหม่ ≤600 บรรทัด (AGENTS 13), component แยกตามบทบาท, อย่าไปต่อยอด `workspace/page.tsx` (2,679 บรรทัด)

## 4. งาน UX ที่ต้องทำก่อนเขียนโค้ด

- รัน skill `ux-review` (สกอร์ 0–10: IA, workflow, accessibility, Thai-locale) กับ board_v2.html ก่อน
- ตัดสินใจ: board แทนที่ tabs เดิม หรือเป็นมุมมองเสริม (แนะนำ: มุมมองเสริม ช่วงแรก)
- Accessibility: focus trap, keyboard nav สำหรับ drag-drop, screen-reader label (มี `components/accessibility/` ให้ใช้)

## 5. Acceptance Criteria
- [ ] Board render ข้อมูลจริง (วิชา/แผน/ข้อสอบ/คะแนน) ไม่ใช่ mock
- [ ] ลากการ์ดเปลี่ยนสถานะได้ + batch select + สถานะ sync กับ backend
- [ ] AI debate card เปิด debate จริง (agent 7 บทบาท) แสดงผล consensus
- [ ] ผ่าน ux-review สกอร์ ≥7 ในมิติหลัก
- [ ] ทดสอบผ่าน proxy :3000

## 6. ประมาณการ
Board core + drag-drop: ~2 wk · AI debate card + integration: ~1 wk · Accessibility + polish: ~1 wk (คนเดียว + AI)

## 7. ADR / Docs
- ไม่ต้อง ADR แยก ถ้าไม่เปลี่ยนสถาปัตยกรรม; แต่ต้องอัปเดต `docs/CODEBASE_MAP.md` §3–4 + `docs/v2/README.md` สถานะ
- หมายเหตุ: ต้องอัปเดต `docs/v2/plans/KRU_FRONTEND_MOCKUP_ADAPTATION_PLAN.md` หรือเขียนของใหม่แทน (board_v2 ไม่เคยถูกครอบ)
