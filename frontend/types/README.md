# types — TypeScript Types (API contract ฝั่ง FE)

## วัตถุประสงค์
Type กลางของ frontend: api/models/ui — **เขียนมือ** และต้องตรงกับ Pydantic schemas ฝั่ง backend 100% (AGENTS.md ข้อ 5)

## ทำไมมีโมดูลนี้
ให้ component/lib มี type ร่วมกัน แทนการ declare ซ้ำในแต่ละไฟล์ (และกัน `any`)

## เป็นเจ้าของอะไร
- `models.ts` — entity types (User, Document, AssessmentItem, ฯลฯ)
- `api.ts` — request/response shape ต่อ endpoint
- `ui.ts` — type ฝั่ง UI (state, props)

## สัญญากับโมดูลอื่น
- **จุดเสี่ยงสูงสุดของ drift ในโปรเจค** — backend เปลี่ยน schema แล้วลืมแก้ที่นี่ = runtime error ฝั่ง FE
- เมื่อ backend schema เปลี่ยน (Pydantic) → ต้องอัปเดตไฟล์นี้ใน PR เดียวกัน

## จุดที่เคยพัง (จำไว้)
- ยังไม่มีการ generate อัตโนมัติจาก OpenAPI (backend มี `/openapi.json` ให้ใช้ได้) — ทางเลือกอนาคต: `openapi-typescript` เพื่อตัด drift ทั้งชั้น
- ถ้า type ไม่ตรง ให้เทียบกับ `app/schemas/*.py` / `plugins/kru/schemas.py` ก่อนเขียน type ใหม่
