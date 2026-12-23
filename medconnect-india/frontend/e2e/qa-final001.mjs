// TEST ONLY. Run from release001_web.py after the loopback TLS smoke.
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const {email, password, routes, pdf} = JSON.parse(readFileSync(0,"utf8"));
const vite = "https://127.0.0.1:18443";
const next = "https://127.0.0.1:18444";
const browser = await chromium.launch({headless:true});
try {
  for (const origin of [next, vite]) {
    const context = await browser.newContext({
      ignoreHTTPSErrors:true, serviceWorkers:"block",
      viewport:origin===next ? {width:1280,height:780} : {width:375,height:772}
    });
    await context.route("**/*", route => new URL(route.request().url()).origin === origin
      ? route.continue() : route.abort());
    const page = await context.newPage();
    page.setDefaultTimeout(30000);
    let errors, assets, api;
    page.on("pageerror", () => errors++);
    page.on("response", r => {
      if (r.status() < 400) return;
      const kind = r.request().resourceType();
      if (["script","stylesheet","font","image"].includes(kind)) assets++;
      if (["fetch","xhr"].includes(kind)) api.add(r.status());
    });
    const sample = async path => {
      assert.match(path,/^\/[a-zA-Z0-9_/-]*$/);
      assert.equal(new URL(path,origin).origin,origin);
      errors = assets = 0;
      api = new Set();
      try {
        const res = await page.goto(origin+path,{waitUntil:"domcontentloaded"});
        await page.waitForLoadState("load",{timeout:12000});
        await page.waitForTimeout(350);
        const metrics = await page.evaluate(() => {
          const visible = node => node.getClientRects().length > 0;
          const controls = [...document.querySelectorAll("button,a[href],input,select,textarea")].filter(visible);
          const unnamed = controls.filter(node => !node.innerText?.trim() && !node.labels?.length &&
            !node.getAttribute("aria-label") && !node.getAttribute("aria-labelledby") &&
            !node.title && !node.querySelector("img[alt]")).length;
          return {content:!!document.body.innerText.trim(), controls:controls.length, unnamed,
            overflow:document.documentElement.scrollWidth>innerWidth+1,
            login:!!document.querySelector('input[type=password]'),
            alert:[...document.querySelectorAll('[role=alert]')].some(n=>visible(n)&&n.innerText.trim())};
        });
        const result = {app:origin===next?"Next":"Vite", path, status:res.status(), ...metrics,
          redirect:new URL(page.url()).pathname!==path, errors,assets,apiErrors:[...api].sort()};
        console.log("QAF_ROUTE "+JSON.stringify(result));
      } catch {
        console.log("QAF_ROUTE "+JSON.stringify({app:origin===next?"Next":"Vite",path,incomplete:true}));
      }
    };
    if (origin===next) {
      for (const path of routes) await sample(path);
      await page.goto(next+"/register");
      for (const label of [/Full Name/i, /Email Address/i, /Password \(min 8 chars\)/i]) {
        const field = page.getByLabel(label);
        await field.waitFor();
        await field.evaluate(n => n.labels[0].click());
        assert.ok(await field.evaluate(n => document.activeElement===n));
      }
      await page.getByRole("button",{name:"Mobile OTP Verification"}).click();
      for (const label of ["Portal email","Portal password"]) {
        await page.getByLabel(label,{exact:true}).waitFor();
      }
      console.log("QAF_LABELS registration labels, focus and OTP mode passed");
    } else {
      for(const path of ["/","/register","/login"]) await sample(path);
      const reads = ["/patients/me/profile","/patients/me/test-orders","/consent/me","/consent/me/history","/laboratories"];
      const checkReads = async status => {
        for (const path of reads) {
          const response = await context.request.get(vite+"/api/v1"+path, {maxRedirects:0});
          assert.equal(response.status(),status,path+" expected HTTP "+status+", got "+response.status());
          assert.match(response.headers()["cache-control"],/no-store/i);
          await response.dispose();
        }
      };
      await checkReads(401);
      await page.locator("#login-email").fill(email);
      await page.locator("#login-password").fill(password);
      await page.getByRole("button",{name:"Sign In",exact:true}).click();
      await page.waitForURL(vite+"/patient");
      await checkReads(200);
      const open = page.getByRole("button",{name:"Open navigation menu"});
      await open.click();
      const menu = page.getByRole("dialog",{name:"Patient Portal navigation"});
      await menu.waitFor();
      const close = menu.getByRole("button",{name:"Close navigation menu"});
      assert.ok(await close.evaluate(n=>document.activeElement===n));
      await page.keyboard.press("Shift+Tab");
      assert.ok(await menu.getByRole("link").last().evaluate(n=>document.activeElement===n));
      await page.keyboard.press("Escape");
      assert.ok(await open.evaluate(n=>document.activeElement===n));
      await open.click();
      const paths = await menu.getByRole("link").evaluateAll(links=>links.map(a=>a.pathname).filter(p=>p.startsWith("/patient")));
      assert.equal(new Set(paths).size,11);
      await menu.getByRole("link",{name:"Billing",exact:true}).click();
      await page.waitForURL(vite+"/patient/billing");
      await page.goBack();
      await page.waitForURL(vite+"/patient");
      for (const path of paths) {
        const timeline = path==="/patient/timeline" && page.waitForResponse(r=>
          new URL(r.url()).pathname.startsWith("/phr/patients/") && new URL(r.url()).pathname.endsWith("/timeline"));
        await sample(path);
        assert.deepEqual([...api],[],path+" encountered an API error");
        if (timeline) {
          const response=await timeline;
          assert.equal(response.status(),200);
          const body=await response.json();
          assert.equal(new URL(response.url()).pathname,"/phr/patients/"+body.patient_id+"/timeline");
          assert.ok(Array.isArray(body.items));
          console.log("QAF_PHR current patient identity and timeline response checked");
        }
      }
      assert.ok(paths.includes("/patient/timeline") && paths.includes("/patient/documents"));
      await page.goto(vite+"/patient/documents");
      await page.getByText("No medical documents uploaded").waitFor();
      const fixture=Buffer.from(pdf, "base64");
      await page.locator("#doc-file").setInputFiles({
        name:"test-only.pdf", mimeType:"application/pdf", buffer:fixture
      });
      const [receipt]=await Promise.all([
        page.waitForResponse(r=>r.url().endsWith("/documents/upload")),
        page.getByRole("button",{name:"Upload Document"}).click(),
      ]);
      assert.equal(receipt.status(),201,"TEST ONLY upload");
      const record=await receipt.json();
      assert.equal(record.verification_status,"UNVERIFIED");
      const view=page.getByRole("button",{name:"View Previous Lab Report"});
      await view.waitFor();
      await page.reload();
      await view.waitFor();
      assert.equal(await view.count(),1);
      const [download]=await Promise.all([
        page.waitForResponse(r=>r.url().endsWith("/documents/"+record.document_id+"/download")),
        view.click(),
      ]);
      assert.equal(download.status(),200,"TEST ONLY authorized retrieval");
      assert.ok(!new URL(download.url()).search);
      assert.ok(await download.request().headerValue("x-document-token"));
      assert.match(download.headers()["cache-control"],/no-store/i);
      assert.ok((await download.body()).equals(fixture),"PDF byte integrity");
      const viewer=page.getByRole("dialog",{name:/Secure Document Viewer/});
      await viewer.locator('iframe[src^="blob:"]').waitFor();
      await viewer.getByRole("button",{name:"Close document viewer"}).click();
      await viewer.waitFor({state:"detached"});
      const denied=await context.request.get(download.url(),{maxRedirects:0});
      assert.equal(denied.status(),403,"missing grant");
      await denied.dispose();
      console.log("QAF_VAULT synthetic upload, refresh, authorized PDF byte match, close and missing grant denial passed");
      for(const path of ["/patient/obsolete","/admin","/lab","/doctor"]) {
        await page.goto(vite+path);
        await page.waitForURL(vite+"/patient");
        // A redirect can finish before the protected route's module is ready.
        await open.waitFor();
      }
      await context.setOffline(true);
      await open.click();
      await menu.getByRole("link",{name:"Lab Reports",exact:true}).click();
      await page.waitForURL(vite+"/patient/reports");
      await page.getByText(/failed|error|unable|network|connect|offline/i).first().waitFor({timeout:12000});
      await context.setOffline(false);
      await page.reload();
      await open.waitFor();
      await page.getByRole("button",{name:/Sign Out/}).click();
      await page.waitForURL(vite+"/login");
      assert.equal((await context.request.get(vite+"/api/v1/auth/me")).status(),401);
      await checkReads(401);
      console.log("QAF_MENU mobile focus, billing, back, patient isolation, offline error, reload and logout passed");
    }
    await context.close();
  }
} finally { await browser.close(); }
