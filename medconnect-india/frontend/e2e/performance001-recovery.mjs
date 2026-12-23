// TEST ONLY. The disposable TLS harness supplies an isolated patient over stdin.
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const actor = JSON.parse(readFileSync(0, "utf8"));
const origin = "https://127.0.0.1:18443";
const browser = await chromium.launch({ headless: true });
try {
  const ctx = await browser.newContext({ ignoreHTTPSErrors: true, serviceWorkers: "block" });
  const page = await ctx.newPage();
  let interrupted = 0;
  let otherPortal = 0;
  await ctx.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    if (/\/assets\/(Admin|Doctor|Lab)Portal-.*\.js$/.test(url.pathname)) otherPortal++;
    if (/\/assets\/PatientPortal-.*\.js$/.test(url.pathname) && !interrupted) {
      interrupted++;
      return route.abort("connectionfailed");
    }
    return route.continue();
  });
  await page.goto(origin+"/patient");
  await page.waitForURL(origin+"/login");
  assert.equal(interrupted, 0);
  await page.locator("#login-email").fill(actor.email);
  await page.locator("#login-password").fill(actor.password);
  await page.getByRole("button", {name:"Sign In", exact:true}).click();
  const retry = page.getByRole("alert").getByRole("button", {name:"Reload Page"});
  await retry.waitFor();
  assert.equal(interrupted, 1);
  const exit = page.getByRole("button", {name:/Sign Out/}).first();
  assert.equal(await exit.count(), 0);
  await retry.click();
  await exit.waitFor();
  assert.equal(otherPortal, 0);
  assert.equal((await ctx.request.get(origin+"/api/v1/admin/overview")).status(), 403);
  await exit.click();
  await page.waitForURL(origin+"/login");
  assert.equal((await ctx.request.get(origin+"/api/v1/auth/me")).status(), 401);
  console.log("TEST ONLY protected lazy module interruption, retry, role gate and logout passed");
} finally {
  await browser.close();
}
