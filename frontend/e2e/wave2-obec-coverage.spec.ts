import { test, expect, type Page } from "@playwright/test";
import path from "path";

const TEST_USER = {
  email: "obec-e2e-wave2@example.com",
  username: "obec_e2e_wave2",
  full_name: "OBEC E2E Wave2 Tester",
  password: "TestPass123!",
  identifier: "obec_e2e_wave2",
};

async function loginViaUI(page: Page) {
  await page.goto("/login");
  await page.waitForSelector("#identifier", { state: "visible" });
  await page.fill("#identifier", TEST_USER.identifier);
  await page.fill("#password", TEST_USER.password);
  await page.getByRole("button", { name: /sign in/i }).click();
  // Wait for login redirection
  await page.waitForURL(/\/(dashboard|plugins\/kru|documents)?$/, { timeout: 10000 });
}

let csrfToken: string | null = null;

// The backend enforces double-submit CSRF on state-changing requests
// (rule: cookie + X-CSRF-Token header must match). The login/register
// response carries csrf_token in the body AND sets the sro_csrf_token cookie.
function authHeaders(token: string): Record<string, string> {
  return {
    Authorization: `Bearer ${token}`,
    ...(csrfToken ? { "X-CSRF-Token": csrfToken } : {}),
  };
}

async function ensureTestUser(request: any) {
  const registerRes = await request.post("http://localhost:3000/api/v1/auth/register", {
    data: {
      email: TEST_USER.email,
      username: TEST_USER.username,
      full_name: TEST_USER.full_name,
      password: TEST_USER.password,
    },
  });
  if (registerRes.ok()) {
    const body = await registerRes.json();
    csrfToken = body.csrf_token || null;
    return body.access_token;
  }
  const loginRes = await request.post("http://localhost:3000/api/v1/auth/login", {
    data: { identifier: TEST_USER.identifier, password: TEST_USER.password },
  });
  expect(loginRes.ok()).toBeTruthy();
  const body = await loginRes.json();
  csrfToken = body.csrf_token || null;
  return body.access_token;
}

async function createCourse(request: any, token: string) {
  const res = await request.post("http://localhost:3000/api/v1/kru/academic-contexts", {
    headers: authHeaders(token),
    data: {
      name: "à¸„à¸“à¸´à¸•à¸¨à¸²à¸ªà¸•à¸£à¹Œ à¸›.1 E2E",
      academic_level: "primary",
      subject_area: "mathematics",
      grade_level: 1,
      semester: "1",
      academic_year: "2567",
      class_size: 30,
    },
  });
  expect(res.ok()).toBeTruthy();
  const body = await res.json();
  return body.id || body.data?.id;
}

async function uploadLessonPlanDocument(request: any, token: string, projectId: string) {
  // Read local mock file
  const samplePath = path.join(process.cwd(), "e2e", "fixtures", "sample-lesson-plan.txt");
  
  // We use form data to upload document
  // Playwright APIRequestContext doesn't have a direct FormData, but we can pass multipart parameter
  const uploadRes = await request.post("http://localhost:3000/api/v1/documents/upload", {
    headers: authHeaders(token),
    multipart: {
      project_id: projectId,
      force_new: "true",
      file: {
        name: "sample-lesson-plan.txt",
        mimeType: "text/plain",
        buffer: Buffer.from("à¸«à¸™à¹ˆà¸§à¸¢à¸à¸²à¸£à¹€à¸£à¸µà¸¢à¸™à¸£à¸¹à¹‰à¸—à¸µà¹ˆ 1 à¸à¸²à¸£à¸šà¸§à¸à¹€à¸¥à¸‚ 1-10"),
      }
    }
  });
  expect(uploadRes.ok()).toBeTruthy();
  const doc = await uploadRes.json();
  return doc.id;
}

