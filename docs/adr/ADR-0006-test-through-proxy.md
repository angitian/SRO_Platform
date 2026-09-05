# ADR-0006: ทดสอบ API ผ่าน proxy :3000 ไม่ใช่ :8000

- สถานะ: Accepted
- วันที่: 2026-09-02 (backfill — จาก bug จริงใน AGENTS.md ข้อ 7–8)

## บริบท (Context)

Next.js proxy (`:3000/api/v1/*`) มีพฤติกรรมที่ backend ตรงไม่มี: ถ้า URL มี trailing slash `/` → proxy redirect 307/308 → **Authorization header ถูก drop** → 401 ลึกลับ เฉพาะตอน deploy เท่านั้น

Test ที่ยิง :8000 ตรงๆ จึง "ผ่าน" แต่พอใช้งานจริงผ่าน proxy พัง — class ของ bug ที่ test ตรงจับไม่ได้

## การตัดสินใจ (Decision)

**ทดสอบ API ผ่าน `http://localhost:3000/api/v1/...` เสมอ** (AGENTS.md ข้อ 8):

- Backend test / integration test ต้องผ่าน proxy
- ฝั่ง frontend ห้าม API path ลงท้าย `/` (ข้อ 7); backend router ที่มี `@router.get("/")` ต้องมี `@router.get("")` alias ด้วย

## ผลที่ตามมา (Consequences)

- ดี: จับ bug ระดับ proxy/header/redirect ได้ก่อน prod; การทดสอบ = สิ่งที่ผู้ใช้เจอจริง
- เสี่ยง: ต้องรัน frontend dev server ก่อนรัน integration test (เพิ่ม dependency การรัน)
- ต้องจำ: ถ้าเขียน test ใหม่ที่ยิง :8000 ตรงๆ → ผิดกติกา

## ทางเลือกที่ปฏิเสธ (Alternatives)

- ยิง :8000 ตรงๆ (เร็ว ไม่ต้องรัน frontend) — ไม่จับ class ของ bug นี้
- แก้ให้ proxy ไม่ redirect — แก้ปลายทางผิด ต้นตอคือรูปแบบ URL
