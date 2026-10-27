import { test, expect, type Page } from "@playwright/test";

const WS_URL = "http://localhost:3000/plugins/kru/timetable/workspace";

async function login(page: Page) {
  await page.goto("http://localhost:3000/login", { waitUntil: "networkidle" });
  await page.getByLabel("Username or Email").fill("phase2_e2e");
  await page.getByPlaceholder(/•/).fill("Test123!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/$/, { timeout: 15000 }).catch(() => {});
}

test.describe("Timetable Studio — 10-step workflow sidebar", () => {
  test("rail shows 6 workflow stages with numbered steps", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });

    await login(page);
    await page.goto(WS_URL, { waitUntil: "networkidle" });

    // dismiss first-run wizard if present (pre-existing onboarding overlay)
    const wizardClose = page.locator('[role="dialog"] button').first();
    if (await wizardClose.isVisible().catch(() => false)) {
      await wizardClose.click({ force: true }).catch(() => {});
    }
    await page.waitForTimeout(500);

    // stage headers (text inside buttons with emoji — use regex)
    for (const title of ["เตรียมข้อมูล", "สร้างตาราง", "จัดตาราง", "แจกจ่าย", "ปรับตามกิจกรรม", "ระบบสอนแทน"]) {
      await expect(page.getByText(new RegExp(title)).first()).toBeVisible({ timeout: 10000 });
    }

    // default mode = schedules landing — card grid + create button
    await expect(page.getByRole("button", { name: /ตารางสอนของเทอม/ }).first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByRole("button", { name: /สร้างตารางสอน/ }).first()).toBeVisible({ timeout: 10000 });

    // create panel — 3 paths (โคลน / Excel / เริ่มเปล่า)
    await page.getByRole("button", { name: /สร้างตารางสอน/ }).first().click({ force: true });
    await expect(page.getByText("โคลนจากตารางเดิม").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("เริ่มเปล่า").first()).toBeVisible({ timeout: 10000 });

    // create an empty timetable → card appears + auto-selected → jumps to step 1
    await page.getByRole("button", { name: /เริ่มเปล่า/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 1 — นำเข้า & ข้อมูลครู").first()).toBeVisible({ timeout: 20000 });

    // back to landing — the new card shows as active with config button
    await page.getByRole("button", { name: /ตารางสอนของเทอม/ }).first().click({ force: true });
    await expect(page.getByText("กำลังใช้งาน").first()).toBeVisible({ timeout: 10000 });

    // open schedule config editor → change periods/day → save
    await page.locator('button[title*="ตั้งค่าตาราง"]').first().click({ force: true });
    await expect(page.getByText("นิยามคาบ").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("เงื่อนไขเสริมของ solver").first()).toBeVisible({ timeout: 10000 });
    await page.getByRole("button", { name: "ยกเลิก" }).click({ force: true });

    // step 1 (import)
    await page.getByRole("button", { name: /นำเข้า & ข้อมูลครู/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 1 — นำเข้า & ข้อมูลครู").first()).toBeVisible({ timeout: 10000 });

    // step 1 → 2 (rooms): click "ห้องเรียน & ห้องพิเศษ"
    await page.getByRole("button", { name: /ห้องเรียน & ห้องพิเศษ/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 2 — ห้องเรียน & ห้องพิเศษ").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("ห้องเรียน", { exact: true }).first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("ห้องพิเศษ", { exact: true }).first()).toBeVisible({ timeout: 10000 });

    // step 3 (special periods)
    await page.getByRole("button", { name: /คาบพิเศษ/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 3 — คาบพิเศษ").first()).toBeVisible({ timeout: 10000 });

    // step 4 (blocks) — open stage ② สร้างตาราง first (accordion)
    await page.getByRole("button", { name: /สร้างตาราง/ }).click({ force: true });
    await page.getByRole("button", { name: /สร้างบล็อกวิชา/ }).click({ force: true });
    await expect(page.getByText("สร้าง & จัดการบล็อกตารางสอน").first()).toBeVisible({ timeout: 10000 });

    // step 5 (workload)
    await page.getByRole("button", { name: /ตรวจสอบภาระงานครู/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 5 — ตรวจสอบภาระงานครู").first()).toBeVisible({ timeout: 10000 });

    // step 6 (master) — open stage ③ จัดตาราง (stage header sets mode to its first step)
    await page.getByRole("button", { name: /จัดตาราง/ }).click({ force: true });
    await expect(page.getByText("จัดตารางอัตโนมัติ").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("เผยแพร่ตารางหลัก").first()).toBeVisible({ timeout: 10000 });

    // step 7 (documents) — open stage ④ แจกจ่าย
    await page.getByRole("button", { name: /แจกจ่าย/ }).click({ force: true });
    await page.getByRole("button", { name: /เอกสารตารางสอน/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 7 — เอกสารตารางสอน").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("Export Excel").first()).toBeVisible({ timeout: 10000 });

    // step 8 (share)
    await page.getByRole("button", { name: /QR แจก/ }).first().click({ force: true });
    await expect(page.getByText("แจกลิงก์ตารางสอน").first()).toBeVisible({ timeout: 10000 });

    // step 9 (variant) — open stage ⑤ ปรับตามกิจกรรม
    await page.getByRole("button", { name: /ปรับตามกิจกรรม/ }).click({ force: true });
    await page.getByRole("button", { name: /ปรับรายวัน/ }).click({ force: true });
    await expect(page.getByText("ตารางหลักทั้งเทอมจะไม่ถูกเปลี่ยน").first()).toBeVisible({ timeout: 10000 });

    // step 10 (substitute) — open stage ⑥ ระบบสอนแทน
    await page.getByRole("button", { name: /ระบบสอนแทน/ }).click({ force: true });
    await page.getByRole("button", { name: /ครูสอนแทน & Ledger/ }).click({ force: true });
    await expect(page.getByText("ขั้นตอน 10 — ครูสอนแทน & Ledger").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("หาครูสอนแทน").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("Ledger สอนแทนสะสม").first()).toBeVisible({ timeout: 10000 });

    // cleanup — delete the timetable created earlier (accept confirm dialog)
    page.once("dialog", (d) => void d.accept());
    await page.getByRole("button", { name: /ตารางสอนของเทอม/ }).first().click({ force: true });
    await page.locator('button[title="ลบตาราง"]').first().click({ force: true });
    await page.waitForTimeout(800);

    // no JS errors (ignore pre-existing Google Sign-In noise)
    const realErrors = errors.filter(
      (e) => !e.includes("favicon") && !e.includes("GSI_LOGGER") && !e.includes("Failed to load resource")
    );
    expect(realErrors).toEqual([]);
  });
});