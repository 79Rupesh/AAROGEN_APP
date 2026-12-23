// TEST ONLY. Per-context cache reuse, without request routing which disables Chromium caching.
import {chromium} from "@playwright/test";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";

const login=JSON.parse(readFileSync(0,"utf8"));
const browser=await chromium.launch({headless:true,proxy:{server:"http://127.0.0.1:1",bypass:"127.0.0.1"}});
const measurements={};
try {
  for (const [name,port] of [["vite",18443],["next",18444]]) {
    const origin="https://127.0.0.1:"+port;
    for(let i=0;i<4;i++) {
      const ctx=await browser.newContext({ignoreHTTPSErrors:true,serviceWorkers:"block"});
      try {
        const page=await ctx.newPage();
        let errors=0;
        page.on("pageerror",()=>errors++);
        page.on("request",r=>{
          const url=new URL(r.url());
          if(url.protocol.startsWith("http") && url.origin!==origin) errors++;
        });
        await page.addInitScript(()=>{
          window.metrics={lcpMs:0,shiftSum:0};
          new PerformanceObserver(list=>{for (const entry of list.getEntries()) window.metrics.lcpMs=entry.startTime})
            .observe({type:"largest-contentful-paint",buffered:true});
          new PerformanceObserver(list=>{for (const entry of list.getEntries()) if(!entry.hadRecentInput) window.metrics.shiftSum+=entry.value})
            .observe({type:"layout-shift",buffered:true});
        });
        async function sample(key,route,locator) {
          const tick=performance.now();
          const response=await page.goto(origin+route);
          assert.equal(response.status(),200);
          assert.ok(response.headers()["content-security-policy"]);
          await locator.waitFor();
          const visible=performance.now()-tick;
          await page.waitForFunction(()=>window.metrics.lcpMs>0);
          await page.waitForTimeout(400);
          const data=await page.evaluate(()=>{
            const list=performance.getEntriesByType("resource");
            const js=list.filter(x=>new URL(x.name).pathname.endsWith(".js"));
            return {...window.metrics,resources:list.length,
              scripts:js.length,transferBytes:js.reduce((s,e)=>s+e.transferSize,0),
              decodedBytes:js.reduce((s,e)=>s+e.decodedBodySize,0),
              zeroTransfer:js.filter(e=>e.transferSize===0).length,
              portals:js.filter(e=>/\/(Admin|Lab|Doctor|Patient)Portal-/.test(e.name)).length};
          });
          if(route==="/login") assert.equal(data.portals,0);
          data.visibleMs=visible;
          (measurements[name+key]??=[]).push(data);
        }
        const input=page.locator('input[type="password"]').first();
        await sample("LoginCold","/login",input);
        await sample("LoginRepeat","/login",input);
        if(name==="vite"){
          await page.locator("#login-email").fill(login.email);
          await page.locator("#login-password").fill(login.password);
          const start=performance.now();
          await page.getByRole("button",{name:"Sign In",exact:true}).click();
          const exit=page.getByRole("button",{name:/Sign Out/}).first();
          await exit.waitFor();
          (measurements.loginToDashboard??=[]).push({visibleMs:performance.now()-start});
          await sample("DashboardRepeat","/patient",exit);
          assert.equal(measurements.viteDashboardRepeat.at(-1).portals,1);
          assert.equal((await ctx.request.get(origin+"/api/v1/admin/overview")).status(),403);
          await exit.click();
          await page.waitForURL(origin+"/login");
          assert.equal((await ctx.request.get(origin+"/api/v1/auth/me")).status(),401);
        }
        assert.equal(errors,0);
      } finally {await ctx.close();}
    }
  }
  process.stdout.write(JSON.stringify(measurements));
} finally {await browser.close();}
