import { test, expect, type BrowserContext, type Page } from "@playwright/test";
import { createHash, generateKeyPairSync, randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";

const issuer = process.env.AUTH_TEST_FASTAPI;
const nest = process.env.E2E_NEST_ORIGIN;
const legacy = "medconnect_patient_vault_envelope";
test.skip(!issuer || !nest, "Run the isolated AUTH parity runner with --browser");
test.use({ serviceWorkers: "block" });

async function routeFixture(context: BrowserContext, useNest: () => boolean) {
  const state = { verifiedNestProfiles: 0 };
  for (const origin of [issuer!, nest!, process.env.E2E_BASE_URL!]) expect(new URL(origin).hostname).toBe("127.0.0.1");
  await context.route("**/api/v1/**", async route => {
    const source = new URL(route.request().url());
    const nestProfile = useNest() && source.pathname === "/api/v1/auth/me";
    const response = await route.fetch({ url: (nestProfile ? nest : issuer) + source.pathname + source.search });
    if (nestProfile && response.ok()) state.verifiedNestProfiles++;
    await route.fulfill({ response });
  });
  return state;
}

async function signIn(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.locator('input[type="email"]').fill(email);
  await page.locator('input[type="password"]').fill(password);
  await page.locator('button[type="submit"]').click();
  await page.waitForURL(url => url.pathname === "/" || url.pathname.startsWith("/patient"));
  await page.goto("/patient/reports");
}

async function pdfDigest(page: Page) {
  await page.getByRole("button", { name: "Decrypt & View PDF" }).click();
  await expect(page.getByText("Ed25519 Signature Verified", { exact: true })).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download PDF" }).click();
  const bytes = await readFile((await (await download).path())!);
  expect(bytes.subarray(0, 5).toString()).toBe("%PDF-");
  return createHash("sha256").update(bytes).digest("hex");
}

test("returning vault opens the original signed PDF with a Nest profile and recovers from an encrypted backup", async ({ page, request, context }) => {
  test.setTimeout(120_000);
  for (const url of [issuer!, nest!, process.env.E2E_BASE_URL!]) expect(new URL(url).hostname).toBe("127.0.0.1");
  const health = await (await request.get(issuer + "/api/v1/health")).json();
  expect(health.environment).toBe("testing");
  let nestProfile = false;
  const traffic = await routeFixture(context, () => nestProfile);
  const password = randomUUID();
  const passphrase = randomUUID();
  const owner = randomUUID() + "@example.in", other = randomUUID() + "@example.in";
  async function account(email: string) {
    const res = await request.post(issuer + "/api/v1/auth/register", { data: { email, password, full_name: "Synthetic Vault User" } });
    expect(res.status()).toBe(201);
    return (await res.json()).id as string;
  }
  const ownerId = await account(owner), otherId = await account(other);
  await signIn(page, owner, password);
  await page.getByRole("button", { name: "Create Vault" }).click();
  await page.getByPlaceholder("Enter vault passphrase").fill(passphrase);
  await page.getByRole("button", { name: "Initialize & Register Key" }).click();
  await expect(page.getByText(/X25519 cryptographic vault created/)).toBeVisible();
  await page.getByRole("button", { name: "Generate Demo Report" }).click();
  await expect(page.getByText(/Demo encrypted report generated/)).toBeVisible();
  const original = await pdfDigest(page);
  const reportId = await page.evaluate(async () => (await (await fetch("/api/v1/patients/me/reports")).json())[0].report_id as string);
  const scoped = legacy + ":" + ownerId;
  const encryptedBackup = await page.evaluate(({ scoped, legacy }) => {
    const saved = JSON.parse(localStorage.getItem(scoped)!);
    saved.publicKey = saved.publicKey.replace(/=$/, ""); // Historical, equivalent Base64 spelling.
    const backup = JSON.stringify(saved);
    localStorage.setItem(legacy, backup);
    localStorage.removeItem(scoped);
    return backup;
  }, { scoped, legacy });
  nestProfile = true;
  await context.clearCookies();
  await signIn(page, other, password);
  expect(await page.evaluate(({ legacy, otherId }) => !!localStorage.getItem(legacy) &&
    !localStorage.getItem(legacy + ":" + otherId), { legacy, otherId })).toBe(true);
  expect([403, 404]).toContain(await page.evaluate(async id => (await fetch("/api/v1/patients/reports/" + id + "/encrypted")).status, reportId));
  await context.clearCookies();
  await signIn(page, owner, password);
  expect(traffic.verifiedNestProfiles).toBeGreaterThan(0);
  await page.getByRole("button", { name: "Unlock Vault" }).click();
  expect(await page.evaluate(({ scoped, legacy, encryptedBackup }) => !localStorage.getItem(legacy) &&
    localStorage.getItem(scoped) === encryptedBackup, { scoped, legacy, encryptedBackup })).toBe(true);
  await page.getByPlaceholder("Enter vault passphrase").fill(passphrase);
  await page.getByRole("button", { name: "Unlock", exact: true }).click();
  await expect(page.getByText(/Vault unlocked in active browser memory/)).toBeVisible();
  // Exercise an old authorized bundle with the signing public key missing.
  await context.route("**/api/v1/patients/reports/*/encrypted", async route => {
    const originalBundle = await route.fetch({ url: issuer + "/api/v1/patients/reports/" + reportId + "/encrypted" });
    expect(originalBundle.status()).toBe(200);
    await route.fulfill({ response: originalBundle, json: { ...await originalBundle.json(), signer_public_key_hex: null } });
  }, { times: 1 });
  await page.getByRole("button", { name: "Decrypt & View PDF" }).click();
  await expect(page.getByText("Report signature could not be verified.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Download PDF" })).toHaveCount(0);
  expect(await pdfDigest(page)).toBe(original);

  await page.evaluate(key => localStorage.removeItem(key), scoped);
  await page.reload();
  await expect(page.getByText("Restore your encrypted vault backup to open existing reports.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Create Vault" })).toHaveCount(0);
  await page.locator('input[type="file"]').setInputFiles({ name: "vault.json", mimeType: "application/json", buffer: Buffer.from(encryptedBackup) });
  await page.getByPlaceholder("Enter vault passphrase").fill("deliberately-wrong");
  await page.getByRole("button", { name: "Unlock", exact: true }).click();
  await expect(page.getByText(/Incorrect passphrase or corrupted vault envelope/)).toBeVisible();
  expect(await page.evaluate(key => localStorage.getItem(key) === null, scoped)).toBe(true);
  await page.getByPlaceholder("Enter vault passphrase").fill(passphrase);
  await page.getByRole("button", { name: "Unlock", exact: true }).click();
  await expect(page.getByText(/Vault unlocked in active browser memory/)).toBeVisible();
  expect(await pdfDigest(page)).toBe(original);

  // An explicitly rotated patient registration still permits an owner-held old backup to open its own report.
  const replacement = Buffer.from(generateKeyPairSync("x25519").publicKey.export({ format: "jwk" }).x!, "base64url").toString("base64");
  const rotationStatus = await page.evaluate(async publicKey => {
    const csrf = document.cookie.split("; ").find(s => s.startsWith("csrf_token="))!.slice("csrf_token=".length);
    return (await fetch("/api/v1/patients/me/public-key", {
      method: "PUT", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
      body: JSON.stringify({ public_key: publicKey }),
    })).status;
  }, replacement);
  expect(rotationStatus).toBe(200);
  await page.evaluate(key => localStorage.removeItem(key), scoped);
  await page.reload();
  await expect(page.getByText("Restore your encrypted vault backup to open existing reports.")).toBeVisible();
  await page.locator('input[type="file"]').setInputFiles({ name: "older.json", mimeType: "application/json", buffer: Buffer.from(encryptedBackup) });
  await page.getByPlaceholder("Enter vault passphrase").fill(passphrase);
  await page.getByRole("button", { name: "Unlock", exact: true }).click();
  await expect(page.getByText(/Vault unlocked in active browser memory/)).toBeVisible();
  expect(await pdfDigest(page)).toBe(original);
  expect(await page.evaluate(key => localStorage.getItem(key) === null, scoped)).toBe(true);
  await page.getByRole("button", { name: "Generate Demo Report" }).click();
  await expect(page.getByText("Use the enrolled key to generate a demo report.")).toBeVisible();
  expect(await page.evaluate(async () => (await (await fetch("/api/v1/auth/me")).json()).patient_public_key)).toBe(replacement);
});