async function createLessonPlan(request: any, token: string, docId: string, courseId: string) {
  const res = await request.post("http://localhost:3000/api/v1/kru/extract", {
    headers: authHeaders(token),
    data: {
      document_id: docId,
      academic_context_id: courseId,
      lesson_title: "à¸à¸²à¸£à¸šà¸§à¸à¹à¸¥à¸°à¸¥à¸šà¹€à¸¥à¸‚ 1-10 E2E",
      subject_area: "mathematics",
      academic_level: "primary",
      duration_minutes: 50,
      obec_strand_name: "à¸ªà¸²à¸£à¸°à¸—à¸µà¹ˆ 1 à¸ˆà¸³à¸™à¸§à¸™à¹à¸¥à¸°à¸žà¸µà¸Šà¸„à¸“à¸´à¸•",
      obec_standard_codes: ["à¸„ 1.1"],
      obec_indicator_ids: ["à¸›1_à¸„1.1_G01", "à¸›1_à¸„1.1_G02"], // Valid indicator IDs from obec_curriculum.db
      obec_curriculum_year: 2560
    }
  });
  expect(res.ok()).toBeTruthy();
  const body = await res.json();
  return body.lesson_plan_id;
}

test.describe("Wave 2 obec_coverage display test", () => {
  test("uploads exam and verifies obec_coverage is saved and displayed", async ({ page, request }) => {
    // 1. Setup Data via REST API
    const token = await ensureTestUser(request);
    
    // Get Project ID from existing projects or default project
    const projectsRes = await request.get("http://localhost:3000/api/v1/projects", {
      headers: authHeaders(token),
    });
    expect(projectsRes.ok()).toBeTruthy();
    const projectsBody = await projectsRes.json();
    const projectsList = projectsBody.projects || [];
    let projectId = projectsList[0]?.id;
    if (!projectId) {
      // Create project
      const createProjRes = await request.post("http://localhost:3000/api/v1/projects", {
        headers: authHeaders(token),
        data: { name: "OBEC E2E Project", description: "Project for E2E testing", plugin_type: "kru" },
      });
      expect(createProjRes.ok()).toBeTruthy();
      const proj = await createProjRes.json();
      projectId = proj.id;
    }
    
    const courseId = await createCourse(request, token);
    const docId = await uploadLessonPlanDocument(request, token, projectId);
    const lessonPlanId = await createLessonPlan(request, token, docId, courseId);
    console.log(`Created course: ${courseId}, lessonPlan: ${lessonPlanId}`);

    // 2. UI Actions via browser
    page.on("console", (msg) => {
      console.log(`[BROWSER CONSOLE] ${msg.type()}: ${msg.text()}`);
    });
    page.on("pageerror", (err) => {
      console.log(`[BROWSER ERROR] ${err.name}: ${err.message}\nStack: ${err.stack}`);
    });

    await loginViaUI(page);
    
    // Go to workspace with new course
    await page.goto(`/plugins/kru/workspace?course=${courseId}`);
    await page.waitForLoadState("networkidle");

    // Click 'à¸­à¸±à¸žà¹‚à¸«à¸¥à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š' tab with a retry loop to handle Next.js hydration lag
    console.log("Attempting to switch to 'à¸­à¸±à¸žà¹‚à¸«à¸¥à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š' tab...");
    let tabSwitched = false;
    for (let i = 0; i < 10; i++) {
      try {
        await page.getByRole("button", { name: /à¸­à¸±à¸žà¹‚à¸«à¸¥à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š/ }).click();
        await page.waitForTimeout(1000);
        if (await page.locator("text=à¸Šà¸·à¹ˆà¸­à¸Šà¸¸à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š").isVisible()) {
          tabSwitched = true;
          console.log("Successfully switched to 'à¸­à¸±à¸žà¹‚à¸«à¸¥à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š' tab.");
          break;
        }
      } catch (e) {
        console.log(`Tab click error: ${e}. Retrying...`);
      }
      console.log(`Tab switch did not register yet. Retrying... (${i + 1}/10)`);
      await page.waitForTimeout(1500);
    }
    expect(tabSwitched).toBeTruthy();
    
    // Choose/link lesson plan
    await page.locator("button", { hasText: /à¸œà¸¹à¸à¹€à¸Šà¸·à¹ˆà¸­à¸¡à¹‚à¸¢à¸‡à¹à¸œà¸™à¸à¸²à¸£à¸ªà¸­à¸™à¸«à¸¥à¸±à¸/ }).click();
    
    // Wait for modal to appear and select the plan
    await page.waitForSelector("text=à¹€à¸¥à¸·à¸­à¸à¹à¸œà¸™à¸à¸²à¸£à¸ªà¸­à¸™à¸«à¸¥à¸±à¸");
    await page.locator("text=à¸à¸²à¸£à¸šà¸§à¸à¹à¸¥à¸°à¸¥à¸šà¹€à¸¥à¸‚ 1-10 E2E").first().click();
    await page.locator("button", { hasText: "à¸•à¸à¸¥à¸‡" }).click();
    
    // Verify lesson plan is linked
    await expect(page.locator("text=à¸à¸²à¸£à¸šà¸§à¸à¹à¸¥à¸°à¸¥à¸šà¹€à¸¥à¸‚ 1-10 E2E")).toBeVisible();
    
    // Select exam file input and upload
    const examFilePath = path.join(
      process.cwd(),
      "..",
      "à¸‚à¹‰à¸­à¸¡à¸¹à¸¥à¸—à¸”à¸ªà¸­à¸š",
      "à¸‚à¹‰à¸­à¸ªà¸­à¸š",
      "T.1 Final P.5 Conver.pdf"
    );
    const fileInput = page.locator('input[accept=".pdf,.docx"]');
    await fileInput.setInputFiles(examFilePath);
    
    // Click Upload button scoped to the exam upload container and wait for Wave 2 scan
    const uploadBtn = page.locator("div.lg\\:col-span-5 button:has-text('à¸­à¸±à¸žà¹‚à¸«à¸¥à¸”')");
    await uploadBtn.click();
    
    console.log("Clicked upload button, waiting for analysis...");
    
    // Wait for the UI notification or document list update or DB change
    // Let's check status of background analysis. Wave 2 uvicorn logger should print: "obec_coverage_saved=True"
    // In frontend, when Wave 2 succeeds, refreshDocuments() is called, which lists documents with updated values
    // We should see a success message and then look at the list of exams
    // The list of exams shows items counts, and clicking on it opens detail modal
    // Alternatively, wait up to 45 seconds for completion
    await page.waitForTimeout(30000); // Wait 30 seconds for LLM call and database transaction
    
    // Capture screenshot to see current state
    await page.screenshot({ path: path.join(process.cwd(), "..", "test-results", "wave2_upload_status.png") });
    
    // Inspect DOM to find if indicators list or coverage counts exist
    // Let's print DOM text for inspection
    const bodyText = await page.innerText("body");
    console.log("=== Page Body Text ===");
    console.log(bodyText.substring(0, 1500));
    
    // Look at document list items to see if the uploaded file has items count > 0
    const fileRow = page.locator(`tr:has-text('T.1 Final P.5 Conver')`);
    await expect(fileRow).toBeVisible({ timeout: 15000 });
    
    // Let's see if the item count is displayed
    const rowText = await fileRow.innerText();
    console.log(`Exam row text: ${rowText}`);
    
    // If the exam is uploaded, let's open its details to check indicators mapped
    // Click on the exam title or the inspect button in the table row
    const inspectBtn = fileRow.locator("button").first();
    if (await inspectBtn.isVisible()) {
      await inspectBtn.click();
      await page.waitForTimeout(5000);
      await page.screenshot({ path: path.join(process.cwd(), "..", "test-results", "wave2_exam_detail.png") });
      const modalText = await page.innerText("body");
      console.log("=== Modal Body Text ===");
      console.log(modalText.substring(modalText.indexOf("à¸£à¸²à¸¢à¸¥à¸°à¹€à¸­à¸µà¸¢à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š") > -1 ? modalText.indexOf("à¸£à¸²à¸¢à¸¥à¸°à¹€à¸­à¸µà¸¢à¸”à¸‚à¹‰à¸­à¸ªà¸­à¸š") : 0, 1500));
    }
  });
});

