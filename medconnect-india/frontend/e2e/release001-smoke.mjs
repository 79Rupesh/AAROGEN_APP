// Disposable local TLS only. Login material stays in the process pipe.
import {chromium} from "@playwright/test";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
const actor=JSON.parse(readFileSync(0,"utf8"));
const vite="https://127.0.0.1:18443";
const next="https://127.0.0.1:18444";
const browser=await chromium.launch({headless:true});
try {
  // The Python harness validates the ephemeral root separately before browser launch.
  const ctx=await browser.newContext({ignoreHTTPSErrors:true,serviceWorkers:"block"});
  const failures=[];
  await ctx.route("**/*",route=>{
    const url=new URL(route.request().url());
    return [vite,next].includes(url.origin)?route.continue():route.abort();
  });
  const page=await ctx.newPage();
  page.setDefaultTimeout(45000);
  page.on("response",r=>{
    if(r.status()>=400 && ["script","stylesheet","image","font"].includes(r.request().resourceType()))
      failures.push(r.status());
  });
  page.on("pageerror",()=>failures.push("pageerror"));
  const check=async url=>{
    const response=await page.goto(url,{waitUntil:"domcontentloaded"});
    assert.equal(response.status(),200);
    assert.ok(response.headers()["content-security-policy"]);
  };
  await check(next+"/");
  await page.locator("body").waitFor();
  await check(next+"/privacy");
  assert.equal((await page.goto(next+"/release001-missing-page")).status(),404);
  await check(vite+"/patient");
  await page.waitForURL(vite+"/login");
  await page.locator("#login-email").fill(actor.email);
  await page.locator("#login-password").fill(actor.password);
  await page.getByRole("button",{name:"Sign In",exact:true}).click();
  await page.waitForURL(vite+"/patient");
  const signout=page.getByRole("button",{name:/Sign Out/i}).first();
  await signout.waitFor();
  await page.reload();
  await signout.waitFor();
  assert.equal((await ctx.request.get(vite+"/api/v1/admin/overview")).status(),403);
  await signout.click();
  await page.waitForURL(vite+"/login");
  assert.equal((await ctx.request.get(vite+"/api/v1/auth/me")).status(),401);
  await check(vite+"/admin");
  await page.waitForURL(vite+"/login");
  assert.deepEqual(failures,[]);
  console.log("TEST ONLY packaged Next, Vite, CSP, assets, 404, login, reload, forbidden admin, logout and stale session passed");
} finally {await browser.close();}