test("doctor adopts an existing device envelope and retains it during an explicit PoP rotation", async ({ page, context, request }) => {
  test.setTimeout(120_000);
  let nestProfile = false;
  const traffic = await routeFixture(context, () => nestProfile);
  expect((await (await request.get(issuer + "/api/v1/health")).json()).environment).toBe("testing");
  const email = randomUUID() + "@example.in", password = randomUUID(), passphrase = randomUUID();
  const res = await request.post(issuer + "/api/v1/auth/register", { data: { email, password, full_name: "Synthetic Vault Doctor" } });
  expect(res.status()).toBe(201);
  const owner = (await res.json()).id;
  await signIn(page, email, password);
  await page.goto("/dashboard/doctor/profile");
  await page.getByPlaceholder("e.g. NMC-MH-2021-4821").fill("TEST-" + randomUUID().slice(0, 8));
  await page.getByPlaceholder("e.g. Internal Medicine").fill("Pathology");
  await page.getByPlaceholder("e.g. AAROGEN Care Clinic").fill("Synthetic Clinic");
  await page.getByRole("button", { name: "Save & Enroll Credentials" }).click();
  await expect(page.getByText(/Medical registration remains unverified/).first()).toBeVisible();
  await page.getByPlaceholder("New vault passphrase (min 8 chars)").fill(passphrase);
  await page.getByRole("button", { name: "Enroll", exact: true }).click();
  await expect(page.getByText("Key v1 (ACTIVE)", { exact: true })).toBeVisible();
  const key = "medconnect_doctor_vault_envelope";
  const scoped = key + ":" + owner;
  const first = await page.evaluate(({ key, scoped }) => {
    const saved = localStorage.getItem(scoped)!;
    localStorage.setItem(key, saved);
    localStorage.removeItem(scoped);
    return JSON.parse(saved).publicKey as string;
  }, { key, scoped });
  nestProfile = true;
  await page.reload();
  await page.getByPlaceholder("Enter vault passphrase").fill(passphrase);
  await page.getByRole("button", { name: "Unlock", exact: true }).click();
  await expect(page.getByText(/Doctor cryptographic vault unlocked/)).toBeVisible();
  expect(traffic.verifiedNestProfiles).toBeGreaterThan(0);
  // Simulate a lost enrollment response after the real issuer has committed the rotation.
  await context.route("**/api/v1/doctors/encryption-key", async route => {
    const registered = await route.fetch({ url: issuer + "/api/v1/doctors/encryption-key" });
    expect(registered.status()).toBe(200);
    await route.fulfill({ status: 503, json: { detail: "Interrupted fixture response" } });
  }, { times: 1 });
  await page.getByPlaceholder("New vault passphrase (min 8 chars)").fill(passphrase);
  await page.getByRole("button", { name: "Rotate", exact: true }).click();
  await expect(page.getByText("Interrupted fixture response")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Key v2 (ACTIVE)", { exact: true })).toBeVisible();
  expect(await page.evaluate(({ scoped, first, key }) =>
    JSON.parse(localStorage.getItem(scoped)!).publicKey !== first &&
    JSON.parse(localStorage.getItem(scoped + ":previous:" + first)!).publicKey === first &&
    localStorage.getItem(key) === null, { scoped, first, key })).toBe(true);
  await page.getByPlaceholder("Enter vault passphrase").fill(passphrase);
  await page.getByRole("button", { name: "Unlock", exact: true }).click();
  await expect(page.getByText(/Doctor cryptographic vault unlocked/)).toBeVisible();
});
