// TEST ONLY. Browser component checks with a simulated IPC boundary.
// Native acceptance is separate in desktop001.mjs.
import assert from "node:assert/strict";
import {chromium} from "@playwright/test";
import {readFile} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";
const dist=fileURLToPath(new URL("../../apps/desktop/dist/",import.meta.url));
const browser=await chromium.launch({headless:true});
try {
  const page=await browser.newPage({viewport:{width:1190,height:790}});
  const errors=[];
  page.on("pageerror",error=>errors.push(error.name));
  page.setDefaultTimeout(8000);
  await page.route("**/*",async route=>{
    const url=new URL(route.request().url());
    if(url.origin!=="http://tauri.localhost")return route.abort();
    const name=url.pathname==="/"?"/index.html":url.pathname;
    if(!/^\/(index\.html|assets\/[\w.-]+)$/.test(name)) return route.abort();
    return route.fulfill({path:path.join(dist,name)});
  });
  await page.addInitScript(()=>{
    window.__TAURI_INTERNALS__={invoke:async (cmd,body)=>{
      if(cmd==="lock")return;
      if(cmd!=="dispatch") throw "denied";
      switch(body.action.op){
        case "login":return {challenge:true};
        case "verify":return {name:"TEST ONLY",email:"staff@example.invalid",expires:Date.now()/1000+600,
          options:[{scope:"test",branch:"TEST ONLY",role:"RECEPTIONIST",verified:true,name:"Fixture",status:"ACTIVE"}],
          prefs:{language:"en",booking:true}};
        case "work":return {queue:[{id:"hidden",reference:"TEST ONLY",status:"CONFIRMED"}],unread:1};
        case "inbox":throw "offline";
        default:throw "denied";
      }
    }};
  });
  await page.goto("http://tauri.localhost/");
  await page.locator("[name=email]").waitFor();
  assert(await page.locator("img").evaluate(i=>i.naturalWidth>0));
  await page.getByText("हिन्दी",{exact:true}).click();
  await page.getByText("स्टाफ ईमेल").waitFor();
  await page.fill("[name=email]","staff@example.invalid");
  await page.fill("[name=password]","TEST ONLY");
  await page.click("#continue");
  await page.fill("[name=code]","000000");
  await page.click("#continue");
  await page.click("[data-role=RECEPTIONIST]");
  await page.locator("[data-group=queue] tbody").waitFor();
  for(const width of [1190,720]){
    await page.setViewportSize({width,height:600});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
  }
  await page.click("#inbox");
  await page.locator("[name=email]").waitFor();
  assert.equal(await page.locator("[data-group]").count(),0);
  assert((await page.locator("[role=alert]").textContent()).includes("Offline"));
  assert.deepEqual(errors,[]);
  console.log("TEST ONLY simulated IPC UI passed, English/Hindi, challenge, worklist, window widths, offline cleanup");
}finally{await browser.close()}
