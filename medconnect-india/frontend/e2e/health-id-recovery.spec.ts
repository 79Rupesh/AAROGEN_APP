import { expect, test } from "@playwright/test";
import { randomInt } from "node:crypto";
import { readFile, unlink } from "node:fs/promises";
import { join } from "node:path";

test("shared-phone recovery consumes each delivered code once and returns the selected card", async ({ page, request }) => {
  const outbox = process.env.E2E_SMS_OUTBOX;
  test.skip(!outbox, "Start the test API with the local SMS mailbox to run this scenario");
  const health = await request.get("/api/v1/health");
  expect(await health.json()).toMatchObject({ environment: "testing", database_connected: true });

  const phone = "+9198" + randomInt(100_000_000).toString().padStart(8, "0");
  const name = "Recovery Test Member";
  async function delivered(purpose: string) {
    const file = join(outbox!, phone.slice(1) + "-" + purpose);
    await expect.poll(async () => readFile(file, "ascii").catch(() => "")).toMatch(/^[0-9]{6}$/);
    const code = await readFile(file, "ascii");
    await unlink(file);
    return code;
  }

  const cards: string[] = [];
  for (const year of [1965, 1992]) {
    const send = await request.post("/api/v1/patients/otp/request", { data: { phone_number: phone, purpose: "REGISTRATION" } });
    expect(send.ok()).toBe(true);
    const card = await request.post("/api/v1/patients/register", { data: {
      phone_number: phone, otp_code: await delivered("REGISTRATION"), full_name: name, birth_year: year,
    } });
    expect(card.status()).toBe(201);
    cards.push((await card.json()).permanent_patient_id);
  }
  expect(cards[0]).not.toBe(cards[1]);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/patient/recover");
  await page.getByLabel("Registered mobile number").fill(phone);
  await page.getByRole("button", { name: "Send Verification Code" }).click();
  await page.getByLabel("Verification code", { exact: true }).fill(await delivered("ID_RECOVERY"));
  await page.getByLabel("Registered legal full name").fill(name);
  await page.getByRole("button", { name: "Recover Health ID" }).click();
  await expect(page.getByRole("status")).toContainText("birth year");
  await expect(page.getByLabel("Verification code", { exact: true })).toHaveValue("");
  await page.getByRole("button", { name: "Request fresh code" }).click();
  await page.getByLabel("Verification code", { exact: true }).fill(await delivered("ID_RECOVERY"));
  await page.getByLabel("Birth year", { exact: true }).fill("1992");
  await page.getByRole("button", { name: "Recover Health ID" }).click();
  await expect(page.locator("code")).toHaveText(cards[1]);
});
