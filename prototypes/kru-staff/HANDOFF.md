# Kru Studio → ระบบหลัก — Handoff เอกสารกำกับสำหรับ AI IDE

> เอกสารนี้คือ **brief ฉบับเดียว** สำหรับ AI IDE / developer ที่นำ UX/UI ของ **Kru Studio** (prototype `kru-staff/`) ไปปรับใช้กับระบบหลัก (**Next.js/React + Tailwind**) — อ่านจบแล้วพอร์ตได้ทันที โดยยึดหลัก **"ไม่ต้องแมปใหม่ตอนนำกลับ"** (3 สัญญา: API signatures / field names / labels+helpers คงเดิมเป๊ะ)
>
> **แหล่งอ้างอิง (เปิดคู่กันเมื่อต้องการรายละเอียดเชิงลึก):**
> - `../flow_ux_ui.md` — spec เต็ม: screen states / actions / data fields / ASCII layout
> - `../frame.md` — กรอบงาน: architecture / IA / state management / flow / reintegration mapping
> - `README.md` — รายละเอียด mock: contract mapping / triage policy / backlog / manual checklist
> - `../docs/ux-review-kru-studio-2026-10-25.md` — 19 findings (a11y/UX) ที่ต้องแก้ระหว่างพอร์ต
>
> เอกสารนี้เป็น **สรุป + ส่วน "สิ่งที่ต้องปรับแก้เมื่อเอาไปใช้งานจริง" (section 6)** — ไม่แทนที่ไฟล์ต้นฉบับ

---

## 1. ภาพรวมระบบ

Kru Studio = **Studio Workspace เดียวสำหรับตั้งต้นข้อมูลโรงเรียน + จัดสรรภาระงานรายเทอม** — prototype standalone (HTML/JS/Tailwind CDN/SheetJS) จำลองระบบจริงตาม 3 สัญญา (API signatures / field names / labels+helpers)

| โดเมน | Entity | Scope |
|---|---|---|
| ทะเบียนกลาง (school-wide) | `SchoolRoom` (ทะเบียนห้อง) · `SchoolSubject` (คลังวิชา) | ไม่เปลี่ยนตามปี/เทอม (registry) |
| กิจกรรมพิเศษ | `SpecialActivity` | **term-scoped** — เปลี่ยนตามปี/เทอม (แม้อยู่ในกลุ่ม sidebar ฐานข้อมูล) |
| ตารางครูเวร (term-scoped) | `TeacherDuty` · `DutyLocation` (จุดเวร registry) | เปลี่ยนตามปี/เทอม — นำเข้าจาก Excel/TSV 5 คอลัมน์ (ไม่ auto-generate) + จัดเวร manual |
| จัดสรรบุคลากร (term-scoped) | `TeacherRosterItem` · `TermAssignment` (ภาระงาน) · `TermSnapshot` (เวอร์ชัน) | เปลี่ยนตามปี/เทอมใน top bar |

