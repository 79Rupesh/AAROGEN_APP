// Run through backend-nest/test/run_parity.py --lab002 against the disposable booking service.
import { createHmac } from "node:crypto";
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const env = process.env;
async function nativeStage(stage){
  const marker=env.AAROGEN_DESKTOP_EXCHANGE+"/"+stage;
  writeFileSync(marker,"TEST ONLY",{flag:"wx"});
  const deadline=Date.now()+420000;
  while(!existsSync(marker+".done")){
    if(Date.now()>=deadline)throw new Error("Desktop handshake timeout");
    await new Promise(resolve=>setTimeout(resolve,250));
  }
}
const factors=JSON.parse(readFileSync(0, "utf8"));
if (!env.LAB002_WEB?.startsWith("http://127.0.0.1:")) throw new Error("Disposable loopback frontend required");
const browser = await chromium.launch({headless:true});
let nextRoleLogin = 0;
async function signIn(email) {
  // All of these isolated browser contexts share the same loopback quota.
  // Pace new actors before login. Never replay an MFA proof or a mutation.
  if (env.AAROGEN_DESKTOP_EXCHANGE) {
    const remaining = nextRoleLogin - Date.now();
    if (remaining > 0) await new Promise(resolve => setTimeout(resolve, remaining));
    nextRoleLogin = Date.now() + 5000;
  }
  const ctx = await browser.newContext({baseURL:env.LAB002_WEB});
  const page = await ctx.newPage();
  // A 200 HTML shell does not prove that the Vite dependency graph is ready.
  const started=Date.now();
  const nav=await page.goto("/login",{waitUntil:"domcontentloaded"});
  assert.equal(nav.status(),200);
  const dom=Date.now()-started;
  await page.locator("#login-email").waitFor({state:"visible"});
  console.log("TEST ONLY login DOM ms",dom,"interactive ms",Date.now()-started);
  await page.locator("#login-email").fill(email);
  await page.locator("#login-password").fill(env.LAB002_PASSWORD);
  await page.getByRole("button",{name:"Sign In",exact:true}).click();
  await page.waitForURL(url=>["/patient","/lab","/doctor"].includes(url.pathname));
  if (Object.hasOwn(factors,email)) {
    await mutate(page,"/auth/mfa/verify",{code:factors[email]});
    await page.reload();
  }
  return page;
}
async function mutate(page,path,data,expected=200,method="POST") {
  const csrf=(await page.context().cookies()).find(c=>c.name==="csrf_token");
  const response=await page.request.fetch("/api/v1"+path,{method,data,headers:{"X-CSRF-Token":csrf.value}});
  assert.equal(response.status(),expected,"Unexpected mutation status");
  return response.json();
}
async function action(page,name,suffix,status=200){
  // On a shared emulator host the workstation can be paged out during the native flow.
  const response=page.waitForResponse(r=>r.url().endsWith(suffix)&&r.request().method()==="POST",
    {timeout: name==="Sign and publish amendment" ? 90000 : 30000});
  await page.getByRole("button",{name,exact:true}).click();
  const r=await response;assert.equal(r.status(),status,suffix+" "+(r.ok()?"":await r.text()));return r.json();
}
try {
  const patient = await signIn(env.LAB002_PATIENT);
  const card = await patient.request.get("/api/v1/patients/card");
  assert.equal(card.status(),200);
  const id=(await card.json()).permanent_patient_id;
  assert.match(id,/^\d{14}$/);
  let booking, reception, order;
  if(env.BIFIX_BOOKING) {
    booking = JSON.parse(env.BIFIX_BOOKING);
    if(env.NATIVE_APPROVER) {
      const approver = await signIn(env.NATIVE_APPROVER);
      await approver.goto("/lab/finance");
      await approver.locator("#lab-decision-note").fill("TEST ONLY independent verified refund");
      const approved = approver.waitForResponse(r => r.url().includes("/approve?") && r.request().method()==="POST");
      await approver.getByRole("button",{name:"Approve & Complete",exact:true}).click();
      assert.equal((await approved).status(),200);
      await approver.getByText("COMPLETED",{exact:true}).first().waitFor();
      await approver.context().close();
      const bills = await patient.context().newPage();
      const began=Date.now();
      await bills.goto("/patient/billing");
      await bills.getByRole("button",{name:"View Receipt",exact:true}).click();
      await bills.getByText("₹90.50",{exact:true}).first().waitFor();
      await bills.getByText("COMPLETED",{exact:true}).first().waitFor();
      console.log("TEST ONLY independent refund, Chromium receipt and history ms",Date.now()-began);
      await bills.close();
    }
    reception = await signIn(env.LAB002_RECEPTION);
    const mine = await (await patient.request.get("/api/v1/lab-booking/me")).json();
    const target = mine.find(row=>row.id===booking.id);
    assert.equal(target.reference,booking.reference);
    assert.equal(target.order_id,booking.order_id);
    order=target.order_id;
    assert.ok(order);
    console.log("TEST ONLY Android booking and Windows order confirmed by Patient web history");
  } else {
    await patient.goto("/patient/booking");
    await patient.getByLabel("Search laboratories, places or tests").fill(env.LAB002_TAG);
    await patient.getByRole("button",{name:"Search",exact:true}).click();
    await patient.getByLabel("Laboratory and branch").selectOption(env.LAB002_SITE);
    await patient.getByLabel("Appointment date",{exact:true}).fill(env.LAB002_DAY);
    await patient.getByRole("checkbox",{name:/Assay CBC/}).check();
    await patient.getByLabel("Available time").selectOption({index:1});
    const saved=patient.waitForResponse(r=>r.url().endsWith("/bookings") && r.request().method()==="POST");
    await patient.getByRole("button",{name:"Confirm appointment"}).click();
    const confirmation=await saved; assert.equal(confirmation.status(),200);
    booking=await confirmation.json();
    await patient.getByText("Booking confirmed · "+booking.reference,{exact:true}).waitFor();
    reception=await signIn(env.LAB002_RECEPTION);
    await reception.goto("/lab/intake");
    await reception.getByLabel("Booking reference",{exact:true}).fill(booking.reference);
    await reception.getByRole("button",{name:"Search bookings"}).click();
    await reception.getByText(booking.reference,{exact:true}).waitFor();
    await reception.getByLabel("Patient Health ID").fill(id);
    const checked=reception.waitForResponse(r=>r.url().endsWith("/check-in"));
    await reception.getByRole("button",{name:"Check in patient"}).click();
    const check=await checked; assert.equal(check.status(),200); assert.ok((await check.json()).order_id);
    await reception.getByRole("button",{name:"Collect sample"}).click();
    await reception.getByText(/BAR-.*COLLECTED/).waitFor();
    await reception.getByRole("button",{name:"Issue invoice"}).click();
    await reception.getByLabel("Payment amount").fill("100.50");
    await reception.getByRole("button",{name:"Record payment"}).click();
    await reception.getByText(/Payment PAID/).waitFor();
    order=(await check.json()).order_id;
  }
  const doctor=await signIn(env.LAB002_DOCTOR);
  const mfa=await mutate(doctor,"/auth/mfa/enroll",{password:env.LAB002_PASSWORD},201);
  const bits=[...mfa.secret.replace(/=+$/,"")].map(c=>"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567".indexOf(c).toString(2).padStart(5,"0")).join("");
  const step=Buffer.alloc(8);
  step.writeBigUInt64BE(BigInt(Math.floor(Date.now()/30000)));
  const mac=createHmac("sha1",Buffer.from(bits.match(/.{8}/g).map(b=>parseInt(b,2)))).update(step).digest();
  const code=String((mac.readUInt32BE(mac[19]&15)&0x7fffffff)%1e6).padStart(6,"0");
  await mutate(doctor,"/auth/mfa/activate",{code});
  await doctor.goto("/doctor/orders");
  await doctor.locator("#order-consent").selectOption(env.LAB002_CONSENT);
  await doctor.getByLabel("Eligible branch").selectOption(env.LAB002_SITE);
  await doctor.getByRole("checkbox",{name:/Assay CBC/}).check();
  await doctor.getByLabel("Clinical Indication").fill("Synthetic follow-up");
  const placed=doctor.waitForResponse(r=>r.url().endsWith("/doctor-orders") && r.request().method()==="POST");
  await doctor.getByRole("button",{name:"Submit Diagnostic Order"}).click();
  const ordered=await placed;
  assert.equal(ordered.status(),201);
  const clinical=await ordered.json();
  assert.notEqual(clinical.id,order);
  await doctor.getByText(clinical.order_number+" · PENDING",{exact:true}).waitFor();
  const mine=await (await patient.request.get("/api/v1/lab-booking/me")).json();
  // The staff acceptance fixture also reserves two appointments for this patient.
  assert.equal(mine.length,env.AAROGEN_DESKTOP_MODE==="desktop" ? 4 : env.AAROGEN_ANDROID005_EMULATOR ? 3 : 1);
  assert.equal(mine.filter(row=>row.reference===booking.reference).length,1);
  await patient.goto("/patient/reports");
  const reports=await patient.request.get("/api/v1/patients/me/reports");
  assert.deepEqual(await reports.json(),[]);
  assert.equal((await reception.request.get("/api/v1/patients/me/reports")).status(),200);
  const portal="/lab-booking/labs/"+env.LAB002_LAB;
  const base=portal+"/branches/"+env.LAB002_SITE;
  const tech=await signIn(env.LAB002_TECH), pathologist=await signIn(env.LAB002_PATH), admin=await signIn(env.LAB002_OWNER);
  const other=await signIn(env.LAB002_OTHER);
  const publicKey=await patient.evaluate(async()=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const k=await v.createPatientVault("TEST ONLY patient backup");
    v.saveVaultToStorage(k.envelope);k.privateKey.fill(0);return k.envelope.publicKey;
  });
  await mutate(patient,"/patients/me/public-key",{public_key:publicKey},200,"PUT");
  await mutate(patient,"/patients/me/public-key",{public_key:publicKey,create_only:true},200,"PUT");
  const replacementKey = await patient.evaluate(async () => {
    const {generateX25519KeyPair, uint8ArrayToBase64} = await import("/src/lib/crypto/reportCrypto.ts");
    const pair = generateX25519KeyPair();
    pair.privateKey.fill(0);
    return uint8ArrayToBase64(pair.publicKey);
  });
  await mutate(patient,"/patients/me/public-key",{public_key:replacementKey,create_only:true},409,"PUT");
  const confirm=()=>mutate(admin,portal+"/session/confirm",{password:env.LAB002_PASSWORD});
  await confirm();
  for(const [purpose,worker] of [["PROCESS",env.LAB002_TECH_ID],["VERIFY",env.LAB002_PATH_ID]]){
    const handoff=await mutate(admin,base+"/handoffs",{order,receiving_site:env.LAB002_SITE,worker,purpose,expires:new Date(Date.now()+1800000).toISOString()},201);
    await mutate(admin,base+"/handoffs/"+handoff.id+"/accept",{});
  }
  await mutate(admin,portal+"/quality/analyzer-bindings",{site:env.LAB002_SITE,serial:"TEST-ONLY-ANALYZER"},201);
  const policy=await mutate(admin,portal+"/quality/policies",{site:env.LAB002_SITE,serial:"TEST-ONLY-ANALYZER",code:"CBC",
    ...(env.CA001_LIVE==="1"?{escalation_category:"TEST_ONLY_REVIEW"}:{}),
    sop:"TEST ONLY browser QC",version:"TEST ONLY 1",levels:["NORMAL"],frequency_minutes:30,validity_minutes:40,acceptance:"IN_CONTROL",
    warning:"HOLD",failure:"REPEAT_CONTROLS",effective:new Date(Date.now()-60000).toISOString(),review:new Date(Date.now()+3600000).toISOString()},201);
  const policyUrl=portal+"/quality/policies/"+policy.id;
  await mutate(admin,policyUrl+"/PENDING_APPROVAL",{});
  await mutate(pathologist,policyUrl+"/APPROVED",{});
  await mutate(pathologist,policyUrl+"/ACTIVE",{});
  await tech.goto("/lab/worklist");
  await tech.getByRole("button",{name:"Load branch QC controls",exact:true}).click();
  await tech.getByLabel("Control lot").selectOption(env.LAB002_LOT);
  await tech.getByLabel("QC observation").fill("10");
  const qcRun=await action(tech,"Record QC run","/runs",201);
  assert.equal(qcRun.status,"IN_CONTROL");
  await tech.getByRole("button",{name:"Load assigned work"}).click();
  if(env.AAROGEN_DESKTOP_EXCHANGE)await nativeStage(env.AAROGEN_DESKTOP_MODE==="desktop"?"operations":"gateway");
  else {
    await action(tech,"Receive sample","/receive");
    await tech.getByLabel("Analyzer serial").fill("TEST-ONLY-ANALYZER");
    await tech.getByLabel("Observed value").fill("11");
    await action(tech,"Save result","/result");
    await action(tech,"Review result with QC","/review");
  }
  await pathologist.goto("/lab/verification");
  await pathologist.getByLabel("Signing passphrase").fill("TEST ONLY pathologist backup");
  await pathologist.getByRole("button",{name:"Generate encrypted signing backup"}).click();
  const proof=JSON.parse(await pathologist.getByLabel("Public proof for independent enrollment").inputValue());
  await confirm();await mutate(admin,base+"/signing-keys",proof,201);
  await pathologist.getByLabel("Signing passphrase").fill("TEST ONLY pathologist backup");
  await pathologist.getByRole("button",{name:"Unlock signing key"}).click();
  const assigned=await (await pathologist.request.get("/api/v1"+base+"/assigned-cases")).json();
  if(env.CA001_LIVE==="1"){
    const work=await (await tech.request.get("/api/v1"+base+"/bench")).json();
    const item=work.find(x=>x.order_id===order);
    assert.ok(item);
    const safety=base+"/safety/"+order;
    const ticket=await mutate(tech,safety+"/"+item.result_id,{category:"ESCALATION",reason:"TEST ONLY escalation"},201);
    const review=safety+"/reviews/"+ticket.ticket;
    const decide=action=>({action,reason:"TEST ONLY independent review"});
    await mutate(pathologist,review,decide("REVIEWED"),409);
    await mutate(pathologist,review,decide("ACKNOWLEDGED"));
    const denied=await mutate(pathologist,base+"/cases/"+order+"/verify",{result_ids:[item.result_id]},409);
    assert.match(denied.detail,/Outstanding safety review/);
    await mutate(pathologist,review,decide("REVIEWED"));
    const evidence=await (await pathologist.request.get("/api/v1"+safety)).json();
    assert.deepEqual(evidence.safety_review.map(x=>x.stage),["REVIEWED","ACKNOWLEDGED","OPEN"]);
    assert.equal(evidence.observation_history[0].origin,"GATEWAY");
    console.log("TEST ONLY assigned escalation, premature decision denial, acknowledgment hold and independent review passed");
  }
  assert.equal(assigned.length,1,JSON.stringify(assigned));
  await pathologist.getByRole("button",{name:assigned[0].order_number+" · "+assigned[0].status,exact:true}).click();
  await action(pathologist,"Verify reviewed results","/verify");
  await pathologist.getByRole("button",{name:"Preview verified PDF"}).click();
  await pathologist.locator('iframe[title="Verified report preview"]').waitFor();
  const report=await action(pathologist,"Sign and release report","/release",201);
  let reportProof;
  if(env.AAROGEN_DESKTOP_MODE==="gateway"){
    const print={printer:"TEST_ONLY_VIRTUAL",kind:"REPORT",reference:report.id,copies:1,reprint:false,confirm:true};
    reportProof=await mutate(pathologist,base+"/print/request/"+order,print,201);
    assert.equal(reportProof.state,"PENDING");
  }
  await patient.reload();
  await patient.getByRole("button",{name:"Inspect / Download"}).click();
  await patient.getByLabel("Keystore Passphrase").fill("TEST ONLY wrong passphrase");
  await patient.getByRole("button",{name:"Unlock & Decrypt Report"}).click();
  await patient.getByText(/Incorrect passphrase or corrupted/).waitFor();
  assert.equal(await patient.getByRole("dialog").locator("iframe").count(),0);
  await patient.getByLabel("Keystore Passphrase").fill("TEST ONLY patient backup");
  await patient.getByRole("button",{name:"Unlock & Decrypt Report"}).click();
  const frame=patient.getByRole("dialog").locator("iframe");
  await frame.waitFor();
  const digest=await frame.evaluate(async element=>{
    const bytes=await (await fetch(element.src)).arrayBuffer();
    if(new TextDecoder().decode(bytes.slice(0,5))!=="%PDF-")throw new Error("Expected decrypted PDF");
    return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
  });
  assert.equal(digest,report.content_sha256);
  const uri="/api/v1/patients/reports/"+report.id+"/encrypted";
  assert.equal((await other.request.get(uri)).status(),404);
  assert.equal((await reception.request.get(uri)).status(),404);
  const outside=await signIn(env.LAB002_OUTSIDE_TECH);
  assert.equal((await outside.request.get(uri)).status(),404);
  assert.equal((await outside.request.get("/api/v1"+base+"/cases/"+order)).status(),403);
  const docUrl="/api/v1/doctors/reports/"+report.id+"/capsule";
  const wrongBranch=base.replace(env.LAB002_SITE,env.LAB002_OTHER_SITE);
  assert.equal((await pathologist.request.get("/api/v1"+wrongBranch+"/cases/"+order)).status(),403);
  assert.equal((await tech.request.post("/api/v1"+base+"/cases/"+order+"/release",{data:{}})).status(),403);
  await mutate(tech,base+"/cases/"+order+"/release",{order_id:order,report_pdf_hash:"0".repeat(64),
    signature_ed25519:"A".repeat(88),recipient_public_key:publicKey},403);
  const doctorEnvelope=await doctor.evaluate(async()=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const pair=await v.createDoctorVault("TEST ONLY doctor backup");
    pair.privateKey.fill(0);
    return pair.envelope;
  });
  const doctorPublic=doctorEnvelope.publicKey;
  const challenge=await mutate(doctor,"/doctors/encryption-key/challenge",{public_key_b64:doctorPublic});
  const proofMac=await doctor.evaluate(async ({challenge,doctorPublic,doctor})=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const c=await import("/src/lib/crypto/reportCrypto.ts");
    const key=v.getActiveDoctorPrivateKey();
    try {return c.computeDoctorKeyPopMac(key,challenge.server_ephemeral_public_key_b64,doctor,doctorPublic,challenge.challenge_nonce_b64);}
    finally {key?.fill(0);}
  },{challenge,doctorPublic,doctor:env.LAB002_DOCTOR_ID});
  const enrolled=await mutate(doctor,"/doctors/encryption-key",{public_key_b64:doctorPublic,challenge_id:challenge.challenge_id,pop_mac_b64:proofMac});
  async function shareDoctorReport(consentId,target=report.id) {
  const aad="medconnect:v1:consent="+consentId+":patient="+env.LAB002_PATIENT_UUID+":doctor="+env.LAB002_DOCTOR_ID+
    ":report="+target+":dkey_ver="+enrolled.key_version+":dkey_fp="+enrolled.key_fingerprint;
  const patientBundle=await (await patient.request.get(uri.replace(report.id,target))).json();
  const capsule=await patient.evaluate(async ({patientBundle,aad,doctorPublic})=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const c=await import("/src/lib/crypto/reportCrypto.ts");
    const key=v.getActivePrivateKey();
    let dek;
    try {dek=await c.unwrapReportKey(patientBundle.key_capsule,key);return await c.wrapDekForRecipient(dek,c.base64ToUint8Array(doctorPublic),aad);}
    finally {key?.fill(0);dek?.fill(0);}
  },{patientBundle,aad,doctorPublic});
  await mutate(patient,"/consent/"+consentId+"/capsules",{capsules:[{...capsule,report_id:target,
    doctor_key_id:enrolled.id,doctor_key_version:enrolled.key_version}]});
  return aad;
  }
  const aad=await shareDoctorReport(env.LAB002_CONSENT);
  const encrypted=await doctor.request.get(docUrl);
  assert.equal(encrypted.status(),200,await encrypted.text());
  const doctorDigest=await doctor.evaluate(async ({bundle,aad})=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const c=await import("/src/lib/crypto/reportCrypto.ts");
    const key=v.getActiveDoctorPrivateKey();
    try {return await c.computeBlobSha256Hex(await c.verifyAndDecryptReportBundle({...bundle,key_capsule:bundle.re_encrypted_key_capsule},key,aad));}
    finally {key?.fill(0);v.lockDoctorVault();}
  },{bundle:await encrypted.json(),aad});
  assert.equal(doctorDigest,digest);
  await mutate(patient,"/consent/"+env.LAB002_CONSENT+"/revoke",{});
  assert.equal((await doctor.request.get(docUrl)).status(),403);
  if (env.AAROGEN_ANDROID004_FIXTURE || env.AAROGEN_CLINICAL005_BROWSER) {
    const grant=await mutate(doctor,"/doctors/consent-requests",{permanent_patient_id:id,
      disclosing_laboratory_id:env.LAB002_LAB,scope:"FULL_HISTORY",purpose:"TEST ONLY native review",duration_hours:2},201);
    assert.equal(grant.status,"PENDING");
    assert.equal((await doctor.request.get(docUrl)).status(),403);
    await mutate(patient,"/consent/"+grant.id+"/approve",{clinical_access:true});
    await shareDoctorReport(grant.id);
    assert.equal((await doctor.request.get(docUrl)).status(),200);
    const patientBackup=await patient.evaluate(async()=>{
      const vault=await import("/src/lib/crypto/keystore.ts");
      return JSON.stringify(vault.loadVaultFromStorage());
    });
    if(env.AAROGEN_ANDROID004_FIXTURE) writeFileSync(env.AAROGEN_ANDROID004_FIXTURE,JSON.stringify({doctor:env.LAB002_DOCTOR,patient:env.LAB002_PATIENT,
      patientBackup, releasedBooking:booking.id,
      other:env.LAB002_OTHER,password:env.LAB002_PASSWORD,code:mfa.recovery_codes[0],second:mfa.recovery_codes[1],
      backup:JSON.stringify(doctorEnvelope),report:report.id,consent:grant.id,health:id,lab:env.LAB002_LAB,
      site:env.LAB002_SITE,day:env.LAB002_DAY,digest}),{flag:"wx",mode:0o600});
    if (env.AAROGEN_CLINICAL005_BROWSER) {
      const suffix="/corrections/"+order;
      const original=await (await patient.request.get(uri)).json();
      const button=async(page,name)=>page.getByRole("button",{name,exact:true}).click();
      const open=async(page,stage)=>{
        await button(page,"Load correction work");
        await button(page,assigned[0].order_number+" · V1 · "+stage);
      };
      const reason=async(page,label)=>page.getByLabel("Correction reason").fill("TEST ONLY "+label);
      if(env.AAROGEN_CLINICAL005_BROWSER==="sync"){
        for(let i=0;i<180;i++){
          const detail=await tech.request.get("/api/v1"+base+suffix);
          assert.equal(detail.status(),200);
          if((await detail.json()).stage==="REQUESTED")break;
          await new Promise(resolve=>setTimeout(resolve,5000));
        }
      }else{
        await open(tech,"ISSUED");
        await reason(tech,"amendment");
        await tech.getByLabel("Correction category").selectOption("CLINICAL");
        await action(tech,"Request correction",suffix);
      }
      console.log("TEST ONLY V1 held unchanged, requested correction");
      if(env.AAROGEN_DESKTOP_MODE==="desktop")await nativeStage("changes");
      await open(pathologist,"REQUESTED");
      await pathologist.getByLabel("Workstation password").fill(env.LAB002_PASSWORD);
      await action(pathologist,"Confirm workstation session","/session/confirm");
      await reason(pathologist,"acceptance");
      await action(pathologist,"Accept correction request",suffix);
      await open(tech,"ACCEPTED");
      await tech.getByLabel("Amendment notice").fill("TEST ONLY amended observation");
      await tech.getByLabel("Proposed result").fill("12");
      await tech.getByLabel("Reviewed flag").selectOption("UNASSESSED");
      await action(tech,"Confirm and save amendment",suffix);
      await action(tech,"Submit amendment for review",suffix);
      await button(pathologist,"Refresh correction");
      await pathologist.getByRole("button",{name:"Revalidate QC and approve amendment"}).waitFor();
      await reason(pathologist,"clinical review");
      await action(pathologist,"Revalidate QC and approve amendment",suffix);
      await pathologist.getByLabel("Signing passphrase").fill("TEST ONLY pathologist backup");
      await pathologist.getByRole("button",{name:"Unlock signing key"}).click();
      await action(pathologist,"Prepare amended PDF",suffix);
      await pathologist.locator('iframe[title="Amended report preview"]').waitFor();
      const next=await action(pathologist,"Sign and publish amendment",suffix);
      assert.equal(next.version,2);
      if(reportProof){
        const stale=await mutate(pathologist,base+"/print/"+reportProof.id+"/submit",{});
        assert.equal(stale.state,"FAILED");
        console.log("TEST ONLY virtual V1 job rejected after V2");
      }
      const previous=await (await patient.request.get(uri)).json();
      assert.equal(previous.lifecycle,"SUPERSEDED");
      for(const field of ["content_sha256","signature_ed25519","ciphertext"])assert.ok(previous[field]===original[field]);
      const updated=await (await patient.request.get(uri.replace(report.id,next.report_id))).json();
      assert.equal(updated.lifecycle,"CURRENT");
      assert.equal(updated.issuance.source,report.id);
      assert.equal(updated.content_sha256,next.digest);
      assert.equal((await doctor.request.get(docUrl.replace(report.id,next.report_id))).status(),403);
      await shareDoctorReport(grant.id,next.report_id);
      const doctorV2=await doctor.request.get(docUrl.replace(report.id,next.report_id));
      assert.equal(doctorV2.status(),200);
      assert.equal((await doctorV2.json()).lifecycle,"CURRENT");
      const verified=await patient.evaluate(async bundle=>{
        const v=await import("/src/lib/crypto/keystore.ts");
        const c=await import("/src/lib/crypto/reportCrypto.ts");
        const key=v.getActivePrivateKey();
        try{return await c.computeBlobSha256Hex(await c.verifyAndDecryptReportBundle(bundle,key));}
        finally{key?.fill(0);}
      },updated);
      assert.equal(verified,next.digest);
      console.log("TEST ONLY V1 unchanged, browser V2 review, signing, secure patient PDF and independent doctor capsule passed");
    }
  }
  if (env.AAROGEN_ANDROID003_FIXTURE) {
    const backup = await patient.evaluate(async () => {
      const vault = await import("/src/lib/crypto/keystore.ts");
      return JSON.stringify(vault.loadVaultFromStorage());
    });
    assert.notEqual(backup, "null");
    writeFileSync(env.AAROGEN_ANDROID003_FIXTURE, JSON.stringify({
      AAROGEN_TEST_PATIENT: env.LAB002_PATIENT,
      AAROGEN_TEST_PASSWORD: env.LAB002_PASSWORD,
      AAROGEN_TEST_ENCRYPTED_BACKUP: backup,
      AAROGEN_TEST_REPORT: report.id,
      AAROGEN_TEST_DIGEST: digest,
      AAROGEN_TEST_DIRECTORY: env.LAB002_TAG,
      AAROGEN_TEST_SITE: env.LAB002_SITE,
      AAROGEN_TEST_DAY: env.LAB002_DAY,
      AAROGEN_TEST_BOOKING: booking.reference,
    }), { flag: "wx", mode: 0o600 });
  }
  if (env.QA_FINAL_ROLES==="1") {
    // These are the same signed-in contexts after the consent and order tests.
    // Never log response bodies, query values, real identifiers or input values.
    const failed=[];
    async function inspect(actor, path, name) {
      const page=await actor.context().newPage();
      const codes=[];
      let exceptions=0;
      page.on("pageerror",()=>exceptions++);
      page.on("response",r=>{
        if (new URL(r.url()).pathname.startsWith("/api/") && r.status()>=400) codes.push(r.status());
      });
      try {
        const res=await page.goto(path,{waitUntil:"networkidle",timeout:30000});
        const heading=await page.getByRole("heading",{name,exact:true}).first().isVisible();
        const result={path,heading,codes,exceptions,status:res.status(),redirect:new URL(page.url()).pathname!==path};
        console.log("QAF_WORKSPACE",JSON.stringify(result));
        if (!heading || exceptions || codes.length || !res.ok() || result.redirect) failed.push(path);
      } finally {
        await page.close();
      }
    }
    for(const [suffix,heading] of [
      ["","Authorized Patients"],["/appointments","Publish Availability Slot"],
      ["/patients","Authorized Patients (Active Consent)"],["/consent","Request Patient Access"],
      ["/records","Authorized Patient Record Workspace"],["/consultations","Consultations"],
      ["/notes","Clinical Notes & Diagnosis"],["/prescriptions","E-Prescriptions"],
      ["/reports","Authorized Diagnostic Lab Reports"],["/settings","Doctor Registration & Clinic Profile"]
    ]) await inspect(doctor,"/doctor"+suffix,heading);
    // The fixture grants DRAFT and APPROVE to different branch actors. Neither
    // has lab-wide access. Test each denial and each authorized response.
    for (const [actor, capability] of [[admin,"DRAFT"],[pathologist,"APPROVE"]]) {
      const page=await actor.context().newPage();
      const path="/lab/quality-policies";
      const expected={
        policies:200,
        "analyzer-bindings":capability==="DRAFT" ? 200 : 403,
        decisions:capability==="APPROVE" ? 200 : 403,
      };
      const unscoped=new Map(),scoped=new Map();
      let exceptions=0;
      page.on("pageerror",()=>exceptions++);
      page.on("response",r=>{
        const url=new URL(r.url());
        if(!url.pathname.startsWith("/api/v1"+portal+"/quality/")) return;
        const key=url.pathname.split("/").at(-1);
        if (url.searchParams.get("site")===env.LAB002_SITE) scoped.set(key,r.status());
        else if (!url.search) unscoped.set(key,r.status());
      });
      const res=await page.goto(path,{waitUntil:"networkidle"});
      assert.equal(res.status(),200);
      await page.getByRole("heading",{name:"Quality policies",exact:true}).waitFor();
      await page.getByText(/Analyzer bindings unavailable/).waitFor();
      await page.getByText(/QC decisions unavailable/).waitFor();
      assert.deepEqual(Object.fromEntries(unscoped),{policies:200,"analyzer-bindings":403,decisions:403});
      await page.getByPlaceholder("Optional branch UUID").fill(env.LAB002_SITE);
      await page.getByText(/TEST ONLY browser QC/).waitFor();
      await page.waitForLoadState("networkidle");
      assert.deepEqual(Object.fromEntries(scoped),expected);
      assert.equal(await page.getByText(/Analyzer bindings unavailable/).count(),capability==="APPROVE"?1:0);
      assert.equal(await page.getByText(/QC decisions unavailable/).count(),capability==="DRAFT"?1:0);
      if(capability==="DRAFT") await page.getByText("TEST-ONLY-ANALYZER",{exact:true}).waitFor();
      assert.equal(exceptions,0);
      assert.equal(new URL(page.url()).pathname,path);
      console.log("QAF_WORKSPACE",JSON.stringify({path,heading:true,codes:[],exceptions,status:res.status(),
        redirect:false,capability,labScope:Object.fromEntries(unscoped),branchScope:Object.fromEntries(scoped)}));
      await page.close();
    }
    await inspect(admin,"/lab/clinical-administration","Clinical administration");
    await inspect(tech,"/lab/clinical-administration","Insufficient Laboratory Role");
    assert.deepEqual(failed,[],"Authenticated workspace entry");
  }
  console.log("Chromium verified booking, intake, payment, doctor ordering, assigned bench, QC, independent key enrollment, signed release, patient PDF decryption, consent revocation and isolation.");
} finally {
  await browser.close();
}

