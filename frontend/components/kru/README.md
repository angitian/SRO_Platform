# components/kru — Kru UI Components

## วัตถุประสงค์
Component ที่ใช้ซ้ำของโดเมนครู: upload zones, score grid/paste, mapping modal, report modals, first-run wizard, tables/drawers ของนักเรียน

## ทำไมมีโมดูลนี้
แยก component ออกจาก page (page ควรบาง) — แต่ปัจจุบัน page บางไฟล์ยังยัด component ไว้ (ดู `app/plugins/kru/workspace/page.tsx`)

## เป็นเจ้าของอะไร (ไฟล์หลัก)
- `upload/ScorePasteGrid.tsx` (⚠️ 766) — กริดวางคะแนน (Excel paste)
- `upload/ScoreMappingModal.tsx` (642) — map column คะแนน
- `DetailedReportModal.tsx` (⚠️ 1,076) — รายงานละเอียด
- `first-run-wizard.tsx` (638) — onboarding ครู
- กลุ่มย่อย: `upload/`, `workspace/`, `tabs/` (ดูโฟลเดอร์จริง)

## สัญญากับโมดูลอื่น
- เรียก data ผ่าน hooks/lib (`lib/kru-api.ts`, `lib/smart-mapping.ts`, `lib/excel-parser.ts`)
- props/state ควรเป็น typed (ตรง `frontend/types/`)
- ไม่ควรมี logic ทางธุรกิจฝังใน component — แยกเป็น util/lib

## จุดที่เคยพัง (จำไว้)
- `DetailedReportModal.tsx` 1,076 บรรทัด — แยก sub-component ทีหลัง
- การ render รูปในข้อสอบ (image placeholder vs จริง) เคยมีบั๊ก — มี fix ใน git log ส.ค. 2026
