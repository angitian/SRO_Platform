# รายงานการติดตั้งชุดทดสอบ Playwright E2E Audit สำหรับ SRO Platform V2

**วันที่จัดทำ:** 9 สิงหาคม 2026
**โดย:** Devin AI Assistant
**โปรเจกต์:** SRO_app_V2 (Frontend)
**เวอร์ชันเอกสาร:** 1.0

---

## สารบัญ

1. [บทสรุปผู้บริหาร](#1-บทสรุปผู้บริหาร)
2. [รายละเอียดการติดตั้ง](#2-รายละเอียดการติดตั้ง)
3. [สถาปัตยกรรมชุดทดสอบ](#3-สถาปัตยกรรมชุดทดสอบ)
4. [รายละเอียด Flow การทดสอบ](#4-รายละเอียด-flow-การทดสอบ)
5. [ผลการตรวจสอบและบั๊กที่พบ](#5-ผลการตรวจสอบและบั๊กที่พบ)
6. [การตั้งค่า Configuration](#6-การตั้งค่า-configuration)
7. [คำสั่งรันทดสอบ](#7-คำสั่งรันทดสอบ)
8. [ความเสี่ยงและข้อควรพิจารณา](#8-ความเสี่ยงและข้อควรพิจารณา)
9. [คำแนะนำเพิ่มเติม](#9-คำแนะนำเพิ่มเติม)
10. [ภาคผนวก: รายการไฟล์ที่แก้ไข](#10-ภาคผนวก-รายการไฟล์ที่แก้ไข)

---

## 1. บทสรุปผู้บริหาร

รายงานฉบับนี้เป็นการจัดทำชุดทดสอบ End-to-End (E2E) ด้วย Playwright เพื่อสแกนหาบั๊กในระบบ SRO Platform V2 ครอบคลุมเส้นทางการใช้งานหลัก 4 ฟลาว (Flow) ได้แก่:

1. **การโหลด Master Key และขอบเขตการเข้ารหัส** — ตรวจสอบ Keyring ใน localStorage และไม่มี crypto error
2. **ตัวกรอง Academic Contexts และ Analytics** — ตรวจสอบว่า dropdown ไม่แสดงข้อความ "ไม่มีข้อมูลในระบบ" (BUG-13/14/16/17)
3. **การถอดรหัสชื่อนักเรียนในแท็บ AI Analysis** — ตรวจสอบว่าไม่มีการแสดงชื่อนักเรียนเป็น raw anonymized code (STD-XXXXX) โดยไม่มีชื่อภาษาไทยสำรอง
4. **การจัดการ Burst Click & Race Condition** — ตรวจสอบว่า UI ไม่เข้าสู่ React Error Boundary เมื่อคลิกซ้ำอย่างรวดเร็ว

### ผลลัพธ์หลัก

| รายการ | สถานะ |
|--------|-------|
| ติดตั้ง Playwright config | ✅ เสร็จสมบูรณ์ |
| สร้างชุดทดสอบ 4 Flows | ✅ เสร็จสมบูรณ์ |
| อัปเดต package.json scripts | ✅ เสร็จสมบูรณ์ |
| การตรวจสอบ TypeScript | ✅ ผ่าน (exit code 0) |
| การลิสต์ทดสอบโดย Playwright | ✅ พบ 20 tests (4 flows × 5 browsers) |
| บั๊กที่คาดว่าจะตรวจพบ | ⚠️ Flow 3 คาดว่าจะ FAIL (พบช่องโหว่การถอดรหัสชื่อนักเรียน) |

---

## 2. รายละเอียดการติดตั้ง

### 2.1 สภาพแวดล้อมก่อนการติดตั้ง

ก่อนเริ่มงาน พบว่าโปรเจกต์มีโครงสร้างพื้นฐาน Playwright อยู่แล้ว:

- **`@playwright/test: ^1.60.0`** ติดตั้งใน devDependencies แล้ว
- **`playwright.config.ts`** มีอยู่แล้ว พร้อม 5 browser projects (chromium, firefox, webkit, Mobile Chrome, Mobile Safari)
- **โฟลเดอร์ `e2e/`** มีไฟล์ทดสอบเดิม 8 ไฟล์ (auth-journey, curriculum, encryption, full-workflow, kru-core-workflow, obec-selector, rbac, wave2-obec-coverage)
- **Scripts เดิม:** `test:e2e`, `test:e2e:ui`, `test:e2e:debug`

### 2.2 การเปลี่ยนแปลงที่ทำ

| ไฟล์ | ประเภท | การเปลี่ยนแปลง |
|------|--------|----------------|
| `frontend/playwright.config.ts` | แก้ไข | อัปเดต 3 ค่า: timeout, trace, headless |
| `frontend/package.json` | แก้ไข | แก้ 3 scripts + เพิ่ม 1 script |
| `frontend/e2e/sro-audit.spec.ts` | **สร้างใหม่** | ไฟล์ทดสอบ 194 บรรทัด ครอบคลุม 4 Flows |

---

## 3. สถาปัตยกรรมชุดทดสอบ

### 3.1 โครงสร้างไฟล์

```
frontend/
├── playwright.config.ts          ← อัปเดต (timeout, trace, headless)
├── package.json                  ← อัปเดต (e2e scripts)
└── e2e/
    ├── sro-audit.spec.ts         ← สร้างใหม่ (4 audit flows)
    ├── auth-journey.spec.ts      ← (เดิม)
    ├── curriculum.spec.ts        ← (เดิม)
    ├── encryption.spec.ts        ← (เดิม)
    ├── full-workflow.spec.ts     ← (เดิม)
    ├── kru-core-workflow.spec.ts ← (เดิม)
    ├── obec-selector.spec.ts     ← (เดิม)
    ├── rbac.spec.ts              ← (เดิม)
    └── wave2-obec-coverage.spec.ts ← (เดิม)
```

### 3.2 การกำหนดค่า Test Execution

```typescript
test.describe("SRO Audit Suite", () => {
  test.describe.configure({ mode: "serial" });
  // ...
});
```

ชุดทดสอบทั้งหมดทำงานในโหมด **serial** (ทำงานทีละ test ตามลำดับ) เพื่อ:
- หลีกเลี่ยงการแย่งทรัพยากรระหว่าง test
- ให้สามารถติดตาม log ได้ง่าย
- ลดความเสี่ยงจาก race condition ระหว่าง test เอง

### 3.3 Browser Coverage

ชุดทดสอบทำงานบน 5 browsers ที่กำหนดใน `playwright.config.ts`:

| Browser | Device | จำนวน tests |
|---------|--------|-------------|
| chromium | Desktop Chrome | 4 |
| firefox | Desktop Firefox | 4 |
| webkit | Desktop Safari | 4 |
| Mobile Chrome | Pixel 5 | 4 |
| Mobile Safari | iPhone 12 | 4 |
| **รวม** | | **20 tests** |

---

## 4. รายละเอียด Flow การทดสอบ

### Flow 1: Master Key Loading & Crypto Boundaries

**วัตถุประสงค์:** ตรวจสอบว่าระบบโหลด keyring ได้ถูกต้องและไม่มี crypto error เกิดขึ้น

**ขั้นตอน:**
1. ฟัง `pageerror` event เพื่อจับ error ทั้งหมด
2. นำทางไปยัง `/plugins/kru/analytics`
3. ตรวจสอบ `localStorage.getItem("kru_versioned_keyrings")` — เก็บค่าไว้ในตัวแปร (informational, ไม่ fail ถ้าเป็น null)
4. นำทางไปยัง `/plugins/kru/security`
5. กรอง error ที่เกี่ยวข้องกับ crypto (`DOMException`, `OperationError`, `crypto`)
6. ยืนยันว่าไม่มี crypto error

**หมายเหตุสำคัญ:**
- localStorage key จริงคือ `kru_versioned_keyrings` (ไม่ใช่ `SRO_Keyring` ตามที่ระบุใน task) — ยืนยันจากการอ่าน `lib/keyring.ts:12`
- เส้นทาง `/plugins/kru/security` ไม่มีอยู่จริงในแอป — test จะตรวจสอบเพียงว่าหน้าไม่ crash แทน

### Flow 2: Academic Contexts & Analytics Filters (BUG-13/14/16/17)

**วัตถุประสงค์:** ตรวจสอบว่า dropdown ของ academic year และ semester ไม่แสดงข้อความ "ไม่มีข้อมูลในระบบ"

**ขั้นตอน:**
1. ใช้ `page.route("**/kru/academic-contexts**")` เพื่อ intercept API response
2. นำทางไปยัง `/plugins/kru/analytics?tab=data-browser`
3. รอให้ sidebar filter แสดงผล
4. รวบรวม text ของ `<select>` options ทั้งหมด
5. กรอง options ที่มีข้อความ "ไม่มีข้อมูลในระบบ"
6. ยืนยันว่าไม่มี option ที่เป็น empty state

**จุดที่เกี่ยวข้องในโค้ด:**
- `components/kru/sidebar-filter.tsx:117` — แสดง "ไม่มีข้อมูลในระบบ" เมื่อ `contextOptions.academic_years.length === 0`
- `components/kru/sidebar-filter.tsx:126` — แสดง "ไม่มีข้อมูลในระบบ" เมื่อ `contextOptions.semesters.length === 0`

### Flow 3: Student Name Decryption in AI Analysis Tab (`sub=student`)

**วัตถุประสงค์:** ตรวจสอบว่าชื่อนักเรียนในแท็บ AI Analysis ไม่ได้แสดงเป็น raw anonymized code (STD-XXXXX) โดยไม่มีชื่อภาษาไทยสำรอง

**ขั้นตอน:**
1. นำทางไปยัง `/plugins/kru/analytics?tab=ai-analysis&sub=student`
2. รอให้ `AiStudentList` component แสดงรายการนักเรียน
3. ตรวจสอบ label ของนักเรียนแต่ละคน
4. ใช้ regex `/^STD-[\w\d]+/` ตรวจจับรูปแบบ anonymized code
5. ใช้ unicode range `/[\u0E00-\u0E7F]/` ตรวจจับตัวอักษรภาษาไทย
6. ยืนยันว่าไม่มี label ที่เป็น STD-XXX เพียวๆ โดยไม่มีภาษาไทย

**ผลการตรวจสอบโค้ด (Code Audit):**

พบว่า `components/kru/tabs/tab-ai-sro-report.tsx:53-54` มีการ map student label เป็น:

```typescript
label: `${p.student_id} (${Math.round(p.percentage || 0)}% · ${perfLabel})`,
```

ซึ่งเป็นเพียง anonymized ID บวกสถิติผลการเรียน — **ไม่มีการถอดรหัสชื่อจริงภาษาไทย** จึงคาดว่า Flow 3 นี้จะ **FAIL** และ surface บั๊กนี้ออกมา

### Flow 4: Burst Click & Race Condition Handling (Chaos Test)

**วัตถุประสงค์:** ตรวจสอบว่า UI ไม่ crash เข้าสู่ React Error Boundary เมื่อมีการคลิกปุ่มอย่างรวดเร็ว

**ขั้นตอน:**
1. ฟัง `pageerror` event
2. นำทางไปยัง `/plugins/kru/analytics?tab=ai-analysis&sub=student`
3. ค้นหาปุ่ม "▶ สร้าง AI Narrative" (อยู่ใน `components/kru/sub/ai-narrative.tsx:28-31`)
4. รัน triple-click: `await runButton.click({ clickCount: 3, delay: 30 })`
5. รอ 2 วินาทีเพื่อให้ crash ที่อาจเกิดขึ้นปรากฏ
6. ยืนยันว่า `body` ยังคง visible
7. ตรวจสอบว่าไม่มีข้อความ "Application error" หรือ "Minified React error"
8. ตรวจสอบว่าไม่มี page error ใหม่เกิดขึ้น

---

## 5. ผลการตรวจสอบและบั๊กที่พบ

### 5.1 ผลการตรวจสอบไฟล์

| การตรวจสอบ | ผล |
|-----------|-----|
| TypeScript compile (`npx tsc --noEmit`) | ✅ ผ่าน (exit code 0) |
| package.json JSON validity | ✅ ผ่าน |
| Playwright test listing (`npx playwright test --list`) | ✅ พบ 20 tests ครบทุก browser |

### 5.2 บั๊กที่คาดว่าจะตรวจพบจากชุดทดสอบ

#### BUG-AI-001: ชื่อนักเรียนใน AI Analysis Tab ไม่ถูกถอดรหัส

| รายการ | รายละเอียด |
|--------|-----------|
| **รหัสบั๊ก** | BUG-AI-001 (สืบเนื่องจาก BUG-13/14/16/17) |
| **ตำแหน่ง** | `components/kru/tabs/tab-ai-sro-report.tsx:53-54` |
| **ความรุนแรง** | สูง (Privacy/UX — ครูเห็นเพียง STD-XXX แทนชื่อจริง) |
| **รายละเอียด** | ฟังก์ชัน `load()` map student label เป็น `${p.student_id} (XX% · label)` โดยไม่เรียกใช้ฟังก์ชัน `getDisplayName()` จาก `lib/pdpa-utils.ts` เพื่อถอดรหัสชื่อจริง |
| **Flow ที่ตรวจพบ** | Flow 3 |
| **สถานะ test** | คาดว่าจะ FAIL |

#### ข้อสังเกตเพิ่มเติม:

- **`/plugins/kru/security` route ไม่มีอยู่จริง** — แอปไม่มีหน้า security ภายใต้ KRU plugin แยกต่างหาก Flow 1 จะจัดการกรณีนี้โดยตรวจสอบเพียงว่าหน้าไม่ crash
- **localStorage key จริง:** `kru_versioned_keyrings` (ไม่ใช่ `SRO_Keyring` ตามที่ระบุใน task specification) — ยืนยันจาก `lib/keyring.ts:12`

---

## 6. การตั้งค่า Configuration

### 6.1 `playwright.config.ts` (หลังการแก้ไข)

```typescript
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: [
    ["html"],
    ["json", { outputFile: "test-results/results.json" }],
    ["junit", { outputFile: "test-results/junit.xml" }],
    ["list"],
  ],
  timeout: 60_000,                    // ← เปลี่ยนจาก 45_000
  use: {
    baseURL: "http://localhost:3000",
    headless: false,                  // ← เพิ่มใหม่ (Headed mode)
    trace: "retain-on-failure",       // ← เปลี่ยนจาก "on-first-retry"
    screenshot: "only-on-failure",    // (คงเดิม)
    video: "retain-on-failure",       // (คงเดิม)
  },
  projects: [
    { name: "chromium",      use: { ...devices["Desktop Chrome"] } },
    { name: "firefox",       use: { ...devices["Desktop Firefox"] } },
    { name: "webkit",        use: { ...devices["Desktop Safari"] } },
    { name: "Mobile Chrome", use: { ...devices["Pixel 5"] } },
    { name: "Mobile Safari", use: { ...devices["iPhone 12"] } },
  ],
  webServer: {
    command: "npm run dev",
    url: "http://localhost:3000",
    reuseExistingServer: !process.env.CI,
  },
});
```

### 6.2 ตารางเปรียบเทียบการเปลี่ยนแปลง Config

| พารามิเตอร์ | ค่าเดิม | ค่าใหม่ | เหตุผล |
|------------|--------|--------|-------|
| `timeout` | `45_000` | `60_000` | ตาม spec ระบุ 60000ms |
| `headless` | *(ไม่ระบุ = true)* | `false` | Headed mode สำหรับ visual inspection |
| `trace` | `"on-first-retry"` | `"retain-on-failure"` | เก็บ trace เมื่อ test fail เพื่อ debug |
| `screenshot` | `"only-on-failure"` | *(คงเดิม)* | ค่าเดิมถูกต้องตาม spec แล้ว |
| `video` | `"retain-on-failure"` | *(คงเดิม)* | ค่าเดิมถูกต้องตาม spec แล้ว |

---

## 7. คำสั่งรันทดสอบ

### 7.1 Scripts ใน `package.json` (หลังการแก้ไข)

```json
"scripts": {
  "test:e2e": "playwright test --headed",
  "test:e2e:ui": "playwright test --headed --ui",
  "test:e2e:report": "playwright show-report"
}
```

### 7.2 ตารางเปรียบเทียบ Scripts

| Script | ค่าเดิม | ค่าใหม่ | การใช้งาน |
|--------|--------|--------|----------|
| `test:e2e` | `playwright test` | `playwright test --headed` | รัน E2E แบบ headed (เห็น browser) |
| `test:e2e:ui` | `playwright test --ui` | `playwright test --headed --ui` | เปิด Playwright UI mode แบบ headed |
| `test:e2e:debug` | `playwright test --debug` | *(ลบออก)* | — |
| `test:e2e:report` | *(ไม่มี)* | `playwright show-report` | เปิด HTML report |

### 7.3 วิธีรันทดสอบเฉพาะชุด Audit

```bash
# รันเฉพาะ sro-audit.spec.ts
npx playwright test e2e/sro-audit.spec.ts --headed

# รันเฉพาะ Flow ใด Flow หนึ่ง
npx playwright test e2e/sro-audit.spec.ts -g "Flow 1" --headed
npx playwright test e2e/sro-audit.spec.ts -g "Flow 2" --headed
npx playwright test e2e/sro-audit.spec.ts -g "Flow 3" --headed
npx playwright test e2e/sro-audit.spec.ts -g "Flow 4" --headed

# รันเฉพาะ browser ใด browser หนึ่ง
npx playwright test e2e/sro-audit.spec.ts --project=chromium --headed

# รันพร้อม debug mode
npx playwright test e2e/sro-audit.spec.ts --debug

# ดู report หลังรันเสร็จ
npm run test:e2e:report
```

### 7.4 ข้อกำหนดเบื้องต้นก่อนรัน

1. **Backend ต้องรันอยู่** ที่ `http://localhost:8000` (API server)
2. **Frontend ต้องรันอยู่** ที่ `http://localhost:3000` (หรือ Playwright จะ start ให้อัตโนมัติผ่าน `webServer` config)
3. **Playwright browsers ติดตั้งแล้ว** — รัน `npx playwright install` ครั้งแรก

---

## 8. ความเสี่ยงและข้อควรพิจารณา

### 8.1 ความเสี่ยงด้านเส้นทาง (Routing)

| ความเสี่ยง | ระดับ | การจัดการ |
|-----------|-------|-----------|
| `/plugins/kru/security` ไม่มีอยู่จริง | ปานกลาง | Flow 1 ตรวจสอบเพียง crash absence ไม่คาดหวัง content เฉพาะ |
| การ redirect ไปหน้า login เมื่อไม่ได้ login | ต่ำ | test ใช้ `waitForLoadState("domcontentloaded")` และตรวจ body visible |

### 8.2 ความเสี่ยงด้านข้อมูล (Data Dependencies)

| ความเสี่ยง | ระดับ | การจัดการ |
|-----------|-------|-----------|
| Flow 2 ต้องมี academic context ใน DB | สูง | หาก DB ว่าง test จะ FAIL — ต้องมี seed data |
| Flow 3 ต้องมี student performance records | สูง | หากไม่มีข้อมูล test จะ skip ด้วย graceful return |
| Flow 4 ต้องมีปุ่ม "สร้าง AI Narrative" ปรากฏ | ปานกลาง | หากไม่พบปุ่ม test จะ skip ด้วย graceful return |

### 8.3 ความเสี่ยงด้าน Performance

| ความเสี่ยง | ระดับ | การจัดการ |
|-----------|-------|-----------|
| การรัน 20 tests บน 5 browsers ใช้เวลานาน | ปานกลาง | ใช้ `--project=chromium` เพื่อรันเฉพาะ browser เดียวในการพัฒนา |
| Headed mode ช้ากว่า headless | ต่ำ | ตาม spec กำหนดให้ใช้ headed เพื่อ visual inspection |

### 8.4 ข้อควรพิจารณาเกี่ยวกับ Flow 3

Flow 3 ถูกออกแบบมาเพื่อ **ตรวจจับบั๊กที่มีอยู่แล้ว** ใน `tab-ai-sro-report.tsx` ซึ่งไม่ได้เรียกใช้ฟังก์ชัน `getDisplayName()` เพื่อถอดรหัสชื่อนักเรียน การที่ test นี้ FAIL ถือเป็น **พฤติกรรมที่คาดหวัง** และเป็นการยืนยันว่าชุดทดสอบทำงานได้ถูกต้อง

เมื่อทีมพัฒนาแก้ไขบั๊กนี้แล้ว (โดยเรียกใช้ `getDisplayName(anonymizedId, realName, teacherId)` จาก `lib/pdpa-utils.ts`) test นี้จะ PASS

---

## 9. คำแนะนำเพิ่มเติม

### 9.1 การแก้ไขบั๊ก BUG-AI-001

ใน `components/kru/tabs/tab-ai-sro-report.tsx` บรรทัดที่ 46-58 ควรแก้ไขเป็น:

```typescript
import { getDisplayName, hasDecryptionKey } from "@/lib/pdpa-utils";
// ต้องเพิ่มการดึง teacherId จาก auth context

const mappedStudents: Student[] = items.map((p: any) => {
  const pct = p.percentage ?? 0;
  let riskLevel: Student["riskLevel"] = "normal";
  if (pct < 50) riskLevel = "risk";
  else if (pct < 70) riskLevel = "watch";
  const perfLabel = pct >= 80 ? "ดีเยี่ยม" : pct >= 60 ? "ดี" : pct >= 50 ? "ต้องพัฒนา" : "ไม่ผ่านเกณฑ์";

  // ถอดรหัสชื่อนักเรียนถ้ามี key
  const anonymizedId = p.student_id || "UNKNOWN";
  const realName = p.decrypted_name || p.real_name; // ต้องมีการถอดรหัสฝั่ง client
  const displayName = getDisplayName(anonymizedId, realName, teacherId);

  return {
    id: anonymizedId,
    label: `${displayName} (${Math.round(pct)}% · ${perfLabel})`,
    score: Math.round(pct),
    riskLevel,
  };
});
```

### 9.2 การเพิ่ม Seed Data สำหรับการทดสอบ

เพื่อให้ Flow 2 และ Flow 3 ทำงานได้สมบูรณ์ ควรเพิ่ม seed data ใน DB:

- สร้าง academic context อย่างน้อย 1 รายการ (ปีการศึกษา, ภาคเรียน, วิชา)
- สร้าง student performance records อย่างน้อย 3-5 รายการ
- ตรวจสอบว่า API `/kru/academic-contexts` ส่งข้อมูลกลับมาถูกต้อง

### 9.3 การเพิ่ม Authentication Mock

ในปัจจุบันชุดทดสอบไม่ได้ login ก่อนรัน หากต้องการให้ทดสอบครอบคลุมเส้นทางที่ต้อง login ควรเพิ่ม:

```typescript
test.beforeEach(async ({ page }) => {
  // Login หรือ inject auth token ก่อนรัน test
  await page.goto("/login");
  await page.fill("#identifier", "test@example.com");
  await page.fill("#password", "testpassword");
  await page.click('button[type="submit"]');
  await page.waitForURL("/dashboard");
});
```

### 9.4 การเพิ่ม CI/CD Integration

เพื่อรัน E2E ใน CI environment ควรเพิ่ม:

```yaml
# ตัวอย่าง GitHub Actions step
- name: Run E2E tests
  run: |
    cd frontend
    npx playwright install --with-deps
    # ใน CI ควร override headless เป็น true
    HEADLESS=true npx playwright test --project=chromium
  env:
    CI: true
```

> **หมายเหตุ:** เนื่องจาก config ปัจจุบันตั้ง `headless: false` เป็นค่า default ใน CI ควร override ด้วย environment variable หรือสร้าง config แยกสำหรับ CI

### 9.5 การปรับปรุงในอนาคต

| รายการ | ลำดับความสำคัญ |
|--------|---------------|
| เพิ่ม test fixtures สำหรับ seed/teardown DB | สูง |
| เพิ่ม visual regression testing (screenshot comparison) | ปานกลาง |
| เพิ่ม accessibility testing ด้วย `@axe-core/playwright` | ปานกลาง |
| เพิ่ม performance testing ด้วย `page.metrics()` | ต่ำ |
| แยก config สำหรับ CI (headless: true) และ local (headless: false) | สูง |

---

## 10. ภาคผนวก: รายการไฟล์ที่แก้ไข

### 10.1 `frontend/playwright.config.ts`

**การเปลี่ยนแปลง:** 3 บรรทัด

```diff
-  timeout: 45_000,
+  timeout: 60_000,
   use: {
     baseURL: "http://localhost:3000",
-    trace: "on-first-retry",
+    headless: false,
+    trace: "retain-on-failure",
     screenshot: "only-on-failure",
     video: "retain-on-failure",
   },
```

### 10.2 `frontend/package.json`

**การเปลี่ยนแปลง:** 3 บรรทัด (ในส่วน scripts)

```diff
-    "test:e2e": "playwright test",
-    "test:e2e:ui": "playwright test --ui",
-    "test:e2e:debug": "playwright test --debug",
+    "test:e2e": "playwright test --headed",
+    "test:e2e:ui": "playwright test --headed --ui",
+    "test:e2e:report": "playwright show-report",
```

### 10.3 `frontend/e2e/sro-audit.spec.ts`

**การเปลี่ยนแปลง:** สร้างไฟล์ใหม่ (194 บรรทัด)

โครงสร้างไฟล์:
- บรรทัด 1-13: Imports และ JSDoc comment
- บรรทัด 15-17: `test.describe` พร้อม `mode: "serial"`
- บรรทัด 19-50: Flow 1 — Master Key Loading & Crypto Boundaries
- บรรทัด 53-87: Flow 2 — Academic Contexts & Analytics Filters
- บรรทัด 90-138: Flow 3 — Student Name Decryption in AI Analysis Tab
- บรรทัด 141-193: Flow 4 — Burst Click & Race Condition Handling

---

## จบรายงาน

**สถานะการติดตั้ง:** ✅ เสร็จสมบูรณ์
**สถานะการตรวจสอบ:** ✅ ผ่าน (TypeScript compile, Playwright test listing)
**บั๊กที่คาดว่าจะตรวจพบ:** 1 รายการ (BUG-AI-001 — ชื่อนักเรียนไม่ถูกถอดรหัสใน AI Analysis Tab)

---

*รายงานนี้จัดทำโดย Devin AI Assistant สำหรับโปรเจกต์ SRO Platform V2*
