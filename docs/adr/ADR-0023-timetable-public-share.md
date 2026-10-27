# ADR-0023: Timetable public share links (no-login viewer + QR/PDF)

- **สถานะ:** Accepted
- **วันที่:** 2026-10-16
- **ตัดสินใจ:** เพิ่มกลไก **public share link** สำหรับตารางสอนประจำเทอม — ลิงก์รหัสสุ่มที่เปิดดูได้ **โดยไม่ต้อง login** (ตาม SRO_Timetable/time_table.md §6.2/6.3) แสดงเฉพาะ ห้อง · วิชา · ครู · คาบ (ไม่มีชื่อนักเรียน — PDPA) พร้อม QR code และพิมพ์/ดาวน์โหลด PDF (A4)

## บริบท/ปัญหา

- ครู/ผู้ปกครอง/นักเรียนต้องการดูตารางสอนโดยไม่ต้องมีบัญชี — แต่ทุก endpoint ของแพลตฟอร์ม require auth (RBAC + session)
- `School` ไม่มี `slug` (มีแค่ UUID `id` + `code`) — ใช้รหัสสุ่ม (token) แทน กันคนเดา URL
- ผู้ใช้ยืนยัน: "ไม่ต้องใส่ชื่อนักเรียน แจกเป็นห้องก็พอ ไม่ต้อง login" — ข้อมูลสาธารณะจำกัดเฉพาะโครงสร้างตาราง
- ต้องการแจกลิงก์ที่ครู/นักเรียนสแกน QR เปิดดูบนมือถือได้ + พิมพ์ PDF แจกกระดาษ

## การตัดสินใจ

### 1. ตาราง `timetable_share_links` (Alembic migration `timetable_share_links`)
- 1 ลิงก์ต่อ (school, academic_year, semester) — UniqueConstraint กันซ้ำ
- `token` = `secrets.token_urlsafe(32)` (43 ตัวอักษร, unguessable)
- `is_active` soft-toggle — ปิดลิงก์ = public viewer คืน 404 (ไม่ลบข้อมูล)
- ไม่มีข้อมูลนักเรียนใน payload — แค่ entries (classroom/subject/teacher/period)

### 2. API
- `POST /kru/timetable/share` (require_feature "timetable-admin") — find-or-create ลิงก์เทอมนั้น (upsert + reactivate ถ้าเคยปิด)
- `GET /kru/timetable/share`, `DELETE /kru/timetable/share/{id}` — list + revoke
- `GET /kru/timetable/workload` (require_role VIEW) — สรุปภาระงานครูคำนวณสดจาก `timetable_entries`
- **Public (ไม่ auth):** `app/api/v1/public_schedules.py`
  - `GET /public/schedules/{token}` — entries
  - `GET /public/schedules/{token}/meta` — school name + ห้อง/ครู list + `version` hash
  - register ที่ `app/api/router.py` prefix `/public` (นอก `/kru` — เลี่ยง rate-limit rule + CSRF GET-exempt อยู่แล้ว)

### 3. Public viewer `/s/{token}`
- เพิ่ม `/s/` ใน `PUBLIC_PREFIXES` ของ AppShell — ไม่โดน auth redirect
- Tabs ดูตามห้อง / ดูตามครู + filter (ตาม time_table.md §6.3)
- **Offline-first:** cache ลง IndexedDB ผ่าน `dexie` (มีใน deps อยู่แล้ว) — โหลดจาก cache ก่อน, ตรวจ `version` ผ่าน `/meta` ทีหลัง, mismatch → refetch + อัปเดต cache
- Footer soft CTA (เวลา_table.md §6.4) — ลิงก์ "เข้าสู่ระบบโรงเรียน"

### 4. QR + PDF
- QR: dep ใหม่ `react-qr-code@2.2.0` (ไม่มี dependency อื่น, publish 2026-06-09 — ผ่านเกณฑ์ ≥7 วัน)
- PDF: **ไม่เพิ่ม jspdf** — ใช้ `window.print()` + print CSS (A4) → browser "Save as PDF" — เบาและตรงความต้องการ

## ทางเลือกที่พิจารณาแล้วไม่เอา

- **ต้อง login ก่อนดู** → ขัดกับกรณีผู้ปกครอง/นักเรียนที่ไม่มีบัญชี และผู้ใช้เลือก "ไม่ต้อง login"
- **School slug ใน URL** (`/s/{school_slug}`) → `School` ไม่มี slug; token สุ่มปลอดภัยกว่า (กันสแกน/เดา)
- **jspdf + autotable** → หนักกว่า, ต้องจัดการฟอนต์ไทย; print CSS ได้ผลลัพธ์ A4 พอใช้

## ผลกระทบ

- **Schema:** migration `timetable_share_links` (zero-data-loss — เพิ่มตารางใหม่อย่างเดียว)
- **Frontend:** `components/timetable/` + `RoomsPanel/BlocksPanel/WorkloadPanel/SharePanel/PublicGrid` (ใหม่), rail 6 โหมด, `app/s/[token]/`, `lib/api.ts` (+`publicApi` ไม่แนบ auth/CSRF), `lib/kru-api.ts`, `nav-model.ts` (เมนู "จัดตารางสอนกลาง" → workspace + "ครูสอนแทน & Ledger" แยก), `/admin` redirect
- **PDPA:** public payload ไม่มีชื่อนักเรียน/คะแนน/ข้อมูลส่วนตัว — token เป็นด่านเดียว; revoke ได้ทันที

## ไฟล์หลัก

- `backend/alembic/versions/timetable_share_links.py`
- `backend/app/api/v1/public_schedules.py`, `backend/app/api/v1/kru/timetable.py`
- `backend/plugins/kru/timetable/service.py` (workload + share + public payload)
- `frontend/app/s/[token]/{page,viewer}.tsx`, `frontend/components/timetable/PublicGrid.tsx`
- `frontend/components/timetable/{RoomsPanel,BlocksPanel,WorkloadPanel,SharePanel}.tsx`