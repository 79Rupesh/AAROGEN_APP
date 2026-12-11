// Run through backend-nest/test/run_parity.py --lab002 against the disposable booking service.
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const env = process.env;
if (!env.LAB002_WEB?.startsWith("http://127.0.0.1:")) throw new Error("Disposable loopback frontend required");
const browser = await chromium.launch({headless:true});
async function signIn(email) {
  const ctx = await browser.newContext({baseURL:env.LAB002_WEB});
  const page = await ctx.newPage();
  await page.goto("/login");
  await page.locator("#login-email").fill(email);
  await page.locator("#login-password").fill(env.LAB002_PASSWORD);
  await page.getByRole("button",{name:"Sign In",exact:true}).click();
  await page.waitForURL(url=>["/patient","/lab","/doctor"].includes(url.pathname));
  return page;
}
async function mutate(page,path,data,expected=200,method="POST") {
  const csrf=(await page.context().cookies()).find(c=>c.name==="csrf_token");
  const response=await page.request.fetch("/api/v1"+path,{method,data,headers:{"X-CSRF-Token":csrf.value}});
  assert.equal(response.status(),expected,path+" "+(response.ok()?"":await response.text()));
  return response.json();
}
async function action(page,name,suffix,status=200){
  const response=page.waitForResponse(r=>r.url().endsWith(suffix)&&r.request().method()==="POST");
  await page.getByRole("button",{name,exact:true}).click();
  const r=await response;assert.equal(r.status(),status,suffix+" "+(r.ok()?"":await r.text()));return r.json();
}
try {
  const patient = await signIn(env.LAB002_PATIENT);
  const card = await patient.request.get("/api/v1/patients/card");
  assert.equal(card.status(),200);
  const id=(await card.json()).permanent_patient_id;
  assert.match(id,/^\d{14}$/);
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
  const booking=await confirmation.json();
  await patient.getByText("Booking confirmed · "+booking.reference,{exact:true}).waitFor();
  const reception=await signIn(env.LAB002_RECEPTION);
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
  const doctor=await signIn(env.LAB002_DOCTOR);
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
  assert.notEqual(clinical.id,(await check.json()).order_id);
  await doctor.getByText(clinical.order_number+" · PENDING",{exact:true}).waitFor();
  assert.equal((await (await patient.request.get("/api/v1/lab-booking/me")).json()).length,1);
  await patient.goto("/patient/reports");
  const reports=await patient.request.get("/api/v1/patients/me/reports");
  assert.deepEqual(await reports.json(),[]);
  assert.equal((await reception.request.get("/api/v1/patients/me/reports")).status(),200);
  const portal="/lab-booking/labs/"+env.LAB002_LAB;
  const base=portal+"/branches/"+env.LAB002_SITE;
  const order=(await check.json()).order_id;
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
  await action(tech,"Receive sample","/receive");
  await tech.getByLabel("Analyzer serial").fill("TEST-ONLY-ANALYZER");
  await tech.getByLabel("Observed value").fill("11");
  await action(tech,"Save result","/result");
  await action(tech,"Review result with QC","/review");
  await pathologist.goto("/lab/verification");
  await pathologist.getByLabel("Signing passphrase").fill("TEST ONLY pathologist backup");
  await pathologist.getByRole("button",{name:"Generate encrypted signing backup"}).click();
  const proof=JSON.parse(await pathologist.getByLabel("Public proof for independent enrollment").inputValue());
  await confirm();await mutate(admin,base+"/signing-keys",proof,201);
  await pathologist.getByLabel("Signing passphrase").fill("TEST ONLY pathologist backup");
  await pathologist.getByRole("button",{name:"Unlock signing key"}).click();
  const assigned=await (await pathologist.request.get("/api/v1"+base+"/assigned-cases")).json();
  assert.equal(assigned.length,1,JSON.stringify(assigned));
  await pathologist.getByRole("button",{name:assigned[0].order_number+" · "+assigned[0].status,exact:true}).click();
  await action(pathologist,"Verify reviewed results","/verify");
  await pathologist.getByRole("button",{name:"Preview verified PDF"}).click();
  await pathologist.locator('iframe[title="Verified report preview"]').waitFor();
  const report=await action(pathologist,"Sign and release report","/release",201);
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
  const doctorPublic=await doctor.evaluate(async()=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const pair=await v.createDoctorVault("TEST ONLY doctor backup");
    pair.privateKey.fill(0);
    return pair.envelope.publicKey;
  });
  const challenge=await mutate(doctor,"/doctors/encryption-key/challenge",{public_key_b64:doctorPublic});
  const proofMac=await doctor.evaluate(async ({challenge,doctorPublic,doctor})=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const c=await import("/src/lib/crypto/reportCrypto.ts");
    const key=v.getActiveDoctorPrivateKey();
    try {return c.computeDoctorKeyPopMac(key,challenge.server_ephemeral_public_key_b64,doctor,doctorPublic,challenge.challenge_nonce_b64);}
    finally {key?.fill(0);}
  },{challenge,doctorPublic,doctor:env.LAB002_DOCTOR_ID});
  const enrolled=await mutate(doctor,"/doctors/encryption-key",{public_key_b64:doctorPublic,challenge_id:challenge.challenge_id,pop_mac_b64:proofMac});
  const aad="medconnect:v1:consent="+env.LAB002_CONSENT+":patient="+env.LAB002_PATIENT_UUID+":doctor="+env.LAB002_DOCTOR_ID+
    ":report="+report.id+":dkey_ver="+enrolled.key_version+":dkey_fp="+enrolled.key_fingerprint;
  const patientBundle=await (await patient.request.get(uri)).json();
  const capsule=await patient.evaluate(async ({patientBundle,aad,doctorPublic})=>{
    const v=await import("/src/lib/crypto/keystore.ts");
    const c=await import("/src/lib/crypto/reportCrypto.ts");
    const key=v.getActivePrivateKey();
    let dek;
    try {dek=await c.unwrapReportKey(patientBundle.key_capsule,key);return await c.wrapDekForRecipient(dek,c.base64ToUint8Array(doctorPublic),aad);}
    finally {key?.fill(0);dek?.fill(0);}
  },{patientBundle,aad,doctorPublic});
  await mutate(patient,"/consent/"+env.LAB002_CONSENT+"/capsules",{capsules:[{...capsule,report_id:report.id,
    doctor_key_id:enrolled.id,doctor_key_version:enrolled.key_version}]});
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
  console.log("Chromium verified booking, intake, payment, doctor ordering, assigned bench, QC, independent key enrollment, signed release, patient PDF decryption, consent revocation and isolation.");
} finally {
  await browser.close();
}

