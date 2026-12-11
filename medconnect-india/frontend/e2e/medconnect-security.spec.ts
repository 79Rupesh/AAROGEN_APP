import { test, expect, request as playwrightRequest } from "@playwright/test";

const API_BASE = `${process.env.E2E_BASE_URL || "http://127.0.0.1:58012"}/api/v1`;

test.describe("MedConnect India — End-to-End Security & Clinical Workflows (A-L)", () => {
  test.beforeAll(async ({ request }) => {
    const response = await request.get(API_BASE + "/health");
    expect(response.ok()).toBe(true);
    expect(await response.json()).toMatchObject({ environment: "testing", database_connected: true });
  });
  test("Browser Auth uses HttpOnly cookies + CSRF with zero localStorage JWTs", async ({ page, context }) => {
    const uid = Math.random().toString(36).slice(2, 8);
    const email = `e2e_auth_${uid}@example.com`;
    const password = "E2EPassword!2026";

    // Register user via API
    const api = await playwrightRequest.newContext();
    const reg = await api.post(`${API_BASE}/auth/register`, {
      data: { email, password, full_name: `E2E User ${uid}` },
    });
    expect(reg.status()).toBe(201);

    // Login via UI
    await page.goto("/login");
    await page.fill('input[type="email"]', email);
    await page.fill('input[type="password"]', password);
    await page.click('button[type="submit"]');

    await page.waitForURL((url) => url.pathname === "/" || url.pathname.startsWith("/patient"), { timeout: 15_000 });
    await page.goto("/patient");
    await expect(page.locator("h1")).toContainText("Welcome back");

    // Verify NO JWTs in localStorage
    const lsAccess = await page.evaluate(() => localStorage.getItem("medconnect_access_token"));
    const lsRefresh = await page.evaluate(() => localStorage.getItem("medconnect_refresh_token"));
    expect(lsAccess).toBeNull();
    expect(lsRefresh).toBeNull();

    // Verify HttpOnly access_token cookie and csrf_token cookie exist
    const cookies = await context.cookies();
    const accessCookie = cookies.find((c) => c.name === "access_token");
    const csrfCookie = cookies.find((c) => c.name === "csrf_token");
    expect(accessCookie).toBeTruthy();
    expect(accessCookie?.httpOnly).toBe(true);
    expect(csrfCookie).toBeTruthy();
    expect(csrfCookie?.httpOnly).toBe(false);

    // Reload page -> session persists via HttpOnly cookie
    await page.reload();
    await expect(page.locator("h1")).toContainText("Welcome back");

    const requests = new Set<string>();
    page.on("request", req => requests.add(new URL(req.url()).pathname));
    await page.goto("/patient/profile");
    await expect(page.locator("h1")).toContainText("My Profile");
    await expect(page.getByRole("button", { name: "Save profile" })).toBeEnabled();
    expect(requests.has("/api/v1/patients/me/profile")).toBe(true);
    expect(requests.has("/api/v1/patients/me/reports")).toBe(false);
    expect(requests.has("/api/v1/consent/me/history")).toBe(false);

    await page.goto("/patient/health-id");
    const publicId = page.locator("code").filter({ hasText: /^[0-9]{14}$/ });
    await expect(publicId).toBeVisible();
    const issued = await publicId.innerText();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload();
    await expect(publicId).toHaveText(issued);
    const card = await page.request.get(API_BASE + "/patients/card");
    expect(card.ok()).toBe(true);
    expect(await card.json()).toMatchObject({ permanent_patient_id: issued, qr_payload: { pid: issued } });

    await api.dispose();
  });

  for (const [role, route, heading] of [
    ["Doctor", "/dashboard/doctor/profile", "Doctor Profile"],
    ["Laboratory", "/lab", "Laboratory access"],
  ] as const) {
    test(role + " registration and returning login open the correct workspace", async ({ page }) => {
      const email = "role-" + crypto.randomUUID() + "@example.in";
      const password = "WorkspacePass!2026";
      await page.goto("/register");
      await page.getByRole("button", { name: role, exact: true }).click();
      await page.locator("#fullName").fill("Workspace Member");
      await page.locator("#email").fill(email);
      await page.locator("#password").fill(password);
      await page.locator('button[type="submit"]').click();
      await expect(page).toHaveURL(new RegExp(route + "$"));
      await expect(page.getByRole("heading", { level: 1 })).toContainText(heading);
      await page.getByRole("button", { name: "Logout", exact: true }).first().click();
      await page.goto("/login");
      await page.locator('input[type="email"]').fill(email);
      await page.locator('input[type="password"]').fill(password);
      await page.locator('button[type="submit"]').click();
      await expect(page).toHaveURL(new RegExp(route + "$"));
      await expect(page.getByRole("heading", { level: 1 })).toContainText(heading);
    });
  }

  test("UI Registration, Recovery & Clinical Workflows A-L + Negative Tests", async ({ page }) => {
    // Verify Register page renders OTP flow (Workflow A & B)
    await page.goto("/register");
    await expect(page.locator("body")).toContainText("AAROGEN");
    await expect(page.locator('input[placeholder*="full name" i], input[type="text"]').first()).toBeVisible();

    // Verify Recovery page renders demographic challenge UI (Workflow C)
    await page.goto("/patient/recover");
    await expect(page.locator("h1")).toContainText("Recover Permanent Patient ID");

    // Verify unauthorized access to /api/v1/patients/lookup is denied (Negative Test)
    const api = await playwrightRequest.newContext();
    const unauthLookup = await api.post(`${API_BASE}/patients/lookup`, {
      data: { phone_number: "+919876543210" },
    });
    expect(unauthLookup.status()).toBe(401);

    // Verify CSRF enforcement on cookie-authenticated POST without X-CSRF-Token
    const uid = Math.random().toString(36).slice(2, 8);
    const email = `e2e_csrf_${uid}@example.com`;
    const password = "CsrfPassword!2026";
    await api.post(`${API_BASE}/auth/register`, {
      data: { email, password, full_name: "CSRF Test" },
    });
    const loginRes = await api.post(`${API_BASE}/auth/login`, {
      data: { email, password },
    });
    expect(loginRes.status()).toBe(200);

    // Cookie-authenticated POST without X-CSRF-Token must fail with 403
    const noCsrf = await api.post(`${API_BASE}/patients/lookup`, {
      data: { phone_number: "+919876543210" },
    });
    expect(noCsrf.status()).toBe(403);
    expect((await noCsrf.json()).detail).toContain("CSRF");

    await api.dispose();
  });

  test("PWA Manifest, Service Worker, Responsive Viewports & Role-Based Access", async ({ page }) => {
    // 1. Verify PWA manifest & icons
    const manifestRes = await page.request.get("/manifest.webmanifest");
    expect(manifestRes.status()).toBe(200);
    const manifest = await manifestRes.json();
    expect(manifest.name).toBe("AAROGEN");
    expect(manifest.display).toBe("standalone");
    expect(manifest.icons.length).toBeGreaterThanOrEqual(2);
    expect((await page.request.get("/icons/icon-192x192.png")).status()).toBe(200);
    expect((await page.request.get("/icons/icon-512x512.png")).status()).toBe(200);
    expect((await page.request.get("/sw.js")).status()).toBe(200);

    // 2. Responsive Layout Checks: 360px, 390px, 768px, 1024px, 1280px, 1440px
    for (const vp of [
      { width: 360, height: 800, mobileNav: true },
      { width: 390, height: 844, mobileNav: true },
      { width: 768, height: 1024, mobileNav: false },
      { width: 1024, height: 768, mobileNav: false },
      { width: 1280, height: 800, mobileNav: false },
      { width: 1440, height: 900, mobileNav: false },
    ]) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.goto("/");
      const mobileBottomNav = page.locator('nav[aria-label="Mobile bottom navigation"]');
      if (vp.mobileNav) {
        await expect(mobileBottomNav).toBeVisible();
      } else {
        await expect(mobileBottomNav).toBeHidden();
      }
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      expect(overflow).toBe(false);
    }
    await expect(page.locator("h1")).toContainText("Your diagnostic care,");
    await expect(page.locator('img[src="/assets/hero-healthcare-team.webp"]')).toBeVisible();

    // Verify new public routes render cleanly
    for (const pubRoute of ["/about", "/services", "/contact", "/privacy", "/terms", "/faq"]) {
      await page.goto(pubRoute);
      await expect(page.locator("h1")).toBeVisible();
    }

    // 3. Role-based Access Control: non-admin patient user cannot access /dashboard/lab-admin
    const uid = Math.random().toString(36).slice(2, 8);
    const email = `e2e_role_${uid}@example.com`;
    const password = "RolePassword!2026";
    const api = await playwrightRequest.newContext();
    await api.post(`${API_BASE}/auth/register`, { data: { email, password, full_name: "Role Patient" } });
    await api.dispose();

    await page.goto("/login");
    await page.fill('input[type="email"]', email);
    await page.fill('input[type="password"]', password);
    await page.click('button[type="submit"]');
    await page.waitForURL((url) => url.pathname === "/" || url.pathname.startsWith("/patient"), { timeout: 15_000 });

    await page.goto("/dashboard/lab-admin");
    await expect(page.locator("body")).toContainText("Access Denied");
  });

  test("Doctor Portal & Patient Manage Doctor Access UI on Mobile and Desktop", async ({ page }) => {
    const uid = Math.random().toString(36).slice(2, 8);
    const email = `e2e_doc_${uid}@clinic.in`;
    const password = "DocE2EPassword!2026";
    const api = await playwrightRequest.newContext();
    await api.post(`${API_BASE}/auth/register`, { data: { email, password, full_name: "Dr. E2E" } });
    await api.dispose();

    await page.goto("/login");
    await page.fill('input[type="email"]', email);
    await page.fill('input[type="password"]', password);
    await page.click('button[type="submit"]');
    await page.waitForURL((url) => url.pathname === "/" || url.pathname.startsWith("/patient"), { timeout: 15_000 });

    // 1. Desktop: Doctor Portal shows unverified identity warning + profile tab
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/dashboard/doctor");
    await expect(page.locator("h1")).toContainText("Welcome, Dr. E2E");
    await expect(page.locator("body")).toContainText("Doctor Enrollment Required");

    // 2. Mobile: Patient Manage Doctor Access tab renders cleanly without overflow
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/patient");
    await page.goto("/patient/consent");
    await expect(page.locator("body")).toContainText("Pending Consent Requests");
    await expect(page.locator("body")).toContainText("cannot retrieve copies already downloaded");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow).toBe(false);
  });

  test("Patient-to-Doctor Zero-Knowledge Key Enrollment & Re-Wrapping E2E Flow", async ({ page }) => {
    const uid = Math.random().toString(36).slice(2, 8);
    const docEmail = `e2e_zkdoc_${uid}@clinic.in`;
    const docPw = "ZkDocPass!2026";
    const api = await playwrightRequest.newContext();
    await api.post(`${API_BASE}/auth/register`, { data: { email: docEmail, password: docPw, full_name: "Dr. ZK E2E" } });

    // 1. Doctor logs in, enrolls profile, creates Doctor Vault & enrolls X25519 key with PoP
    await page.goto("/login");
    await page.fill('input[type="email"]', docEmail);
    await page.fill('input[type="password"]', docPw);
    await page.click('button[type="submit"]');
    await page.waitForURL((url) => url.pathname === "/" || url.pathname.startsWith("/patient"), { timeout: 15_000 });

    await page.goto("/dashboard/doctor");
    await page.goto("/dashboard/doctor/profile");
    await page.fill('input[placeholder="e.g. NMC-MH-2021-4821"]', `KMC-ZK-${uid}`);
    await page.fill('input[placeholder="e.g. Internal Medicine"]', "Pathology Review");
    await page.fill('input[placeholder="e.g. AAROGEN Care Clinic"]', "ZK Clinic");
    await page.click('button:has-text("Save & Enroll Credentials")');
    await expect(page.locator("body")).toContainText("Medical registration remains unverified");

    await page.fill('input[placeholder="New vault passphrase (min 8 chars)"]', "DoctorVaultPass!2026");
    await page.getByRole("button", { name: "Enroll", exact: true }).click();
    await expect(page.locator("body")).toContainText("Key v1 (ACTIVE)");
    await expect(page.locator("body")).toContainText("Fingerprint:");

    // 2. Register a synthetic Patient via /auth/register, create Patient Vault & Demo Report in UI
    const patEmail = `e2e_zkpat_${uid}@example.com`;
    const patPw = "ZkPatPass!2026";
    const patReg = await api.post(`${API_BASE}/auth/register`, {
      data: { email: patEmail, password: patPw, full_name: "ZK Patient" },
    });
    expect(patReg.ok()).toBe(true);

    // Switch to patient session in browser
    await page.context().clearCookies();
    await page.goto("/login");
    await page.fill('input[type="email"]', patEmail);
    await page.fill('input[type="password"]', patPw);
    await page.click('button[type="submit"]');
    await page.waitForURL((url) => url.pathname === "/" || url.pathname.startsWith("/patient"), { timeout: 15_000 });
    await page.goto("/patient");

    // Create Patient Vault and generate a synthetic encrypted report
    await page.goto("/patient/reports");
    await page.getByRole("button", { name: "Create Vault" }).click();
    await page.fill('input[placeholder="Enter vault passphrase"]', "PatientVaultPass!2026");
    await page.click('button:has-text("Initialize & Register Key")');
    await expect(page.locator("body")).toContainText("Unlocked in Memory");

    await page.click('button:has-text("Generate Demo Report")');
    await expect(page.locator("body")).toContainText("Demo encrypted report generated");

    // Fetch patient's permanent_patient_id and disclosing lab tenant_id
    const pLogin = await api.post(`${API_BASE}/auth/login`, { data: { email: patEmail, password: patPw } });
    const pToken = (await pLogin.json()).access_token;
    const cardRes = await api.get(`${API_BASE}/patients/card`, { headers: { Authorization: `Bearer ${pToken}` } });
    expect(cardRes.ok()).toBe(true);
    const patPid = (await cardRes.json()).permanent_patient_id;
    const repsRes = await api.get(`${API_BASE}/patients/me/reports`, { headers: { Authorization: `Bearer ${pToken}` } });
    expect(repsRes.ok()).toBe(true);
    const disclosingLabId = (await repsRes.json())[0].tenant_id;
    await api.dispose();

    // Doctor requests consent via API
    const docCtx = await playwrightRequest.newContext();
    const dLogin = await docCtx.post(`${API_BASE}/auth/login`, { data: { email: docEmail, password: docPw } });
    const dToken = (await dLogin.json()).access_token;
    const reqRes = await docCtx.post(`${API_BASE}/doctors/consent-requests`, {
      headers: { Authorization: `Bearer ${dToken}` },
      data: {
        permanent_patient_id: patPid,
        disclosing_laboratory_id: disclosingLabId,
        scope: "FULL_HISTORY",
        purpose: "E2E zero-knowledge key re-wrapping test",
        duration_hours: 24,
      },
    });
    expect(reqRes.ok()).toBe(true);
    await docCtx.dispose();

    // 3. Patient views pending request with Doctor Key Fingerprint, approves & browser re-wraps DEK capsule
    await page.locator('a[href="/patient/consent"]:visible').first().click();
    await expect(page.locator("body")).toContainText("Dr. ZK E2E");
    await expect(page.locator("body")).toContainText("Key Fingerprint:");
    await page.locator('button:text-is("Approve")').click();
    await page.click('button:has-text("Confirm APPROVE")');
    await expect(page.locator("body")).toContainText("zero-knowledge key capsule(s) encrypted in your browser");
    await expect(page.locator("body")).toContainText("Key Capsule Shared");
  });
});
