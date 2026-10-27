import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "fs";

const TOKEN = readFileSync("../backend/share_token.txt", "utf-8").trim();
const PUBLIC_URL = `http://localhost:3000/s/${TOKEN}`;
const WS_URL = "http://localhost:3000/plugins/kru/timetable/workspace";

async function login(page: Page) {
  await page.goto("http://localhost:3000/login", { waitUntil: "networkidle" });
  // first-run wizard may cover the page — dismiss if present
  const dismiss = page.getByRole("button", { name: /ข้าม|ปิด|เริ่มใช้งาน/ }).first();
  if (await dismiss.isVisible().catch(() => false)) {
    await dismiss.click({ force: true }).catch(() => {});
  }
  await page.getByLabel("Username or Email").fill("phase2_e2e");
  await page.getByPlaceholder(/•/).fill("Test123!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/$/, { timeout: 15000 }).catch(() => {});
}

test.describe("Timetable Studio Phase 2", () => {
  test("public viewer opens WITHOUT login and shows the grid", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });

    await page.goto(PUBLIC_URL, { waitUntil: "networkidle" });
    // No redirect to /login — page renders school name as the heading
    await expect(page).toHaveURL(/\/s\//);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible({ timeout: 10000 });
    // grid renders (table with คาบ header)
    await expect(page.getByText("คาบ", { exact: false }).first()).toBeVisible({ timeout: 10000 });
    // switch to teacher view (header toggle — exact match)
    await page.getByRole("button", { name: "ดูตามครู", exact: true }).click();
    await expect(page.getByText("ดูตามครู").first()).toBeVisible();
    // no JS errors
    expect(errors.filter((e) => !e.includes("favicon"))).toEqual([]);
  });

  test("workspace shows 6 mode tabs (after login)", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });

    await login(page);
    await page.goto(WS_URL, { waitUntil: "networkidle" });
    // first-run wizard (pre-existing onboarding) covers the screen — dismiss it
    const wizardDismiss = page.getByRole("button", { name: /เริ่มใช้งาน|ข้าม|ปิด|ปิดรับ/ }).first();
    if (await wizardDismiss.isVisible().catch(() => false)) {
      await wizardDismiss.click({ force: true }).catch(() => {});
    }
    // fullscreen (no global sidebar) — back button visible
    await expect(page.getByText("เมนูหลัก").first()).toBeVisible({ timeout: 10000 });
    // mode tabs
    for (const label of ["ตารางหลัก", "ปรับรายวัน", "สร้างบล็อก", "จัดการห้อง", "ภาระงานครู", "แจกลิงก์"]) {
      await expect(page.getByText(label).first()).toBeVisible({ timeout: 10000 });
    }
    // switch to rooms panel (data seeded: Lab-1)
    await page.getByText("จัดการห้อง").click();
    await expect(page.getByText("จัดการห้องเรียน & ห้องพิเศษ").first()).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("Lab-1").first()).toBeVisible({ timeout: 10000 });
    // switch to blocks panel
    await page.getByText("สร้างบล็อก").click();
    await expect(page.getByText("สร้าง & จัดการบล็อกตารางสอน").first()).toBeVisible({ timeout: 10000 });
    // switch to workload panel (published: 2 teachers)
    await page.getByText("ภาระงานครู").click();
    await expect(page.getByText("ตรวจสอบภาระงานครู").first()).toBeVisible({ timeout: 10000 });
    // no JS errors (ignore pre-existing Google Sign-In noise from the login page)
    const realErrors = errors.filter(
      (e) => !e.includes("favicon") && !e.includes("GSI_LOGGER") && !e.includes("Failed to load resource")
    );
    expect(realErrors).toEqual([]);
  });
});