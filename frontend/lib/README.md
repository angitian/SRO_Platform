# lib — Frontend Core Library

## วัตถุประสงค์
ชั้น "ไม่ใช่ UI" ของ frontend: API clients, auth store, **encryption ฝั่ง client (PDPA)**, excel parser, smart-mapping, websocket/realtime, performance, i18n

## ทำไมมีโมดูลนี้
แยก logic ออกจาก component ให้ทดสอบได้ (jest) และใช้ซ้ำ — เดิมทุกอย่างปนใน component

## เป็นเจ้าของอะไร
- **API:** `api.ts` (client หลัก), `kru-api.ts` (⚠️ 791 — client ของ Kru), `api/*.ts` (ต่อ endpoint)
- **Auth:** `store/auth-store.ts` (zustand + persist), `auth.ts`, `api/auth.ts`
- **Encryption/PDPA:** `aes-gcm.ts`, `keyring.ts`, `keyStorage.ts`, `reencryption.ts`, `decryption-helper.ts`, `pdpa-utils.ts` — ทำงานคู่กับ backend encryption (ADR-0003)
- **Data:** `excel-parser.ts`, `smart-mapping.ts`, `lookup-matrix.ts`, `data-asymmetry-detector.ts`
- **Realtime:** `websocket.ts`, `realtime/*` (events, subscriptions, sync-manager, presence)
- **Performance:** `performance/*` (cache, memoize, monitoring, web-vitals, virtual-scroll)
- **i18n:** `i18n/*` (th/en translations)

## สัญญากับโมดูลอื่น
- **ห้าม import จาก `app/` หรือ `components/`** (ชั้นนี้อยู่ล่างสุด)
- API path ห้ามลงท้าย `/` (AGENTS.md ข้อ 7)
- ทุก response ควรมี type จาก `frontend/types/`

## จุดที่เคยพัง (จำไว้)
- retry logic operator precedence เคยทำ infinite loop (PROJECT_AUDIT_REPORT ข้อ 7)
- `cachedGet` dedup คืนค่า shape ไม่เหมือนกัน (ข้อ 8)
- WebSocket reconnect ไม่เคารพ manual disconnect (ข้อ 9)
- ยังใช้ `any` เยอะ (16 ไฟล์) — ค่อยๆ แก้เป็น types จริง