**วิธีรัน prototype:** เปิด `index.html` ตรง ๆ (file://) — ต้องมีเน็ต (Tailwind/SheetJS จาก CDN) · refresh = reset seed (ข้อมูลใน memory, จงใจให้ทดสอบซ้ำได้)

**Seed หลัก:** `sch-1` (โรงเรียนมีข้อมูล: ครู 8 / ห้อง 29 / วิชา 8 / กิจกรรม 6 / เทอม 8) · `sch-2` (โรงเรียนว่าง = empty state ทุกจุด) · 2569/1 มีข้อมูล + OVERLOAD 1 คน + revision rev1/rev2 · 2569/2, 2570 = เทอมว่าง

---

## 2. สถาปัตยกรรม UI — Studio Workspace

```
TopBar: [☰] [← กลับหน้าหลัก] Kru Studio  [🏫 โรงเรียน▾] [ปี▾] [เทอม▾] (term-scope hint)   [action หลักตาม section]
Sidebar: 📂 ฐานข้อมูลโรงเรียน → ทะเบียนห้อง / คลังวิชา / กิจกรรมพิเศษ     (school-wide)
         👥 จัดสรรบุคลากร & ภาระงาน → ทะเบียนครู / ตารางครูเวร / ตารางภาระงาน / ประวัติเวอร์ชัน  (term-scoped)
```

- **Routes:** `#/` (home) · `#/rooms` · `#/subjects` · `#/activities` · `#/duty` · `#/roster` · `#/grid` · `#/history`
- **Scope semantics:** `(school_id, academic_year, term)` — เปลี่ยนปี/เทอม → reset `revision` + reload เฉพาะกลุ่ม term-scoped (roster/duty/grid/history/activities); เปลี่ยนโรงเรียน → reset ทั้งหมด + reload (sch-2 = empty ทุกจุด)
- **Two-tier + chained:** `TeacherProfileModal` (master + ห้องประจำชั้น) → `TeacherAssignmentDrawer` (ภาระงานรายเทอม) — ปุ่ม chained `[💾 บันทึก & จัดภาระงานสอนต่อ ➔]` เปิด drawer อัตโนมัติ
- **Action หลัก (v2.9):** อยู่ที่ title row ของแต่ละหน้า (top bar เหลือแค่ ＋ เพิ่มครู) — dropdown มาตรฐาน **6 รายการ**: `＋ เพิ่มใหม่ · 📋 วางข้อมูลจาก Clipboard · 📤 อัปโหลดไฟล์ Excel ─ divider ─ 📥 ดาวน์โหลดเทมเพลต · 💾 ส่งออก Excel ▸ (ทั้งหมด N / เฉพาะที่แสดง M)`

---

## 3. Spec รายหน้า (สรุปจาก flow_ux_ui.md)

### 3.1 หน้าแรก `#/` — home

- การ์ดนำทาง 6 section จัดกลุ่มตาม IA
- **การ์ด "สร้างภาคเรียนใหม่ / โคลนเทอมเดิม"** — badge เทอมปัจจุบัน + badge-amber เทอมว่าง + CTA ม่วงใหญ่ → `CreateTermModal` (กลยุทธ์ **clone** default: เลือกต้นทาง + checkbox 4 ตัว ครูและบทบาท / ห้องเรียนและครูประจำชั้น / โครงสร้างภาระงานสอน / กิจกรรมพิเศษ → `[⧉ ยืนยันและโคลนข้อมูลเข้าเทอมใหม่]` · **เทอมเปล่า** → `[＋ สร้างเทอมเปล่าและไปที่การนำเข้าไฟล์]` → auto-scroll + flash ที่ panel นำเข้า)
- **panel "🚀 นำเข้าข้อมูลเริ่มต้น (จาก 2 ไฟล์)"** — เลือกไฟล์ภาระงาน + ไฟล์คาบพิเศษ → `✓ N แถว` → นำเข้าทั้งสองไฟล์ → summary + ลิงก์ไปทะเบียน · import ผ่าน `saveStaffBatch({..., label: "เทอม X-1 (เริ่มต้น)", note})` + `bulkCreateActivities`

### 3.2 ทะเบียนห้อง `#/rooms` — v3 lens view + unified toolbar

| ส่วน | รายละเอียด |
|---|---|
| **Lens (Group By)** | `ระดับชั้น` (default — 2 sections: 🏫 homeroom accordion ตามช่วงชั้น + 🧪 lab/special) · `อาคาร` (accordion ตามอาคาร เรียงชั้น 1→2→3, ไม่ระบุอาคารท้าย) · `โครงการ` (accordion ตามแท็ก — ห้องหลายแท็กซ้ำทุกกลุ่ม, ไม่มีแท็ก → "ห้องเรียนปกติ (ไม่มีแท็ก)") · `รวมทั้งหมด` (ตารางยาว 1 ผืน — หัว รหัส/ชื่อ/การใช้งาน sort ▲▼) |
| **Unified toolbar (แถวเดียว)** | ซ้าย: seg + band pills `text-xs` (ซ่อนช่วงชั้น count=0) + `🏷️ โครงการพิเศษ ▾` multi-checkbox (OR · แสดง `🏷️ โครงการ: MEP (n ห้อง) ✕` + ปุ่มเคลียร์) │ ขวา: search + select ประเภท + `⇅ พับ/กางทั้งหมด` (ซ่อนโหมด flat) + badge `n/total` |
| **Row (~40px, 7 cols)** | code chip · ชื่อหนา + 🕒(previous_names) + ✨(auto_created) · badge ประเภท · `ป.1 (ป.ต้น)` · `🏢 อาคาร · ชั้น` · `🔗 n รายการ` chip (term-scoped → popover) หรือ "ยังไม่มีการใช้งาน" · `✎` `🗑` |
| **Delete guard** | usage (เทอมปัจจุบัน) > 0 → 🗑 disabled + tooltip "ไม่สามารถลบได้เนื่องจากมีภาระงานสอนผูกอยู่ n รายการ" · = 0 → 2-step confirm → `deleteRoom` (soft-delete, opacity-60) |
| **Import** | `＋ เพิ่มห้อง ▾` → Excel 5 col `ชื่อห้อง/รหัสห้อง/ประเภท/อาคาร/ชั้น` (ดาวน์โหลดเทมเพลตได้) / paste `ชื่อห้อง[, อาคาร, ชั้น]` / manual → preview → `bulkCreateRooms` |
| **RoomModal (v2.5)** | ชื่อ* + รหัส + ประเภท + อาคาร + ชั้น + ช่วงชั้น + ระดับชั้น + (edit: is_active + 🕒 previous_names) — homeroom auto-detect ชั้น/ช่วงชั้นจากชื่อ (`gradeLevelFromRoomName`) · rename → push ชื่อเก่าเข้า `previous_names` (+academic_year/term) · ชื่อซ้ำ reject |

### 3.3 คลังวิชา `#/subjects` — v3 unified toolbar + tag lens

| ส่วน | รายละเอียด |
|---|---|
| **Lens** | `กลุ่มสาระ` (default, accordion ตาม `subject_area`) · `โครงการ` (accordion ตามแท็ก — วิชาหลายแท็กซ้ำทุกกลุ่ม, ไม่มีแท็ก → "วิชาปกติ") |
| **Unified toolbar** | seg + area pills ป้ายย่อ (`SUBJECT_AREA_SHORT` — ไทย/คณิต/วิทย์ฯ/สังคมฯ/สุข-พละ/ตปท./การงานฯ/กิจกรรมฯ; accordion ยังชื่อเต็ม; ซ่อนกลุ่ม count=0) + `🏷️ โครงการพิเศษ ▾` (OR · `subjectTagSel`) │ ขวา: `⇅ พับ/กาง` + search — pills container `flex-wrap` ไม่มี scrollbar แนวนอน |
| **Row (~40px, 6 cols)** | code chip · ชื่อหนา + ✨(นำเข้า) + "หลายชั้น" + 🏷️ tag badges + badge ปิดใช้งาน · `ป.1, ป.2 (ป.ต้น)` · ครู chips (≤3 +N) · `ใช้ใน n การ์ด`/`ยังไม่มีการ์ด` · `✎`/`🗑` |
| **Import** | `＋ เพิ่มวิชา ▾` → Excel 5 col `ชื่อวิชา/รหัสวิชา/กลุ่มสาระ/ระดับชั้น/ครูผู้สอน` / paste (live parse + preview) / manual → `bulkCreateSubjects` (dedupe code หรือ ชื่อ+grade_levels · resolve teacher names → warnings) |
| **Modal** | + ป้ายกำกับ/โครงการพิเศษ (`sm-tags` TagInput, suggestions จาก `allSubjectTags()`) |
| **หมายเหตุ** | `saveStaffBatch` upsert วิชาเข้าคลังอัตโนมัติ (area จาก department/`mapSubjectToDepartment`, grade จาก classroom, `auto_created`, warning + `created_subjects`) |

### 3.4 กิจกรรมพิเศษ `#/activities` — v3 unified toolbar + tag lens

| ส่วน | รายละเอียด |
|---|---|
| **Lens** | `ช่วงชั้น` (default, ตาม `BAND_ORDER`) · `โครงการ` (accordion ตามแท็ก — หลายแท็กซ้ำทุกกลุ่ม, ไม่มีแท็ก → "กิจกรรมปกติ") |
| **Unified toolbar** | seg + band pills (`activityBandFilter`) + `🏷️ โครงการพิเศษ ▾` (OR · `activityTagSel`) │ ขวา: `⇅ พับ/กาง` + search |
| **Compact table** | accordion ตามช่วงชั้น — cols: ชื่อ+✨(auto_created)+`📌 ตรึงคาบ`+🏷️ tags · `พุธ คาบ 6,7` · `n คาบ` · ครู chips (≤3 +N) · `✎`/`🗑` |
| **Dual-ingestion** | `＋ เพิ่มกิจกรรมพิเศษ ▾` → Excel 7 col `ชื่อกิจกรรม\|ช่วงชั้น\|วัน\|คาบ\|จำนวนคาบ\|ครู\|ตรึงคาบ` / paste (live parse) / manual → `bulkCreateActivities` (`auto_created: true` · skip dup ชื่อ+band+วัน+คาบ) |
| **ActivityModal** | ชื่อ* + ช่วงชั้น + วัน + คาบเริ่ม/สิ้น (clamp, start ≤ end) + จำนวนคาบ = end−start+1 (auto) + 📌 ตรึงคาบ + ครู TagInput → `teacher_ids` |
| **Scope** | **term-scoped** — เปลี่ยนตามปี/เทอมใน top bar |

### 3.5 ทะเบียนครู `#/roster` — ของเดิม + chained

- loading/empty/search/select/2-step confirm (ปิดใช้งาน/ลบถาวร) + per-row `[ภาระงาน][✎][ปิด][🗑]`
- **TeacherProfileModal:** `[💾 บันทึกข้อมูล]` (ปิดเฉย) และ `[💾 บันทึก & จัดภาระงานสอนต่อ ➔]` (chained → saveStaffProfile → ปิด modal → auto-open `TeacherAssignmentDrawer` ของครูคนนั้น ใช้ `teacher_id` จาก response, fallback หาจาก `DB.teachers`)
- **TeacherAssignmentDrawer:** subjects + room chips **กรองตาม `grade_levels` ของวิชาที่เลือก** + field `ห้องปฏิบัติการ` (datalist เฉพาะ lab) + badge ภาระสด

### 3.6 ตารางภาระงาน `#/grid` — 4 view modes + unified toolbar v4 + compact grid v5

| ส่วน | รายละเอียด |
|---|---|
| **View mode (4)** | `▦ ตาราง` (admin — **compact 7 cols v5** + combobox pickers + paste/save) · `👤 รายครู` (**default** — accordion + homeroom chips + คาบรวม + badge ภาระ + ตารางวิชาย่อย: ห้อง+แล็บรวมคอลัมน์ · ครูร่วมแสดงชื่อ) · `🧪 กลุ่มสาระ` (lens-card: จำนวนครู + คาบรวม + badge เกิน/ว่าง + badge อำพัน "⚠ N วิชายังไม่มีผู้สอน" + progress bar X/20 ต่อครู) · `🏫 ช่วงชั้น` (lens-card: ครู/วิชา/คาบ + ครูประจำชั้น chips + วิชา n ห้อง · n คาบ) |
| **Unified toolbar (v4+v5)** | กล่องขาว `bg-white border border-slate-200 rounded-lg p-2.5 mb-4` — แถว 1: ซ้าย view seg · กลาง `ภาระรวมรายครู:` + chips exception-first `⚠️ เกินภาระ N คน▾` / `ℹ️ คาบยังไม่ครบ N คน▾` (popover รายชื่อ+คาบ → คลิกชื่อ `App.focusTeacher` ข้ามไปแก้ไขแถวครูนั้น) + `✓ ปกติ N คน` (`computeWorkloadTotals` ทั้งเทอม ไม่ขึ้นกับ filter) · ขวา `🔍 ค้นหาครู/วิชา/ห้อง` + `💾 บันทึกทั้งหมด` + `↻ รีเฟรช` — แถว 2: filter bar 5 selects (กลุ่มสาระ/ช่วงชั้น/ห้อง/ครู/วิชา) |
| **7 คอลัมน์ (v5)** | `ครูผู้สอน \| วิชาที่สอน \| ห้องเรียน/สถานที่ \| แผนการเรียน \| คาบ/สัปดาห์ \| ครูร่วมสอน \| จัดการ` (`STAFF_GRID_HEADERS_COMPACT` — UI-only; **ไม่มี min-w-[1380px] แล้ว**) — ชื่อ/กลุ่มสาระ/อีเมล/ห้องประจำชั้น ไม่ใช่ input แต่แสดงเป็น meta text ใต้ teacher cell (auto-fill จาก roster) |
| **Combobox pickers (v5)** | vanilla searchable select (`comboHtml`/`comboMultiHtml` + `initCombo` — pattern เดียวกับ `initTag`): **ครู** (พิมพ์รหัส/ชื่อ → `setTeacher` auto-fill โปรไฟล์; free-text = ครูใหม่) · **วิชา** (ช่องเดียว รหัส+ชื่อ → `setSubjectSmart` ผูกคู่กัน) · **ห้อง** (grouped `[ห้องเรียนทั่วไป]/[ห้องปฏิบัติการ/แล็บ]/[ห้องพิเศษ]` + sub รหัส·อาคาร·ชั้น; ห้องใหม่ → amber "สร้างอัตโนมัติ") · **ครูร่วมสอน** (multi-select chips → `secondary_teacher_codes[]`) — keyboard ↑↓/Enter/Esc · แถวที่มี lab โชว์ meta "แล็บ: X" (แก้ใน Drawer) |
| **Smart ingestion (v5)** | paste/upload 12-13 cols เดิม → `enrichRowsFromMaster()` map เข้า roster/catalog อัตโนมัติ (เติม department/email/homeroom/subject_code/co-teacher list) → preview → เพิ่มแถว — export/เทมเพลตคง `STAFF_GRID_HEADERS` 12 cols |
| **Banner stack** | notice → ⚠ identifier conflicts → ⚠ unknown rooms (pre-save, บันทึกแล้ว auto-create) → ⚠ server warnings (post-save) → ⚠ revision (read-only) |
| **Error jump** | rowErrors > 0 → แถบแดง + `[ข้ามไปยังแถวที่มีข้อผิดพลาด (k/N)]` — scroll + focus แถว error ถัดไปแบบวงกลม · แถว error เก็บไว้แก้ต่อ (ไม่ลบทิ้ง) |
| **Revision view** | แถบส้ม "กำลังดูเวอร์ชัน: X — read-only" — input + toolbar disabled; แก้ไขผ่าน `[เพิ่ม/ลดครู]` → สร้างเวอร์ชันใหม่เสมอ (append-only) |
| **เทอมว่าง** | CTA กลางการ์ด `＋ เพิ่มแถว` / `📋 วางจาก Clipboard` / `นำเข้า/ส่งออก Excel ▾` (ไม่ใช่ "ไม่มีข้อมูล" เฉย ๆ) |
| **Badge palette (v4)** | `badge-tag` violet-100/700/200 · `badge-homeroom` sky-100/700/200 · `badge-overload` rose-100/700/200 semibold · `badge-normal` emerald-100/700/200 · `badge-underload` slate-100/600/200 · `badge-fixed` amber-100/800/300 |

### 3.7 ประวัติเวอร์ชัน `#/history`

- accordion ปี-เทอม + snapshot rows + `[เปิดดูเวอร์ชันนี้]` (read-only grid) + `[เพิ่ม/ลดครู]` → grid แก้ไข (append-only)
- **`[＋ สร้าง Snapshot ใหม่]`** → modal ปี/เทอม + Label + Note → `createSnapshot` (snapshot ตารางปัจจุบันเป็น rev ใหม่ — ไม่แตะเวอร์ชันเก่า)
- Snapshot อัตโนมัติทุก save (`saveStaffBatch`) — import เริ่มต้น label "เทอม X-1 (เริ่มต้น)" + note
- `⧉ โคลนเทอม` อยู่ที่หน้านี้ + modal `＋ เพิ่มเทอม` (ตัวเลือก 'โคลนข้อมูลจากเทอมเดิม')

### 3.8 ตารางครูเวร `#/duty` — v6–v11: ingestion + 4 view modes + matrix interaction

| ส่วน | รายละเอียด |
|---|---|
| **View modes (4)** | `🗓️ เมทริกซ์สัปดาห์` (**default** — แถว = จันทร์–ศุกร์ + อื่นๆ, คอลัมน์ = จุดเวรตาม order + sub-header กะ; cell = ชิปครู `(กะ)` + `＋ เพิ่มครู` + `✕` 2-step ปลดเวร; คอลัมน์ท้าย `＋ เพิ่มจุดเวรใหม่`; ใต้ตาราง = strip `🗓️ เวรวันหยุด/เฉพาะวันที่`) · `🏢 สรุปตามพื้นที่` (แถว = จุด, คอลัมน์ = จันทร์–ศุกร์, `✓ n ครู`/`⚠️ ขาด` + chips ครอบคลุม `X/Y กะ/สัปดาห์ (P%)` + `จุดที่ยังขาดครู N จุด`) · `👤 สรุปรายครู` (ครูทั้งโรงเรียน × รหัส/ชื่อ/กลุ่มสาระ/เวร/จำนวนครั้ง + pills `⚠️ ยังไม่มีเวร (N)` / `มีเวร > 1 วัน (N)` + แถวขยาย ✎/🗑) · `▦ รายการทั้งหมด` (ตาราง 6 คอลัมน์ + filters วัน/สถานที่/search + badge `วันหยุด` บนแถว holiday) |
| **Action bar (top right)** | `＋ เพิ่มการอยู่เวร` (modal 2 tabs — ดูด้านล่าง) · `📍 จัดการสถานที่/จุดเวร` (CRUD ชื่อเท่านั้น — ดูด้านล่าง) · `📥 ดาวน์โหลดเทมเพลต Excel` (5 คอลัมน์) · `📋 วางข้อมูล TSV / นำเข้า Excel ▾` (paste live-parse / upload .xlsx/.csv → `enrichDutyRowsFromMaster` แมปครู → preview `นำเข้าได้ n · ซ้ำ · ผิดพลาด` → `bulkCreateDuties`; **นำเข้าแล้วสลับเมทริกซ์อัตโนมัติ**; สถานที่ใหม่ auto-create เข้า `duty_locations`) |
| **เพิ่มครูอยู่เวร modal (2 tabs)** | **เวรประจำสัปดาห์ (จ-ศ)**: day pills (เลือกได้ subset, default ครบ 5) → สถานที่ dropdown (+ เพิ่มสถานที่ใหม่) → ช่วงเวลา toggle chips multi-select (เช้า/กลางวัน/เย็น + `⚡ เช้า+เย็น` + `＋ กำหนดเวลาเอง` → **dropdown 24 ชม.** `ชม. 00–23` × `นาที 00/15/30/45` × 2 จุด → preview `08:00 - 16:00`) → ครู TagInput (พิมพ์+เดาชื่อ name-first, `,`/Enter → แทกรายคน, ชื่อไม่ตรงทะเบียนไม่ขึ้นแท็ก) · **เวรวันหยุด/กำหนดเอง**: ปฏิทินเลือกวันที่ (พ.ศ./เดือน/วัน) ก่อน → สถานที่/กะ/ครู เหมือนกัน → 1 แถว/วันที่ · **Live preview**: `💡 ระบบจะบันทึก: N รายการ (ครู X คน × Y กะ ในวัน…)` + ปุ่ม `💾 บันทึก (N เวร)` (disabled เมื่อ total=0) · บันทึก loop `กะ × ครู × วัน` → `saveDuty` ทีละแถว (`duty_type: regular|holiday`) |
| **จัดการสถานที่/จุดเวร modal** | จุดเวร = **ชื่อเท่านั้น** (ไม่มีกะเริ่มต้น — เวลากำหนดตอนมอบเวร) · เพิ่ม/แก้ไขชื่อ + ลบ (2-step, ลบได้เมื่อไม่มีเวรผูก — guard `ยังมีเวรผูกอยู่ n รายการ`) + suggestion tags `[ประตู 1][ประตู 2][โรงอาหาร][สหกรณ์]` |
| **Matrix picker (in-cell)** | `＋ เพิ่มครู` → popover autocomplete ครู + slot chips (ไม่ติ๊กเริ่มต้น) + Enter-to-save → `addDutyToCell` สร้างทีละกะต่อครู |
| **Teacher widget** | `renderTeacherDutyWidget` — `📌 เวรของคุณสัปดาห์นี้` (drawer) + compact `📌 เวร: …` (roster row) — เทอมปัจจุบัน, สะท้อนทุกการแก้ทันที |
| **State sync** | แหล่งเดียว = `DB().duties` + `DB().duty_locations` — ทุก path (import/manual/matrix/chip remove/location CRUD) ลงท้าย `loadDuties()` |

### 3.9 Overlays ทั้งหมด (17)

`PastePreviewModal` (แสดง lab ด้วย `· แล็บ X`) · `TeacherProfileModal` (+ chained) · `TeacherAssignmentDrawer` (+ lab + room narrowing) · `RoomModal` · `RoomImportModal` · `SpecialActivityModal` · `SubjectModal` · `SubjectImportModal` · `ActivityImportModal` · `SnapshotModal` · `CreateTermModal` (clone wizard) · `CloneModal` · `MergeModal` · **`DutyAddModal`** (2 tabs: ประจำสัปดาห์/วันหยุด + day pills + กะ multi-select + ครู TagInput + preview) · **`DutyEditModal`** (แก้ทีละรายการ) · **`DutyImportModal`** (paste/upload 5-col preview) · **`DutyLocationsModal`** (จัดการจุดเวร — ชื่อเท่านั้น)

---

## 4. Data Contracts (หัวใจ "ไม่ต้องแมปใหม่") — contract v2 / v2.5 / v2.8

### 4.1 StaffGridRow — 12 คอลัมน์ (`STAFF_GRID_HEADERS`)

```
teacher_code | first_name | last_name | department | program_type | homeroom_classroom |
subject_code | subject_name | classroom_name | periods_per_week | is_double_period |
secondary_teacher_code | email | lab_classroom_name   ← v2 (ต่อท้าย)
secondary_teacher_codes: string[]                  ← v5 (multi co-teacher; คอลัมน์
  "ครูร่วมสอน" ใน paste รองรับ "K001, K002" — secondary_teacher_code เดิม = element แรกเสมอ)
```

- **v5 contract change (ต้อง mirror ไป production):** `StaffGridRow.secondary_teacher_codes[]`
  + `SubjectAssignment.secondary_teacher_names[]` (TermAssignment; `secondary_teacher_name`
  เดิม = คนแรกเสมอ) — backend ต้อง implement ตอน integrate
- UI: `STAFF_GRID_HEADERS_COMPACT` (7 cols) เป็น display-only — export/เทมเพลต/ingest คง 12-13 cols

### 4.2 SchoolRoom (ทะเบียนห้องกลาง — v2.5 + tags v2.8)

```
id, name, room_code?, room_type (homeroom|lab|special),
band? (early_childhood|primary_low|primary_high|lower_secondary|upper_secondary),
grade_level? (1-15), building?, floor?,
previous_names?[{name, changed_at, academic_year, term}],
auto_created, is_active, tags[string] (v2.8 — โครงการพิเศษ เช่น MEP/EP/Gifted), extra{}
```

- `room_id` อ้างอิงใน `homeroom_assignments[].classroom_id`, `subject_assignments[].classroom_id`, `subject_assignments[].lab_classroom_id`
- ห้องใหม่จาก workload import → `auto_created: true` → badge ✨ (bulk import ด้วยมือ = `auto_created: false`)
- เปลี่ยนชื่อ → ชื่อเก่า push เข้า `previous_names` (+ changed_at + academic_year/term) — ผ่าน `updateRoom`
- usage count + delete guard นับเฉพาะเทอมที่กำลังดู (ปี/เทอมจาก top bar)
- **room = single source ของ ชั้น/ช่วงชั้น** — band derive จากห้อง ไม่เก็บซ้ำ (`bandOfRoom` → fallback `gradeBandFromClassroom`)

### 4.3 SpecialActivity (ใหม่ — กิจกรรมตรึงคาบ)

```
id, name, band?, day (1-7), periods[] (contiguous), periods_count,
teacher_ids[] (หลายคน), fixed_periods, academic_year, term, is_active, tags[] (v2.8)
```
→ ตารางสอนล็อกช่วง `day × periods` ให้ทั้ง `band`

### 4.7 TeacherDuty / DutyLocation (ใหม่ — ตารางครูเวร, contract v6)

```
TeacherDuty: id (DUTY-###) · term_id ("ปี/เทอม") · teacher_code · teacher_name
             (canonical จากทะเบียนครู — fallback ชื่อที่พิมพ์) · location (string — อ้าง
             ตามชื่อจุดเวร) · time_slot ("เช้า (07:00 - 08:00)" หรือ custom "08:00 - 16:00")
             · duty_date (ชื่อวัน "จันทร์" สำหรับ regular / "YYYY-MM-DD" สำหรับ holiday)
             · day (1-7 derived) · duty_type ("regular" = เวรซ้ำจ–ศ / "holiday" = วันเดียว)
             · notes · is_active (soft-delete)

DutyLocation: id (LOC-##) · name · default_time_slot / default_time_slots[]
              (schema เก็บไว้เพื่อ back-compat กับ Excel template — UI ใหม่ไม่ใช้/ไม่ส่ง:
              จุดเวร = แค่ชื่อ, เวลากำหนดตอนมอบเวร) · order · is_active?

ID generation: DUTY-### · LOC-##
```

### 4.4 Batch save (ขยาย — room + subject resolution)

- **Req:** `{academic_year, term, rows: StaffGridRow[], label?, note?}` — `homeroom_classroom` / `classroom_name` / `lab_classroom_name` = **ชื่อห้อง**; `label`/`note` → ใส่ snapshot (เช่น `"เทอม 1-1 (เริ่มต้น)"`)
- **Server resolves:** `resolveRoomOrCreate(name)` → `room_id` (unknown → auto-create + warnings; lab → `room_type: lab`) **+ upsert `SchoolSubject`** เข้าคลังอัตโนมัติ (`auto_created: true`, `subject_area` จาก department/`mapSubjectToDepartment`, `grade_levels` จาก classroom, dedupe ด้วย code หรือ ชื่อ+grade_levels)
- **Res:** `{saved_teachers, saved_assignments, created_subjects, errors[], warnings[]}` + snapshot revision ใหม่ทุกครั้ง (ADR-0020)

### 4.5 TermAssignment (nested — เพิ่ม lab)

`..., subject_assignments[{..., classroom_id, classroom_name, lab_classroom_id, lab_classroom_name, periods_per_week, ..., secondary_teacher_names: string[] ← v5}], ...`

### 4.6 Mock API 33 methods → kruApi (backend ต้อง implement ตามนี้)

| Method | Request → Response | หมายเหตุ |
|---|---|---|
| `getStaffTeachers({q})` | → `{items: TeacherRosterItem[], total}` | เดิม |
| `getStaffAssignments({academic_year, term, revision_no})` | → `{items: TermAssignment[]}` | เดิม |
| `getStaffTerms()` | → `{items: TermSnapshot[]}` | เดิม |
| `saveStaffBatch(payload)` | → `BatchSaveResponse` | เดิม + room/subject resolution |
| `cloneStaffTerm(payload)` | → `{cloned_teachers, cloned_assignments, ...}` | เดิม |
| **`createTerm(payload)`** *(v2.8 — ใหม่)* | `{academic_year, term, strategy, source_year?, source_term?, clone_options?}` → `{term, created_assignments, cloned_teachers, cloned_activities}` | clone wizard |
| `saveStaffProfile(payload)` | → `{teacher_id, term_assignment_id, homeroom_saved}` | เดิม |
| `saveTeacherAssignments(id, payload)` | → `{saved_subjects, total_periods}` | เดิม |
| `mergeStaffTeachers(payload)` / `deactivateStaffTeacher(id)` / `deleteStaffTeacher(id)` | เดิม | เดิม |
| `getSubjects({include_inactive})` / `createSubject` / `updateSubject` / `deleteSubject` | เดิม + tags passthrough | เดิม + v2.8 |
| **`getRooms({q, room_type, include_inactive})`** *(ใหม่)* | → `{items: SchoolRoom[], total}` | rooms 5 |
| **`createRoom(payload)`** *(ใหม่)* | `{name, room_code?, room_type?, band?, grade_level?, building?, floor?}` → `{room}` | ชื่อซ้ำ reject |
| **`updateRoom(id, payload)`** *(ใหม่)* | partial + `is_active?` + `academic_year?/term?` → `{room}` | rename → previous_names |
| **`deleteRoom(id)`** *(ใหม่)* | → `{ok, used_count}` | soft-delete |
| **`bulkCreateRooms({items})`** *(v2.5 — ใหม่)* | → `{created[], skipped[], errors[]}` | bulk import |
| **`getSpecialActivities({academic_year, term, q, include_inactive})`** *(ใหม่)* | → `{items: SpecialActivity[]}` | activities 4 |
| **`saveSpecialActivity(payload)`** *(ใหม่)* | `{id?, name, band?, day, periods[], periods_count, teacher_ids[], fixed_periods, auto_created?, academic_year, term}` → `{activity}` | |
| **`deleteSpecialActivity(id)`** *(ใหม่)* | → `{ok}` | soft-delete |
| **`bulkCreateActivities({academic_year, term, items})`** *(ใหม่)* | → `{created[], skipped[], errors[], warnings[]}` | 7-col parsed |
| **`bulkCreateSubjects({items})`** *(ใหม่)* | → `{created[], skipped[], errors[], warnings[]}` | resolve teacher_names → teachers |
| **`createSnapshot({academic_year, term, label?, note?})`** *(ใหม่)* | → `{snapshot}` | append-only rev ใหม่ |
| **`getDuties({academic_year, term, q?})`** *(v6 — ใหม่)* | → `{items: TeacherDuty[], total}` | duty 8 |
| **`saveDuty(payload)`** *(v6 — ใหม่)* | `{id?, academic_year, term, teacher_code, teacher_name, location, time_slot, duty_date, day?, duty_type?, notes}` → `{duty}` | สถานที่ใหม่ auto-create เข้า `duty_locations` |
| **`bulkCreateDuties({academic_year, term, items})`** *(v6 — ใหม่)* | → `{created[], skipped[], errors[], warnings[]}` | 5-col import · skip dup (teacher+location+slot+day) · auto-create location |
| **`deleteDuty(id)`** *(v6 — ใหม่)* | → `{ok}` | soft-delete (`is_active: false`) |
| **`getDutyLocations({include_inactive?})`** *(v6.2 — ใหม่)* | → `{items: DutyLocation[]}` | เรียงตาม `order` |
| **`saveDutyLocation(payload)`** *(v6.2 — ใหม่)* | `{id?, name, default_time_slot?, default_time_slots?}` → `{location}` | rename → migrate `duties[].location` ตามชื่อเก่า · ชื่อซ้ำ reject |
| **`deleteDutyLocation(id)`** *(v6.2 — ใหม่)* | → `{ok}` | guard: ลบไม่ได้เมื่อมี duty ที่ `is_active` อ้างอิง (`ยังมีเวรผูกอยู่ n รายการ`) |

> Error format เหมือน axios: `throw { response: { data: { detail: "..." } } }`

### 4.8 Constants/helpers ที่ต้องมีในระบบจริง (จาก mock-data.js)

`STAFF_GRID_HEADERS` (12 cols) · `ROOM_TYPES`/`ROOM_TYPE_LABELS` (homeroom|lab|special) · `DAY_LABELS`/`DAY_OPTIONS` (day 1-7) · `BAND_ORDER` (+`early_childhood` หน้าสุด) · `GRADE_BAND_LABELS`/`GRADE_BAND_FULL_LABELS` · `SUBJECT_AREAS_TH` (8 สาระ + กิจกรรมพัฒนาผู้เรียน) · `SUBJECT_AREA_SHORT` · `GRADE_LEVEL_OPTIONS` (อ.1-3 = 13-15) · `PROGRAM_TYPES` (regular/mep/ep) · `WORKLOAD_LABELS` · `DEFAULT_MAX_WEEKLY_PERIODS = 20` · `STATUS_OPTIONS`/`TEACHER_STATUS_LABELS`/`TITLE_OPTIONS`/`ROLE_SUGGESTIONS`/`RANK_SUGGESTIONS`

Helpers: `buildRoomFromName` · `roomByName` · `roomTypeFromName` · `bandOfRoom` · `roomSuggestions(type)` · `gradeLevelFromRoomName` · `gradeBandFromClassroom` · `activityLabel` · `dayLabel` · `roomTypeFromLabel` · `roomFromRow` · `parseRoomCsv/Aoa` · `parseSubjectAoa/Csv` · `parseActivityAoa/Csv` · `parseStaffTsv`/`parseSheetAoa` · `mapSubjectToDepartment` · `validateStaffRow` · `computeWorkloadTotals` · `staffTemplateAoa` · `roomTemplateAoa` · `subjectTemplateAoa` · `splitThaiFullName` · `namesAgree`/`stripNameTitle` (Thai-title-aware) · `workloadStatusFor` · `teacherGroupKey` · `groupRowsByTeacher` · `computeDraftTotal` · `draftRowIsComplete`/`draftRowIsEmpty`

**Duty helpers (v6–v11):** `DUTY_GRID_HEADERS` (5 cols: รหัสครู/ชื่อครู · สถานที่/จุดปฏิบัติหน้าที่ · ช่วงเวลา · วัน/วันที่ · หมายเหตุ) · `DUTY_HEADER_ALIASES` · `parseDutyCsv/Aoa` (header-aware + positional fallback) · `dutyTemplateAoa` · `enrichDutyRowsFromMaster` (แมป code/ชื่อ → ทะเบียนครู; ไม่พบ → `_errs`) · `dutyDayFromText` (ชื่อวัน/YYYY-MM-DD → day 1-7) · `resolveDutyLocationOrCreate(name, slot)` (mirror `resolveRoomOrCreate`)

ID generation: `T###` (ครู) · `SUBJ-###` (วิชา) · `r-###` (ห้อง) · `sp-#` (กิจกรรม) · `DUTY-###` (เวร) · `LOC-##` (จุดเวร)

---

## 5. Flow เชื่อมข้อมูล (contract v2)

1. **ห้องเป็น single source:** datalist ทุกจุด (profile homeroom / grid ห้อง / drawer ห้อง / lab) ดึงจาก `rooms[]` — พิมพ์ชื่อที่ไม่มีในทะเบียน → pre-save amber warning → save สร้างอัตโนมัติ (`auto_created`)
2. **ชั้น/ช่วงชั้น derive จากห้อง:** `bandOfRoom(room)` สำหรับ registry, fallback `gradeBandFromClassroom(name)` — filter band / lens band / room-picker narrowing ใช้ logic เดียวกัน
3. **วิชา × ชั้น → ห้อง:** drawer room chips แคบลงตาม `subject.grade_levels`
4. **กิจกรรมตรึงคาบ:** term-scoped + band → ตารางสอนล็อก `day × periods`

---

## 6. สิ่งที่ต้องปรับแก้เมื่อเอาไปใช้งานจริง (หัวใจของเอกสารนี้)

### 6.1 รันไทม์ / สถาปัตยกรรม

| # | ของใน prototype | ต้องปรับเป็น | รายละเอียด |
|---|---|---|---|
| 1 | เปิด `index.html` ตรง ๆ (file://) + Tailwind/SheetJS จาก **CDN** | Build จริงใน Next.js | Tailwind ผ่าน PostCSS ที่มีอยู่แล้ว · SheetJS เป็น npm dependency · ต้องไม่มี behavior พึ่งพา CDN อีก (offline ใช้ได้) |
| 2 | ข้อมูล **in-memory + refresh = reset seed** | Backend จริง + persistence | ต้องมี migration/seed ที่ตรงกับ contract v2 (rooms/activities/terms/subjects) — seed เดิมใน mock-data.js ใช้เป็น data fixture สำหรับ dev/test ได้ |
| 3 | **Hash router** (`#/rooms` …) | Next.js App Router (หรือ router ของระบบ) | 8 หน้า: `#/` `#/rooms` `#/subjects` `#/activities` `#/duty` `#/roster` `#/grid` `#/history` — ต้องเก็บ: reload กลับมาอยู่ route เดิม · sidebar active ตาม route · `route()` จัดการ focus (ดู 6.4 #16) |
| 4 | **ไม่มี auth/RBAC** | ใช้ระบบ auth ของระบบหลัก | กำหนด role: admin แก้ได้ทุกอย่าง · หัวหน้าหมวด/สายชั้น เห็น lens views (กลุ่มสาระ/ช่วงชั้น) · **lens views = read-only เสมอ** — mapping กับ permission จริง |
| 5 | `window.KruApi` (mock 250–600ms delay) | `kruApi` module จริง | signature ตรงกันทุกตัว (ตาราง 4.6) — error format axios เหมือนเดิม · remove ความล่าช้าจำลอง |
| 6 | scope `(school_id, year, term)` เป็น state ในหน้า | ผูกกับ session/context ของระบบจริง | school = ของ user ที่ล็อกอิน · ปี/เทอม dropdown จาก terms registry (`getStaffTerms`) |
| 7 | state = plain object + re-render ทั้ง section (`innerHTML`) | useState/useReducer + React re-render | แมป 1:1 ตาม `frame.md §5` — **เขียนถูกวิธีจะหายเรื่อง search เสีย focus (6.4 #5)** |
| 8 | 2-step inline confirm (document click disarm) | pattern เดิมใน React | reuse ใน roster/rooms/grid; ขยายไป subjects/activities (6.4 #12) |

### 6.2 Backend ที่ต้อง implement ใหม่ (ยังไม่มีในระบบหลัก)

> จาก README — ระบบหลักมีของเดิมอยู่แล้ว (staff/subjects/snapshot/clone) แต่ **ต้องเพิ่ม:**

- **Room registry:** `getRooms` / `createRoom` (ชื่อซ้ำ reject) / `updateRoom` (rename → `previous_names` + academic_year/term ใน payload) / `deleteRoom` (soft + `used_count` ตามเทอม) / `bulkCreateRooms`
- **Room resolution:** `resolveRoomOrCreate(name)` ใช้ใน **ทุก** save path (`saveStaffBatch` / `saveStaffProfile` / `saveTeacherAssignments`) — unknown → auto-create (`auto_created: true`, lab → `room_type: lab`) + `warnings[{row, message}]`
- **Activities:** `getSpecialActivities` (term-scoped) / `saveSpecialActivity` / `deleteSpecialActivity` (soft) / `bulkCreateActivities` (7-col, skip dup, resolve teacher names)
- **Subject upsert ใน `saveStaffBatch`:** auto-create `SchoolSubject` (`auto_created`, area จาก `mapSubjectToDepartment`, dedupe code หรือ ชื่อ+grade_levels) + `created_subjects` ใน response
- **`createSnapshot`:** append-only revision ใหม่ของตารางปัจจุบัน (ไม่แตะเวอร์ชันเก่า) — ตรวจสอบ ADR-0020 เดิม
- **Duty roster (ตารางครูเวร):** `getDuties` / `saveDuty` (สถานที่ใหม่ → auto-create `DutyLocation`) / `bulkCreateDuties` (5-col, skip dup, `enrichDutyRowsFromMaster` ฝั่ง server ด้วย) / `deleteDuty` (soft) · `getDutyLocations` / `saveDutyLocation` (rename → migrate `duties[].location`) / `deleteDutyLocation` (guard เมื่อมีเวรผูก) · schema `TeacherDuty.duty_type` (regular|holiday) — holiday ต้องมี `duty_date` จริง
- **`createTerm`:** clone wizard (source + 4 clone_options: ครูและบทบาท / ห้องเรียนและครูประจำชั้น / โครงสร้างภาระงานสอน / กิจกรรมพิเศษ)
- **Contract ที่ backend เดิมอาจต้องขยาย:** `revision_no` ใน save response · `BatchSaveResponse` fields (errors/warnings/created_subjects)

### 6.3 Frontend mapping (3 เฟส — จาก frame.md §9 + README)

```
Phase 1 — copy โครง (เชิงกล):  HTML blocks → JSX (key/onClick) · คลาส Tailwind + btn-*/badge-*/
                                notice-*/overlay-*/lens-*/nav-* แมป components/ui variants ·
                                window.KruApi → kruApi (signature ตรง)
Phase 2 — แยก component:        renderRoster/Grid/History → StaffDirectoryContainer (grid + 4 lens)
                                renderProfileModal/Drawer → TeacherProfileModal / TeacherAssignmentDrawer
                                renderRooms → rooms/page.tsx (ใหม่) · renderActivities → activities/page.tsx (ใหม่)
                                renderSubjects → subjects/page.tsx + SubjectModal
                                Studio shell → layout เดียวกับหน้าจัดตารางสอน (top bar + local nav)
Phase 3 — redesign:              เฉพาะที่ตกลงกัน (ดู 6.6)
```

**ตารางแมปไฟล์ mock → ไฟล์ระบบจริง:**

| ไฟล์ mock | ไฟล์ระบบจริง |
|---|---|
| `index.html` (shell + 7 panes + overlay roots) | `frontend/app/plugins/kru/staff/page.tsx` (เปลี่ยนเป็น Studio layout) |
| `app.js` renderGrid | `frontend/components/staff/StaffGridPasteView.tsx` (+ lens modes) |
| `app.js` renderProfileModal | `frontend/components/staff/TeacherProfileModal.tsx` (+ chained button) |
| `app.js` renderDrawer | `frontend/components/staff/TeacherAssignmentDrawer.tsx` (+ lab + room picker) |
| `app.js` renderRooms | **ใหม่:** `frontend/app/plugins/kru/rooms/page.tsx` |
| `app.js` renderActivities | **ใหม่:** `frontend/app/plugins/kru/activities/page.tsx` |
| `app.js` renderDuty* | **ใหม่:** `frontend/app/plugins/kru/duty/page.tsx` + `components/duty/DutyMatrixView.tsx` · `DutyLocationLens.tsx` · `DutyTeacherLens.tsx` · `DutyAddModal.tsx` (2 tabs + 24h time selects) · `DutyLocationsModal.tsx` · `DutyImportModal.tsx` · `TeacherDutyWidget.tsx` |
| `app.js` renderSubjects/Modal | `frontend/app/plugins/kru/subjects/page.tsx` + `components/subjects/SubjectModal.tsx` |
| `mock-api.js` (`window.KruApi`) | `frontend/lib/kru-api.ts` (+ v2 methods) |
| `mock-data.js` constants/types | `frontend/types/staff-assignment.ts`, `types/subject.ts` + **ใหม่** `types/school-room.ts`, `types/special-activity.ts`, `types/teacher-duty.ts` |
| `mock-data.js` parsers | `frontend/lib/staff-tsv.ts`, `frontend/lib/staff-assignments.ts` + **ใหม่** `lib/rooms-import.ts`, `lib/activities-import.ts`, `lib/duty-import.ts` (5-col parse + teacher enrich) |
| `styles.css` | แมป `components/ui` variants (btn/badge/notice/overlay/nav/lens/tag-input/grade-chip) |
| — (backend) | `backend/plugins/kru/staff/*` + `subjects/*` + **ใหม่** `rooms/*` + `activities/*` + `duty/*` (room registry + resolution) |

### 6.4 a11y / UX findings จาก ux-review — ต้องแก้ระหว่างพอร์ต (19 findings + 1 note)

> Review สรุป: **3 Critical / 6 Major / 10 Minor** (ตารางต้นฉบับมี 20 แถว — #1 ถึง #20; แถวสุดท้ายเป็น code hygiene note ไม่นับเป็น finding) · แก้ที่ **component กลาง** (field helper / overlay wrapper / badge tokens) แล้วครอบคลุมทั้งแอป — อย่าไล่แก้ทีละหน้า

**3 Critical (WCAG A — ใช้ได้จริงก่อน):**

1. **Form field ไม่มี programmatic label** — `field()` สร้าง label sibling ไม่มี `for`, input ไม่มี `id` → ใช้ `<label for>` + `id` (หรือ `aria-labelledby`) ทุก input/select/textarea + `aria-required` ช่องบังคับ (ตอนนี้มีแค่ `*` ใน label text) — ครอบคลุม profile/room/subject/activity/snapshot/clone/create-term/drawer + grid filter selects
2. **Modal/drawer/popover ไม่มี dialog semantics** — overlay เป็น `<div>` เปล่า ไม่มี `role="dialog"`/`aria-modal`/`aria-labelledby`, ไม่มี focus trap, Tab หลุดไป background, ไม่มี Escape close → ใช้ dialog pattern: role + aria-modal + focus trap + Escape + คืน focus ไป trigger เมื่อปิด (popover 3 จุด: room usage / workload / tag dropdown)
3. **ตัวควบคุมสำคัญไม่มี accessible name/state** — `aria-*`/`role=` = 0 จุดทั้งไฟล์ → เพิ่ม: accessible name ปุ่ม icon-only (drawer ×, tag ×), `aria-pressed` กับ segmented control (view mode/group-by), `aria-expanded` กับ accordion toggle, `<label>`/`aria-label` กับ checkbox (select-all)

**6 Major:**

4. **Contrast < 4.5:1 หลายจุด** — ค่า fail: `pill-count` 2.56 · `nav-group-label` 2.56 · `badge-success` 3.30 · `badge-info` 3.68 · `badge-destructive` 3.76 · `badge-muted` 4.34 · `seg` 4.34 · `code-chip` 4.34 · `tag-chip` 3.86 · `text-green-600` 3.30 · `text-amber-600` 3.19 · `text-destructive` 3.76 · `btn-primary` 4.47 → ทำเป็น **CSS tokens เดียว** แมปกลับ production (เช่น slate-600 แทน slate-400, emerald-800 บน emerald-100)
5. **Search inputs เสีย focus หลัง debounce re-render** — อย่า re-render ทั้ง section (React จะหายเองถ้า render เฉพาะผลลัพธ์ / ใช้ uncontrolled input)
6. **ไม่มี aria-live/role=alert สำหรับ status** — banner/notice/error ต้องเป็น `role="status"` (success/neutral) / `role="alert"` (error) หรือ `aria-live` ที่ container คงที่
7. **Modal ฟิกซ์กว้าง overflow บนจอแคบ (Reflow)** — `.overlay-modal` ต้องมี `max-width: calc(100vw - 2rem)` + padding หลัง `.overlay-backdrop` (preview/import modals สุดกวน)
8. **`program_type` โชว์ค่า raw "regular/mep/ep"** ใน grid cell + profile select → แสดง label ไทย (ปกติ/MEP/EP) เก็บ value เป็น raw
9. **ลบแถว grid ไม่มี confirm/undo** — `App.deleteRow` splice ทันที → ใช้ 2-step inline confirm แบบ roster/rooms หรือ undo snackbar

**10 Minor (แก้พร้อมหรือ backlog):**

10. **default viewMode = "teacher"** ซ่อนตารางที่แก้ได้ — รอ product sign-off (6.6)
11. **Workload chips คำนวณทั้งเทอม** ไม่ตรงกับ filter → ใส่คำกำกับ "ทั้งเทอม" หรือคำนวณจาก filtered rows
12. **subjects/activities ลบใช้ native `confirm()`/`alert()`** → เปลี่ยนเป็น 2-step inline confirm เดียวกัน
13. **`prompt()` fallback วาง Clipboard** → ใช้ modal ในแอป (textarea + live preview แบบ import modal)
14. **`input type="number"` คาบ/สัปดาห์ ไม่มี `max`** → เพิ่ม `max="40"` + validate inline
15. **Snapshot modal ภาษา "Label"/"Note (optional)"** ปนไทย → "ชื่อเวอร์ชัน (Label)" / "หมายเหตุ (ไม่บังคับ)"
16. **ไม่มี skip-link + route change ไม่ย้าย focus** → เพิ่ม "ข้ามเมนู" → main; route เปลี่ยน → focus h1/main (tabindex=-1)
17. **🕒/✨/error-per-row อยู่ใน `title` tooltip เท่านั้น** → text/icon+text หรือ `aria-describedby`
18. **Emoji icon ตกแต่งไม่มี `aria-hidden`** → ครอบ `aria-hidden="true"`/`role="presentation"` (home cards, seg labels)
19. ~~**Grid 13 คอลัมน์ min-width 1380px + filter bar หนาแน่น**~~ → **แก้แล้ว (v5):** compact 7 คอลัมน์ + combobox pickers — ชื่อ/กลุ่มสาระ/อีเมล/ห้องประจำชั้น เป็น meta text ใต้ teacher cell (auto-fill จาก roster); lab แสดงเป็น meta badge + แก้ได้ใน Drawer
20. *(note — code hygiene)* `.badge-warning` dead code → ลบหรือใช้งานจริง

### 6.5 Backlog ค้างที่ต้องส่งต่อ (จาก README + frame §8)

- [ ] **APP_CATALOG + nav-model.ts** — วิชาเรียน/Studio ยังไม่มี entry ในคลังแอป + sidebar ของจริง
- [x] ~~**`secondary_teacher_name`** — contract รองรับแล้ว แต่ grid ยังแสดงรหัสครูร่วม~~ → v5: chips แสดงชื่อ + `secondary_teacher_names[]` (contract change — backend ต้อง implement)
- [ ] **`card_count` ไม่ clickable** — subjects ยังไม่มี breadcrumb กลับคอร์ส
- [ ] **room `extra{}`** — schema พร้อม ยังไม่มี UI สำหรับสิ่งอำนวยการ (projector/แอร์/ความจุ)
- [ ] **activities ยังไม่ visual เป็นตารางคาบ** — ตอนนี้ list; timetable จะใช้ `day × periods` ล็อก
- [ ] **pagination ทุก list** · drag-reorder · **เทอมล็อก (เทอมปิดแล้วแก้ไม่ได้?)** — รอ product/policy
- [ ] a11y หมายเหตุ: aria/label/focus trap/contrast ที่แก้ใน mock แล้ว ต้อง carry ไป components จริง (ดู comment `v4 a11y` ใน app.js/styles.css)

### 6.6 Decision รอ product sign-off

1. **grid default viewMode** — ปัจจุบัน `"teacher"` (ซ่อนตารางที่แก้ได้); review เสนอ default `"table"` เมื่อมี rows (หรือจำ viewMode สุดท้าย)
2. ~~**grid 13 คอลัมน์** — sticky 2-3 คอลัมน์แรก หรือย้ายอีเมลไป drawer~~ → **ตัดสินแล้ว (v5):** compact 7 คอลัมน์ + smart pickers
3. **workload chips** — v5 ทำ exception-first (เกิน/คาบยังไม่ครบ = actionable) แล้ว; ยังคงเป็น "ทั้งเทอม" ไม่ขึ้นกับ filter — คำนวณตาม filter ไหมยังรอ sign-off

---

## 7. เงื่อนไขห้ามละเมิด (Golden Rules)

1. **3 สัญญาไม่เปลี่ยนฝั่งเดียว** — API signatures / field names / labels+helpers ต้องตรงกับ contract v2 เป๊ะ (triage: ปัญหาที่แตะ shape ของข้อมูล → ห้ามแก้ฝั่ง mock/ฝั่งเดียว ต้องแก้ทั้ง 2 ฝั่งตอน integrate)
2. **room = single source ของ ชั้น/ช่วงชั้น** — band derive จากห้อง (`bandOfRoom` → fallback name-regex) ห้ามเก็บซ้ำ
3. **Lens views = read-only** — แก้ข้อมูลผ่านโหมดตารางเท่านั้น
4. **Revision = append-only** — แก้ไขเวอร์ชันเก่าต้องสร้าง rev ใหม่เสมอ (ADR-0020)
5. **registry-driven picker (datalist/combobox) + auto-create warning** — ห้องที่พิมพ์เองเด้งเข้าทะเบียนพร้อม badge ✨ ให้ admin ตรวจทีหลัง
6. **2-step inline confirm** ทุกจุดลบ (ครู/ห้อง/แถว grid/วิชา/กิจกรรม) — ไม่ใช้ native dialog
7. **Label/error message ภาษาไทย** — โทนเดียวกับ prototype (ดู 6.4 #15/#8)

---

## 8. Verification หลังพอร์ต

1. **Manual checklist ครบ 8 หน้า** — ใช้ checklist ใน `README.md` (หมวด "Checklist ทดสอบแบบ manual") เป็นเกณฑ์ผ่าน: state/action ทุกจุดต้อง behave เหมือน prototype
2. **Smoke test** — `_smoke.js` (ใน kru-staff, รัน `node _smoke.js`) เป็น DOM-stub smoke test จับ runtime error + ตรวจ UI state สำคัญ (เช่น teacher lens เป็น default, dropdown อยู่ title row, term-setup card เหนือ bootstrap) — พอร์ตแล้วควรมี equivalent สำหรับ React
3. **Diff สัญญา** — รัน grep เทียบชื่อ field/API signature ระหว่างโค้ดพอร์ตกับ `STAFF_GRID_HEADERS`/ตาราง 4.6 — ต้องตรง 100%
4. **QA เชิง UX** — เปรียบเทียบ: state coverage (loading/empty/error/filtered-empty) ครบทุกหน้า · banner stack grid · chained profile→drawer · term-scope switching · revision read-only
5. **a11y ไล่ 3 Critical (6.4 #1-3) + contrast (6.4 #4)** ก่อน release — ตรวจด้วย axe/WAVE

---

## 9. แหล่งอ้างอิง

- `../flow_ux_ui.md` — spec ฉบับเต็ม (screen states / actions / data fields / ASCII layout)
- `../frame.md` — กรอบงาน (architecture / IA / state / flow / reintegration mapping / triage)
- `README.md` — รายละเอียด mock (contract mapping / seed / backlog / manual checklist)
- `../docs/ux-review-kru-studio-2026-10-25.md` — 19 findings a11y/UX (3 Critical / 6 Major / 10 Minor)
- `app.js` / `styles.css` / `index.html` / `mock-data.js` / `mock-api.js` — source ของ prototype