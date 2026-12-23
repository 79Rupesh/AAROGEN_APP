// TEST ONLY. No login material, browser profile, HAR or traces.
import { chromium } from "@playwright/test";
import assert from "node:assert/strict";

const browser = await chromium.launch({ headless: true });
const metrics = {};
try {
  for (const [name, port] of [["vite", 18443], ["next", 18444]]) {
    const origin = "https://127.0.0.1:" + port;
    metrics[name] = [];
    for (let trial = 0; trial < 7; trial++) {
      // The harness independently checks the temporary TLS chain and response headers.
      const ctx = await browser.newContext({ignoreHTTPSErrors:true, serviceWorkers:"block"});
      try {
        await ctx.route("**/*", r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
        const page = await ctx.newPage();
        let errors = 0;
        page.on("pageerror", () => errors++);
        page.on("response", r => {
          if (r.status() >= 400 && ["stylesheet", "script", "font", "image"].includes(r.request().resourceType())) errors++;
        });
        await page.addInitScript(() => {
          const m = window.bench = {lcpMs:0, maxShiftWindow:0, maxInteractionMs:0, events:0};
          const observe = (type, fn) => new PerformanceObserver(list => list.getEntries().forEach(fn))
            .observe({type, buffered:true, durationThreshold:16});
          observe("largest-contentful-paint", e => { m.lcpMs = e.startTime; });
          let first = 0, last = 0, total = 0;
          observe("layout-shift", e => {
            if (e.hadRecentInput) return;
            if (e.startTime - last >= 1000 || e.startTime - first >= 5000) {
              first = e.startTime; total = 0;
            }
            last = e.startTime;
            total += e.value;
            m.maxShiftWindow = Math.max(m.maxShiftWindow, total);
          });
          observe("event", e => {
            if (e.interactionId) {
              m.events++;
              m.maxInteractionMs = Math.max(m.maxInteractionMs, e.duration);
            }
          });
        });
        const response = await page.goto(origin + "/login");
        assert.equal(response.status(), 200);
        assert.ok(response.headers()["content-security-policy"]);
        await page.locator('input[type="password"]').first().waitFor();
        await page.waitForFunction(() => window.bench.lcpMs > 0);
        await page.waitForTimeout(500);
        const row = await page.evaluate(() => {
          const nav = performance.getEntriesByType("navigation")[0];
          const resources = performance.getEntriesByType("resource");
          const js = resources.filter(x => new URL(x.name).pathname.endsWith(".js"));
          return {...window.bench, ttfbMs:nav.responseStart, loadMs:nav.loadEventEnd,
            resources:resources.length, scripts:js.length,
            jsTransferBytes:js.reduce((sum,e) => sum+e.transferSize,0),
            jsDecodedBytes:js.reduce((sum,e) => sum+e.decodedBodySize,0),
            fcpMs:performance.getEntriesByName("first-contentful-paint")[0].startTime};
        });
        const tick = performance.now();
        await page.locator('a[href="/register"]').first().click();
        await page.waitForURL(origin+"/register");
        await page.locator("form input").first().waitFor();
        row.registerMs = performance.now()-tick;
        await page.waitForTimeout(300);
        const timings = await page.evaluate(() => window.bench);
        if (timings.events) row.eventProxyMs = timings.maxInteractionMs;
        assert.equal(errors, 0);
        metrics[name].push(row);
      } finally { await ctx.close(); }
    }
  }
  console.log(JSON.stringify(metrics));
} finally { await browser.close(); }
