// TEST ONLY. Loopback WebView2 in the genuine Tauri executable, driven from the disposable LAB-002 runner.
import { chromium } from "@playwright/test";
import { createInterface } from "node:readline";
import assert from "node:assert/strict";

const input = createInterface({input:process.stdin})[Symbol.asyncIterator]();
const receive = async () => JSON.parse((await input.next()).value);
const fixture = await receive();
assert.match(fixture.endpoint,/^http:\/\/127\.0\.0\.1:\d+$/);
const confirm = async request => {console.log(request); assert.equal(await receive(),true)};
const browser = await chromium.connectOverCDP(fixture.endpoint);
const p = browser.contexts().flatMap(c=>c.pages()).find(page=>page.url().startsWith("http://tauri.localhost/"));
assert(p);
p.setDefaultTimeout(30000);
const shown = async selector => {
  try {await p.locator(selector).first().waitFor({state:"visible"})}
  catch(e) {console.log("TEST ONLY missing control",selector); throw e}
};
const denied = async (cmd,args) => {
  const rejected=await p.evaluate(async ([name,body])=>{
    try { await window.__TAURI_INTERNALS__.invoke(name,body); return false }
    catch { return true }
  },[cmd,args]);
  assert(rejected,"Unexpected native access");
};
async function logout(){
  // Use the always-visible settings action even if the transient menu collapsed.
  await shown("#work:enabled");
  await p.locator("#settings").click();
  const exit=p.locator(".body #logout");
  await exit.waitFor({state:"visible"});
  await shown("#work:enabled");
  await exit.click();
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

  await p.locator("input[name=code]").fill(factor);
  await p.locator("#continue").click();
  await shown("[data-role]");
}
async function choose(role,group) {
  const start=Date.now();
  await p.locator('[data-role="'+role+'"]').first().click();
  await shown('[data-group="'+group+'"]');
  console.log("TEST ONLY",role,"dashboard ms",Date.now()-start);
}
const group=k=>'[data-group="'+k+'"]';
const {refs,pid,site,lab,stage}=fixture;
// Each WebView action can refresh auth and fetch several resources. Pace the
// synthetic UI on the shared edge, including both virtual printer decisions.
// Keep the deliberate duplicate scan inside its detection window.
const pace = async (ms=850) => {
  if(stage==="gateway"||stage==="intake")await new Promise(resolve=>setTimeout(resolve,ms));
};
const act=async(op,fields={},parent="",read="",rejected=false)=>{
  if(op!=="scanSample")await pace();
  console.log("TEST ONLY native",op);
  const form=p.locator(parent+" [data-op="+op+"]").first();
  for(const [key,value] of Object.entries(fields))await form.locator('[name="'+key+'"]').fill(value);
  await form.locator("button").click();
  if(rejected)await shown('[role=alert]');
  else if(read)await shown(group(read));
  else await p.getByText("Operation confirmed",{exact:true}).waitFor();
  await shown("#work:enabled");
};
const enter=async(i,role,k)=>{
  await pace(3200);
  console.log("TEST ONLY native login",role);
  await login(i,stage==="changes"||stage==="intake"?4:3);
  const scope=lab+"/"+site+"/"+role;
  const btn=p.locator('[data-role="'+role+'"]');
  await btn.first().click();
  if(await p.locator("#branch").inputValue()!==scope)await p.locator("#branch").selectOption(scope);
  await shown(group(k));
  console.log("TEST ONLY native",role);
};
try{
  await shown("input[name=email]");
  console.log("ready");
  if(stage==="intake"){
    await enter(3,"RECEPTIONIST","queue");
    const desk='[data-booking="'+refs.integrated+'"]';
    await act("checkIn",{health_id:pid},desk);
    await act("booking",{},desk,"samples");
    const barcode=await p.locator(group("samples")+" tbody td").first().innerText();
    assert.match(barcode,/^BAR-/);
    await act("collectSample",{barcode},desk);
    await act("createInvoice",{},desk);
    await act("recordPayment",{amount:"100.50"},desk);
    await act("booking",{},desk,"order");
    await p.locator(group("order")).getByText("PAID",{exact:true}).waitFor();
    await logout();
    console.log("TEST ONLY Android reservation checked in, order, collection, invoice and payment through Windows");
  }
  if(stage==="operations"){
    await enter(2,"OWNER","staff");
    for(const k of ["catalog","summary","staff"])await shown(group(k)+" tbody");
    await act("inventory",{},"","inventory");
    await p.locator("#branch").selectOption(lab+"/"+site+"/BRANCH_ADMIN");
    await shown(group("invoices")+" tbody");
    await shown("[data-op=voidInvoice] button:enabled");
    await act("voidInvoice",{reason:"TEST ONLY invalid billing",password:fixture.password});
    await p.locator(group("invoices")).getByText("VOIDED").waitFor();
    await shown(group("corrections"));
    await logout();

    await enter(3,"RECEPTIONIST","queue");
    await p.locator("input[name=pid]").fill(pid);
    await p.locator('input[name=pid]').press("Enter");
    await shown(group("card")+" tbody");
    await p.locator("#work").click();
    const desk='[data-booking="'+refs[1]+'"]';
    await act("cancelBooking",{reason:"TEST ONLY customer cancellation"},'[data-booking="'+refs[3]+'"]');
    await act("checkIn",{health_id:pid},desk);
    await act("booking",{},desk,"samples");
    const barcode=await p.locator(group("samples")+" tbody td").first().innerText();
    assert.match(barcode,/^BAR-/);
    await act("collectSample",{barcode},desk);
    await act("createInvoice",{},desk);
    await act("recordPayment",{amount:"100.50"},desk);
    await act("booking",{},desk,"order");
    await p.locator(group("order")).getByText("PAID",{exact:true}).waitFor();
    await denied("dispatch",{action:{op:"work",scope:lab+"/"+fixture.otherSite+"/RECEPTIONIST",offset:0}});
    if(!await p.locator("input[name=email]").count())await logout();

    await enter(4,"PHLEBOTOMIST","visits");
    await act("collectionAddress",{},"","address");
    await p.getByText("TEST ONLY assigned visit",{exact:true}).waitFor();
    await act("visitCollect",{health_id:pid});
    await act("visitHandoff");
    await logout();
  }
  if(stage==="gateway"){
    await enter(3,"RECEPTIONIST","queue");
    const card=JSON.stringify({pid,v:1,type:"AAROGEN_PATIENT_CARD",issuer:"MedConnect India National Network"});
    await act("card",{pid:"https://example.invalid"},"","",true);
    await act("card",{pid:card},"","card");
    await shown(group("card")+" tbody");
    await act("booking",{},refs.integrated?'[data-booking="'+refs.integrated+'"]':"","order");
    for(const [doc,action,expected] of [["LABEL","submit","VIRTUAL"],["BARCODE","cancel","CANCELLED"],["INVOICE","submit","VIRTUAL"],["RECEIPT","submit","VIRTUAL"]]){
      await pace();
      console.log("TEST ONLY print preview",doc);
      await shown("#work:enabled");
      await p.locator("[data-doc="+doc+"]:enabled").first().click();
      await shown("img.proof");
      assert(await p.locator("img.proof").evaluate(i=>i.src.startsWith("data:image/png;base64,")));
      await pace();
      await p.locator("[data-decision="+action+"]").click();
      await p.locator(group("printStatus")).getByText(expected).waitFor();
      await p.locator("img.proof").waitFor({state:"detached"});
    }
    console.log("TEST ONLY QR, virtual label, cancellation, invoice and receipt passed");
    await logout();
  }
  if(stage==="operations"||stage==="gateway"){
    await enter(5,"TECHNICIAN","bench");
    await act("qcPolicies",{},"","policies");
    await p.locator(group("policies")).getByText("ACTIVE",{exact:true}).waitFor();
    await act("receiveSample");
    await act("receiveSample",{},"","",true);
    if(stage==="gateway"){
      const barcode=await p.locator("[data-sample]").first().getAttribute("data-sample");
      await pace(2500);
      await act("scanSample",{barcode:"BAR-0000000000"},"","",true);
      await act("scanSample",{barcode},"","scanned");
      await shown(group("scanned")+" tbody");
      await act("scanSample",{barcode},"","scanned");
      await p.getByText("Duplicate scan ignored").waitFor();
      await confirm("ingest");
      await act("gateway",{},"","incoming");
      for(const [key,label] of [["machines","SIMULATED"],["mappings","APPROVED"],["holds","SAMPLE_OR_ORDER"],["incoming","STAGED"]])
        await p.locator(group(key)).getByText(label,{exact:true}).first().waitFor();
      await act("gatewayEnter");
    }
    else await act("enterResult",{serial:"TEST-ONLY-ANALYZER",observed_value:"11"});
    await act("reviewResults");
    await logout();
  } else if(stage==="changes") {
    await enter(7,"PATHOLOGIST","cases");
    await act("correctionList",{},"","changes");
    // Only scheduling metadata is visible in an unattested WebView.
    await p.locator(group("reviews")).getByText("REQUESTED",{exact:true}).waitFor();
    assert.equal(await p.locator(group("changes")+" tbody tr").count(),0);
    assert.equal(await p.locator(group("cases")+" tbody tr").count(),0);
    await act("workstationStatus",{},"","workstation");
    await p.locator(group("workstation")).getByText("BROWSER_WORKSTATION_REQUIRED").waitFor();
    assert.equal(await p.locator("[data-op=sign]").count(),0);
    await logout();
    await denied("dispatch",{action:{op:"sign"}});
    await enter(2,"BRANCH_ADMIN","corrections");
    await p.locator(group("corrections")).getByText("REQUESTED",{exact:true}).waitFor();
    await logout();
  }
  console.log("TEST ONLY native passed",stage);
} catch(e) {
  const alert=await p.locator("[role=alert]").first().textContent({timeout:500}).catch(()=>"none");
  console.log("TEST ONLY failure stage",e.name,"safe alert",alert,"line",e.stack?.match(/desktop002.mjs:\d+/)?.[0]);
  process.exitCode=1;
} finally {
  await browser.close();
  process.exit(process.exitCode||0);
}
