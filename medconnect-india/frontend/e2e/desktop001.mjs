// TEST ONLY. Loopback WebView2 in the genuine Tauri executable, driven from the disposable LAB-002 runner.
import { chromium } from "@playwright/test";
import { createInterface } from "node:readline";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const input = createInterface({input:process.stdin})[Symbol.asyncIterator]();
const receive = async () => JSON.parse((await input.next()).value);
const fixture = await receive();
assert.match(fixture.endpoint,/^http:\/\/127\.0\.0\.1:\d+$/);
const confirm = async request => {console.log(request); assert.equal(await receive(),true)};
const browser = await chromium.connectOverCDP(fixture.endpoint);
const p = browser.contexts().flatMap(c=>c.pages()).find(page=>page.url().startsWith("http://tauri.localhost/"));
assert(p);
p.setDefaultTimeout(30000);
const shown = async selector => p.locator(selector).first().waitFor({state:"visible"});
const denied = async (cmd,args) => {
  const rejected=await p.evaluate(async ([name,body])=>{
    try { await window.__TAURI_INTERNALS__.invoke(name,body); return false }
    catch { return true }
  },[cmd,args]);
  assert(rejected,"Unexpected native access");
};
async function logout(){
  await p.locator("details summary").click();
  await p.locator("details #logout").click();
  await shown("input[name=email]");
  await shown("#continue:enabled");
  assert.equal(await p.locator("[data-group]").count(),0);
  assert.equal(await p.locator("[role=alert]").count(),0);
  await denied("dispatch",{action:{op:"current"}});
}
async function login(index,code=0){
  const user=fixture.users[index];
  await p.locator("input[name=email]").fill(user.email);
  await p.locator("input[name=password]").fill(fixture.password);
  await p.locator("#continue").click();
  await shown("input[name=code]");
  assert.equal(await p.locator("[data-role]").count(),0);
  let factor=user.codes[code];
  if(index===4){
    console.log("factor");
    factor=await receive();
    assert(/^\d{6}$/.test(factor));
  }
  await p.locator("input[name=code]").fill(factor);
  await p.locator("#continue").click();
  await shown("[data-role]");
  if(index===4)console.log("TEST ONLY authenticator TOTP accepted");
}
async function choose(role,group) {
  const start=Date.now();
  await p.locator('[data-role="'+role+'"]').first().click();
  await shown('[data-group="'+group+'"]');
  console.log("TEST ONLY",role,"dashboard ms",Date.now()-start);
}
try{
  await shown("input[name=email]");
  const {version}=JSON.parse(readFileSync(new URL("../../apps/desktop/package.json",import.meta.url),"utf8"));
  assert.equal(await p.locator("main.entry .badge").innerText(),"TEST ONLY · "+version);
  const signIn = p.locator("main.entry .login input[type=email][name=email]");
  assert(await signIn.isVisible());
  console.log("TEST ONLY installed version badge",version);
  console.log("ready");
  assert(await p.locator("img[alt=AAROGEN]").evaluate(img=>img.complete&&img.naturalWidth>0));
  await denied("plugin:fs|read_file",{path:"fixture"});
  await denied("dispatch",{action:{op:"sign"}});
  await denied("dispatch",{action:{op:"work",scope:"x",offset:0,url:"https://example.invalid"}});
  await p.evaluate(()=>{location.assign("https://navigation-test.invalid/")});
  await p.waitForTimeout(500);
  assert(p.url().startsWith("http://tauri.localhost/"));
  console.log("TEST ONLY logo, forbidden IPC and external navigation checked");
  await login(3);
  await choose("RECEPTIONIST","queue");
  assert.equal(await p.locator('[data-group=queue] tbody tr').count(),1);
  await p.locator('[data-group=queue] tbody button').click();
  await shown('[data-group=order]');
  const begin=Date.now();
  await p.locator("#inbox").click();
  await shown("[data-group=items] tbody");
  console.log("TEST ONLY inbox ms",Date.now()-begin);
  console.log("memory");
  await p.locator("[data-group=items] tbody button").first().click();
  await shown("[data-group=items] tbody");
  await p.locator("[data-group=items] tbody tr").first().locator("button").last().click();
  await shown("[data-group=queue]");
  await p.locator("#settings").click();
  await p.locator("#renew").click();
  await shown("#renew:enabled");
  await shown("p[role=status]");
  if (fixture.checkIdle) {
    // Use real wall time. The app continues to make its own scope checks.
    const observation = await p.evaluateHandle(() => {
      const state = { input:0, start:Date.now(), ticks:0 };
      const count = () => state.input++;
      const interval = setInterval(() => state.ticks++,1000);
      window.addEventListener("keydown", count);
      window.addEventListener("pointerdown", count);
      return {
        measure:()=>[Date.now()-state.start,state.ticks,state.input,document.visibilityState,
          !!document.querySelector("main.shell"),!!document.querySelector("main.entry")],
        stop:()=>{
          clearInterval(interval);
          window.removeEventListener("keydown",count);
          window.removeEventListener("pointerdown",count);
        }
      };
    });
    const idleStarted = performance.now();
    console.log("TEST ONLY idle observation started");
    let nextProbe=30000;
    while (performance.now()-idleStarted < 330000 && !(await signIn.isVisible())) {
      const since=performance.now()-idleStarted;
      if(since>=nextProbe){
        const sample=await observation.evaluate(probe=>probe.measure());
        console.log("TEST ONLY idle elapsed ms, ticks, inputs, visibility, shell, entry", ...sample);
        console.log("idleState");
        console.log("TEST ONLY idle server revoked", await receive());
        nextProbe+=30000;
      }
      await new Promise(resolve=>setTimeout(resolve, since<290000 ? 5000 : 500));
    }
    const sample=await observation.evaluate(probe=>probe.measure());
    await observation.evaluate(probe=>probe.stop());
    await observation.dispose();
    assert.equal(sample[2],0);
    assert(await signIn.isVisible());
    const elapsed = Math.round(performance.now() - idleStarted);
    console.log("TEST ONLY idle returned to sign-in ms",elapsed);
    assert(elapsed >= 295000 && elapsed <= 330000);
    await shown("#continue:enabled");
    assert.equal(await p.locator("[data-group],[data-role],#inbox").count(),0);
    assert.equal(await p.locator("input[name=password]").inputValue(),"");
    await denied("dispatch",{action:{op:"current"}});
  } else {
    await logout();
  }
  await confirm("logout");
  console.log("TEST ONLY booking, inbox navigation, refresh rotation and logout");
  for(const [index,role,group] of [[2,"OWNER","staff"],[4,"PHLEBOTOMIST","visits"],[7,"PATHOLOGIST","cases"],[5,"TECHNICIAN","bench"]]){
    await login(index);
    await choose(role,group);
    if(index===2){
      const admin=await p.locator('#branch option').evaluateAll(options=>options.find(o=>o.value.endsWith("/BRANCH_ADMIN"))?.value);
      assert(admin);
      await p.locator("#branch").selectOption(admin);
      await shown("[data-group=invoices]");
      console.log("TEST ONLY BRANCH_ADMIN authorized");
    }
    if(index===5){
      await confirm("suspend");
      await p.locator("#inbox").click();
      await shown("input[name=email]");
    }else await logout();
  }
  console.log("TEST ONLY account switch and suspension");
  const {lab,site,otherSite,otherLab}=fixture;
  for(const [index,key] of [[1,lab+"/"+otherSite],[2,otherLab+"/"+site]]){
    await login(3,index);
    await denied("dispatch",{action:{op:"work",scope:key+"/RECEPTIONIST",offset:0}});
    await p.locator("[data-role]").first().click();
    await shown("input[name=email]");
  }
  console.log("TEST ONLY unauthorized branch and laboratory rejected");
  await login(3,3);
  await choose("RECEPTIONIST","queue");
  await confirm("revoke");
  await p.locator("#inbox").click();
  await shown("input[name=email]");
  await login(3,4);
  await choose("RECEPTIONIST","queue");
  await confirm("offline");
  await p.locator("#inbox").click();
  await shown("input[name=email]");
  await shown("[role=alert]");
  assert.equal(await p.locator("[data-group]").count(),0);
  console.log("TEST ONLY revocation, offline and privacy checks passed");
} catch(e) {
  const alert=await p.locator("[role=alert]").first().textContent({timeout:500}).catch(()=>"none");
  console.log("TEST ONLY failure stage",e.name,"safe alert",alert,"line",e.stack?.match(/desktop001.mjs:\d+/)?.[0]);
  process.exitCode=1;
} finally {
  await browser.close();
  process.exit(process.exitCode||0);
}
