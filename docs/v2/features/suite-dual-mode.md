# Feature: KRU Suite — 1 Codebase, 2 Modes (Dual-Mode)

> แผนย่อยของ [PLAN.md](../PLAN.md) Phase A + E — **รากของทุกฟีเจอร์** (ทำก่อน timetable/เอกสาร/โครงการ)

## 1. วัตถุประสงค์
ฟีเจอร์เสริม (ตารางสอน/เอกสารคำสั่ง/โครงการ) ใช้ได้ **2 โหมดจากโค้ดชุดเดียว**:
- **Bundled:** พ่วงกับระบบหลัก (platform) — ใช้ auth/RBAC/school mode/นักเรียน
- **Standalone (KRU Suite):** แอปอิสระ free/paid — ไม่เกี่ยวกับระบบหลัก แต่**อัปเกรดต่อระบบหลักได้** (ซื้อแพค) โดยข้อมูลไม่หาย (portability)

## 2. สถาปัตยกรรม

```
Feature modules (timetable/documents/projects) — ไม่รู้จัก mode
        │  ใช้ SuiteContext ที่ inject เท่านั้น (ห้าม import platform code ตรง)
        ▼
Mode Layer:  APP_MODE=standalone | platform
  standalone → SQLite + suite auth (users ง่ายๆ) + ไม่โหลด students/encryption/RBAC
  platform   → PostgreSQL + JWT/RBAC + school_id + students (เข้ารหัส)
        │
        ▼
Entitlement: require_feature() / require_plan() — free | paid | platform
```

## 3. ส่วนประกอบที่ต้องสร้าง

### 3.1 Mode layer
- `app/config/mode.py` — อ่าน `APP_MODE` + feature registry (`CAPABILITIES`)
- Dependency `get_suite_context()` — คืน `{mode, school_id, user, role}` จาก auth source ตาม mode
- Feature modules ต้องเรียก context ผ่าน dependency นี้เท่านั้น (blocking rule ใน code-review)

### 3.2 Suite auth (standalone)
- ตาราง users เดิม reuse ได้ + flag `suite_only=True` หรือตารางแยก `suite_users` (school_admin/teacher)
- Login แยก (หรือไม่ต้องมี — anonymous trial ตาม pattern POC) → login เพื่อ save/export

### 3.3 Entitlements
- Registry ง่ายๆ: `ENTITLEMENTS = {"free": {...limits}, "paid": {...}, "platform": {...}}`
- `require_feature("timetable_generate")` + `require_plan("paid")` — gate ที่ router
- ยังไม่มี payment gateway ในโค้ด — license key/plan ตั้งที่ config (ขายนอกระบบก่อน)

### 3.4 Portability (เส้นทางอัปเกรด — กัน data dead-end)
- `POST /api/v1/suite/export` — school_admin → เข้ารหัส "school bundle" JSON (ครู/ห้อง/วิชา + 3 ฟีเจอร์) **ไม่มีข้อมูลนักเรียน**
- `POST /api/v1/suite/import` — (platform, admin) → สร้าง School/Teacher/Classroom + upsert identity (teacher_code/employee_id ก่อน ชื่อ fallback) + **ขั้น preview+confirm** (กัน assign ผิดคน) + map วิชา → OBEC
- เฟสแรก: export/import (offline, test ง่าย) · เฟสหลัง: online link (API key sync) เมื่อมีคนใช้จริง

### 3.5 Frontend shell
- Components ใช้ร่วม (grid/drag-drop, forms) — สร้างครั้งเดียว
- Shell 2 อัน: `app/plugins/kru/*` (platform) vs `app/suite/*` (standalone) — ต่างที่ layout/auth เท่านั้น
- API client เดียว `lib/suite-api.ts` (ชี้ backend เดียวกัน — backend ตัดสิน mode จาก config)

## 4. ตารางแผน (free → paid → platform)

| ความสามารถ | Free | Paid | Platform |
|---|---|---|---|
| ตารางสอน generate+drag-drop | ✅ (1 รร. ≤10 ครู) | ✅ เต็ม | ✅ + auto-assign |
| Export PDF/QR | ❌ (watermark) | ✅ | ✅ |
| เอกสารคำสั่ง+แจ้งเตือน | ❌ | ✅ | ✅ + หาครูแทน |
| โครงการ/งบ | ❌ | ✅ | ✅ + อนุมัติ school_admin |
| SSO/RBAC/school mode | ❌ | ❌ | ✅ |
| นักเรียน+analytics | ❌ | ❌ | ✅ |

## 5. Acceptance Criteria
- [ ] รัน `APP_MODE=standalone` → suite เปิดได้โดยไม่ต้องมี platform DB/students/RBAC
- [ ] Feature module ไม่มี import platform code ตรง (ทดสอบด้วย grep/import-linter อนาคต)
- [ ] `export` → `import` รอบกลับ ข้อมูล 3 ฟีเจอร์ครบ + identity ถูก (ทดสอบกับ mock)
- [ ] entitlement: free โดน limit, paid ปลดล็อก, platform ได้ทั้งหมด
- [ ] โหมด standalone ห้ามรับ student data (validation ปฏิเสธ)

## 6. ประมาณการ
Mode layer + suite auth + entitlement: ~2 wk · Portability: ~1–2 wk · Standalone shell: ~1 wk (คนเดียว + AI)

## 7. ADR ที่ต้องเขียน
`ADR-0012-suite-dual-mode.md` — 1 codebase 2 modes, entitlement model, portability policy (ไม่มี student data ใน bundle), โหมด standalone ห้ามเก็บ student data
