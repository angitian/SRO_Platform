# docs/1.5 — แผนงานหลัง Deploy (Post-Deploy / Beta 1.5)

โฟลเดอร์นี้เก็บแผนงานและรายการสิ่งที่ต้องปรับ **หลังจาก** เปิด closed beta (Beta 1.3 → 1.5)
รวบรวมจากผลตรวจรอบก่อน deploy:

- Security audit (OWASP + STRIDE + PDPA) — ปัญหา tenant isolation / RLS / LLM validation
- Docker closed-beta readiness audit — blocking items ที่แก้แล้ว + สิ่งที่ต้องทำต่อ
- E2E + Playwright run บน Docker stack — 12 test failures + สิ่งที่ค้นพบ

## เอกสาร

| ไฟล์ | เนื้อหา |
|------|--------|
| [POST_DEPLOY_ACTION_PLAN.md](POST_DEPLOY_ACTION_PLAN.md) | รายการหลัก: ลำดับความสำคัญ, เวอร์ชันเป้าหมาย, เกณฑ์ accept |

## หลักการจัดลำดับ (maturity matrix)

| กลุ่ม | เกณฑ์ผ่าน |
|------|-----------|
| **P0 — เปิดผู้ใช้เพิ่ม** | tenant isolation + RLS จริง + LLM output validation — ห้ามขยายผู้ใช้เกิน beta cohort ก่อน P0 เสร็จ |
| **P1 — ก่อน GA / v2.0** | key management ที่ปลอดภัยขึ้น, token lifecycle, dependency CVEs, monitoring |
| **P2 — คุณภาพ** | E2E green, performance/N+1, UX polish |

> สถานะปัจจุบัน: **Beta 1.3** — stack รันได้ใน Docker, 41/52 E2E ผ่าน, deploy ได้แบบ invite-only
> เป้าหมายถัดไป: **Beta 1.5** = P0 ครบ + E2E green 52/52
