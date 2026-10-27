# Timetable Flow Comparison — SRO_Timetable (git) vs SRO Platform V2

อ้างอิง: `github.com/angitian/SRO_Timetable` (FUNCTION_DESIGN.md / SITEMAP.md) เทียบกับ Timetable Studio ใน SRO V2 (`/plugins/kru/timetable/workspace`) — อัปเดตหลัง POC-parity sprint (ลงตารางสอน2 15.10.69.xlsx + คาบ.xlsx)

## ภาพรวม flow

| # | Git เดิม (Wizard 7 ขั้น) | SRO V2 ปัจจุบัน | สถานะ |
|---|---|---|---|
| 0 | Landing — เลือก fixture/สแนปชอต/โหลดงาน | **การ์ดตารางสอนต่อเทอม** (`ScheduleCards`) — สร้าง/โคลน/import/เลือก | ✅ ทำแล้ว |
| 1 | DataIngestion — ห้อง/ชั้น/Excel 3 sheets/ห้องพิเศษ/แยก Lab | ขั้น 1–2: ImportPanel 3 แหล่งข้อมูล (ทะเบียนบุคลากร / บทบาทจากประวัติเทอม / อัปโหลด Excel) + ไฟล์จริง Course_Mapping ไทย + Fixed_Slots/Teacher_Constraints sheets + upsert ครู/ห้อง/ห้องพิเศษ | ✅ ครบ (ทดสอบไฟล์จริง 294+9 แถว = 0 error) |
| 2 | ScheduleBlocks — `ScheduleTemplate`: days 1–7, periods 1–12, lunch, period_definitions(เวลา) | **`ScheduleConfigEditor`**: วัน 1–7, คาบ/วัน 1–12, เวลา/ประเภทต่อคาบ, lunch + PE-hot, เงื่อนไข solver ทั้งชุด | ✅ ครบ |
| 3 | TeacherWorkload — เงื่อนไขรวม + รายบุคคล (max periods, ช่องห้ามสอน) | ขั้น 5: WorkloadPanel + `teacher_constraints` JSON (unavailable slots, admin role, min/max คาบ/สัปดาห์, คาบ/วัน, ไม่สอนคาบแรก/สุดท้าย, max ติดกัน) + API `/constraints` | ✅ ครบ |
| 4 | Verification — ตรวจก่อนจัด (ความหนาแน่น, ครู×ห้อง) | preflight (backend) — capacity/fixed-slot/room ชน + P2 activity-group checks + ข้อความวินิจฉัยภาษาไทย | ✅ backend ครบ (UI = รายงาน missing blocks ใน workspace) |
| 5 | Timetable — grid, DnD, pin, สอนแทน | ขั้น 6, 9, 10: WeeklyGrid DnD + pin + DayVariant + SubstitutePanel | ✅ ครบ + เกิน |
| 6 | PrintStudio — PDF/HTML, QR, ลิงก์แชร์ | ขั้น 7–8: DocumentsPanel (Excel/print) + SharePanel (QR/ลิงก์ public) | ✅ ครบ + เกิน |

## POC parity ที่ยกมาแล้ว (sprint นี้)

### Import (ไฟล์จริง)
- `Course_Mapping` ไทยเต็มรูปแบบ — `ชื่อครู / ครูผู้สอนร่วม / วิชา / ห้องเรียน / คาบต่อสัปดาห์ / คาบคู่(ใช่/ไม่ใช่) / ห้องปฏิบัติการ / คาบแล็บ` (ตัดวงเล็บในหัวข้อ)
- จับคู่ครู deterministic: code/employee_id/email/ชื่อเต็ม → **first-name fallback** (ไฟล์จริงใช้ชื่อจริงล้วน) — ชื่อซ้ำ → error ภาษาไทย ไม่เดา
- Upsert ครู/ห้องเรียน/ห้องพิเศษที่ขาด + dedupe merge ตาม POC
- `คาบ.xlsx` (Fixed_Slots) — ชื่อกิจกรรม + ช่วงชั้น (`ป.1,ป.2,ป.3` / band บางส่วน `ม.1,ม.2`) + วันไทย + คาบหลายคาบ (`6,7`/`5,6,7`) + ครูผู้สอน N คน → ขยายเป็นบล็อกรายห้อง พร้อม `activity_group` + `fixed_slots` **ชุดเดียวกันทุกห้อง** (P2 slot synchronization)
- Sheet detection ด้วย header signature (ไม่พึ่งชื่อ sheet — ไฟล์จริงชื่อ `Sheet1`)
- `Teacher_Constraints` sheet → `teacher_constraints` บนตาราง
- **P1 zero silent drops**: `แถวทั้งหมด = นำเข้าสำเร็จ + รวมซ้ำ + ข้าม + error` พร้อม error รายแถวภาษาไทย

### Solver (CP-SAT สองเฟส — P3)
- Phase A: hard H4 → Phase B: soft H4 + `UNDER_WEIGHT` → `PARTIAL` + `missing_blocks` (ไม่คืน INFEASIBLE เปล่า)
- Activity-group units: บล็อกกลุ่มเดียวกันล็อก slot เดียวกัน + ครูผู้คุมนับครั้งเดียว
- Multi-slot pins (H6), double-period occupancy เต็ม 2 ช่อง
- ครูคุมหลายกลุ่มพร้อมกันในไฟล์จริง (เช่น อำพน — บูรณาการ+อาชีพ ศุกร์ 6,7) → นับภาระครั้งเดียว + warning ภาษาไทย ไม่ hard-fail
- H7 unavailable slots, admin role (วินัย/การเงิน), min/max คาบ, lunch guarantee, PE heat ban, heavy-subject morning
- Rule packs: workload balance (S1), subject day spacing (S2), gap clustering (DEEP), AM/PM free, subject time rules — ทุกตัว off/soft/hard ต่อตาราง
- Modes: fast | balanced | deep · days 1–7

## Gap ที่ยังเปิด

| Gap | รายละเอียด | สถานะ |
|---|---|---|
| special_days / ปฏิทินกิจกรรม | git: วันพิเศษระดับโรงเรียนใน template | V2 ใช้ DayVariant (รายวัน) แทน — ยังไม่มีระดับเทอม |
| Verification UI panel | preflight API ครบ | ยังไม่มีหน้า UI เช็คก่อนจัดแบบ git (ตอนนี้ผลตรวจมาจาก missing_blocks หลังจัด) |

## สิ่งที่ V2 ทำเหนือกว่า git เดิม

- **หลายตารางต่อเทอม** + โคลนข้ามเทอม
- **Variant รายวันไม่ทำลาย master** (pin/cut/solve/activate per date)
- **ครูสอนแทน + ledger ชั่วโมงสะสม**
- **Public share** — token link + QR + offline cache + PDPA-safe (ไม่มีชื่อนักเรียน)
- **เงื่อนไข solver off/soft/hard ต่อตาราง** — git มีแค่ weight sliders รวม
- **PDPA/audit/RBAC** — ผูกระบบโรงเรียนจริง (git เป็น standalone tool)

## สรุป

POC-parity sprint ปิด gap หลักที่เหลือจาก ADR-0024 แล้ว: **วัน 1–7**, **teacher constraints รายบุคคล**, **ไฟล์จริงครบทุกแถว (294+9)**, **Fixed_Slots multi-period**, **solver สองเฟส + rule packs ครบ** — เหลืองานเล็ก: verification UI panel เดี่ยว + special_days ระดับเทอม
