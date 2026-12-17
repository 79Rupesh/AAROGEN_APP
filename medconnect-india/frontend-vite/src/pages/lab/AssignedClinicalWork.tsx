import { useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api/client";
import { branchPath, localTime, message, send } from "@/lib/api/appointments";
import { Card } from "@/components/ui/Card";
import { Corrections } from "./Corrections";
import { useActiveLab } from "./labUtils";
import { createSigningBackup, unlockSigningBackup } from "@/lib/crypto/signingVault";
import { signReportEd25519, uint8ArrayToHex } from "@/lib/crypto/reportCrypto";

type Task={barcode:string;result_id:string;parameter_code:string;parameter_name:string;unit:string|null;sample_status:string;
  result_status:string;flag:string;applied_range:{low?:number;high?:number}|null;qc_outcome:string|null};
type Case={id:string;order_number:string;status:string};
type Observation={id:string;parameter_code:string;clinical_value:string;status:string;unit:string|null};
type Visit={booking:string;phase:string;reference:string|null;starts:string|null;ends:string|null;timezone:string|null};
type ControlLot={id:string;lot_number:string;control_level:string;parameter_code:string;unit:string;serial:string};
type CaseDetails={
  patient:{full_name:string;permanent_patient_id:string;order_number:string;status:string};
  branch:string; results:Observation[];
  samples:{barcode:string;specimen_type:string;status:string;collected_at:string}[];
  qc:{result:string;outcome:string;version:string;sop:string;evidence:{run:string;level:string;status:string}[]}[];
  alerts:{id:string;parameter:string;created_at:string}[];
  reports:{id:string;version:number;status:string;signed_at:string}[];
};
export function AssignedClinicalWork(){
  const {labId,role,user}=useActiveLab();
  const [sites,setSites]=useState<{site:string;branch:string}[]>([]),[site,setSite]=useState(""),[error,setError]=useState("");
  useEffect(()=>{let live=true;setSite("");setSites([]);
    apiFetch<typeof sites>("/lab-booking/labs/"+labId+"/staff-sites").then(r=>{if(live){setSites(r);setSite(r[0]?.site??"");}}).catch(e=>{if(live)setError(message(e));});
    return ()=>{live=false;};},[labId]);
  return <Card title="Assigned laboratory work"><label>Work branch<select value={site} onChange={e=>setSite(e.target.value)}>
    {sites.map(s=><option key={s.site} value={s.site}>{s.branch}</option>)}</select></label>
    {error && <p role="alert">{error}</p>}
    {site && user && <Work key={[user.id,labId,site,role].join("/")} base={branchPath(labId,site)} lab={labId} role={role} owner={user.id}/>}</Card>;
}

function Work({base,lab,role,owner}:{base:string;lab:string;role:string;owner:string}){
  const [tasks,setTasks]=useState<Task[]>([]),[cases,setCases]=useState<Case[]>([]),[visits,setVisits]=useState<Visit[]>([]);
  const [details,setDetails]=useState<CaseDetails|null>(null),[caseId,setCase]=useState(""),[note,setNote]=useState("");
  const [preview,setPreview]=useState(""),[correction,setCorrection]=useState("");
  useEffect(()=>()=>{if(preview)URL.revokeObjectURL(preview);},[preview]);
  const [backup,setBackup]=useState(""),[proof,setProof]=useState(""),[password,setPassword]=useState(""),[unlocked,setUnlocked]=useState(false);
  const [address,setAddress]=useState(""),[busy,setBusy]=useState(false);
  const [lots,setLots]=useState<ControlLot[]|null>(null);
  const qcPath="/lab-booking/labs/"+lab+"/quality/branches/"+base.split("/").at(-1);
  const secret=useRef<Uint8Array|null>(null), generation=useRef(0);
  const path=base+"/cases/"+caseId;
  useEffect(()=>()=>{generation.current++;secret.current?.fill(0);secret.current=null;},[]);
  async function refresh(){
    if(role==="TECHNICIAN")setTasks(await apiFetch<Task[]>(base+"/bench"));
    if(role==="PATHOLOGIST")setCases(await apiFetch<Case[]>(base+"/assigned-cases"));
    if(role==="PHLEBOTOMIST")setVisits(await apiFetch<Visit[]>(base+"/visits"));
  }
  async function act(action:()=>Promise<void>){
    setBusy(true);setNote("");setAddress("");try{await action();await refresh();}catch(e){setNote(message(e));}finally{setBusy(false);}
  }
  function lock(){generation.current++;secret.current?.fill(0);secret.current=null;setUnlocked(false);setPassword("");}
  async function release(){
    if(!secret.current)throw new Error("Unlock your enrolled signing key.");
    const active=generation.current;
    const {public_key}=await apiFetch<{public_key:string}>(path+"/recipient");
    const response=await fetch("/api/v1"+path+"/verified-pdf",{credentials:"same-origin",cache:"no-store"});
    if(!response.ok)throw new Error("Verified PDF unavailable ("+response.status+").");
    const bytes=new Uint8Array(await response.arrayBuffer());
    try{
      const digest=uint8ArrayToHex(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)));

      if(active!==generation.current || !secret.current)throw new Error("Signing key locked.");
      const signature=signReportEd25519(["aarogen-report","v1",lab,caseId,public_key,digest].join(":"),secret.current);
      await send(path+"/release",{order_id:caseId,recipient_public_key:public_key,report_pdf_hash:digest,signature_ed25519:signature});
      lock();setPreview("");setDetails(await apiFetch<CaseDetails>(path+"/details"));setNote("Signed report released.");
    }finally{bytes.fill(0);}
  }
  return <fieldset disabled={busy} className="grid gap-3">
    <button onClick={()=>void act(refresh)}>Load assigned work</button>
    {role==="TECHNICIAN" && <section className="grid gap-2">
      <button onClick={()=>void act(async()=>{setLots(await apiFetch<ControlLot[]>(qcPath+"/lots"));})}>Load branch QC controls</button>
      {lots?.length===0 && <p>No active control lots at this branch.</p>}
      {!!lots?.length && <form onSubmit={e=>{
        e.preventDefault();const form=new FormData(e.currentTarget);
        void act(async()=>{const run=await send<{status:string}>(qcPath+"/runs",{
          qc_lot_id:form.get("lot"),observed_value:Number(form.get("value"))
        });setNote("QC run "+run.status);});
      }}>
        <label>Control lot<select name="lot" required><option value="">Select control lot</option>
          {lots.map(lot=><option key={lot.id} value={lot.id}>{lot.serial} · {lot.parameter_code} · {lot.control_level} · {lot.lot_number} ({lot.unit})</option>)}
        </select></label>
        <label>QC observation<input name="value" type="number" step="any" required/></label>
        <button>Record QC run</button>
      </form>}
    </section>}
    {role==="TECHNICIAN" && tasks.map(t=><form key={t.result_id} className="grid gap-2 border-t p-2" onSubmit={e=>{
      e.preventDefault();const f=new FormData(e.currentTarget),value=String(f.get("value")??"").trim();
      void act(async()=>{await send(base+"/bench/"+t.barcode+"/result",{barcode:t.barcode,parameter_code:t.parameter_code,parameter_name:t.parameter_name,
        raw_value:value,numeric_value:value!=="" && Number.isFinite(Number(value))?Number(value):null,unit:t.unit,analyzer_serial:String(f.get("serial"))});});
    }}>
      <strong>{t.barcode} · {t.parameter_name}</strong><span>{t.sample_status} · {t.result_status}</span>
      {t.flag==="CRITICAL_PANIC" && <p role="alert">Critical result alert</p>}
      {t.applied_range && (t.applied_range.low!=null || t.applied_range.high!=null) &&
        <p>Applied reference interval {t.applied_range.low ?? "—"} to {t.applied_range.high ?? "—"} {t.unit}</p>}
      {t.qc_outcome && <p>QC outcome {t.qc_outcome}</p>}
      <button type="button" onClick={()=>void act(async()=>{await send(base+"/bench/"+t.barcode+"/receive",{});})}>Receive sample</button>
      <label>Analyzer serial<input name="serial" required/></label><label>Observed value {t.unit}<input required name="value"/></label>
      <button type="submit">Save result</button>
      <button type="button" onClick={()=>void act(async()=>{await send(base+"/bench/"+t.barcode+"/review",{result_ids:[t.result_id]});})}>Review result with QC</button>
      <label>Rejection reason<input name="reason"/></label>
      <button type="button" onClick={e=>{const reason=new FormData(e.currentTarget.form!).get("reason");void act(async()=>{await send(base+"/bench/"+t.barcode+"/reject",{reason});});}}>Reject sample</button>
    </form>)}
    {role==="PHLEBOTOMIST" && visits.map(v=><form key={v.booking} onSubmit={e=>{e.preventDefault();const health_id=new FormData(e.currentTarget).get("health_id");
      void act(async()=>{await send(base+"/visits/"+v.booking+"/collect",{health_id});});}}>
      <strong>{v.reference ?? v.booking} · {v.phase}</strong>
      {v.starts && v.ends && v.timezone && <p>{localTime(v.starts,v.timezone)} to {localTime(v.ends,v.timezone)}</p>}
      {v.phase==="ASSIGNED"?<>
      <button type="button" onClick={()=>void act(async()=>{const r=await apiFetch<{address:string;pin:string}>(base+"/bookings/"+v.booking+"/collection-address");setAddress(r.address+" "+r.pin);})}>View visit address</button>
      <label>Patient Health ID<input name="health_id" required/></label><button>Confirm collection</button>
      <label>Failed visit reason<input name="reason"/></label><button type="button" onClick={e=>{const reason=new FormData(e.currentTarget.form!).get("reason");
        void act(async()=>{await send(base+"/visits/"+v.booking+"/fail",{reason});});}}>Record failed visit</button></>:
      <button type="button" onClick={()=>void act(async()=>{await send(base+"/visits/"+v.booking+"/handoff",{});})}>Hand over specimens</button>}</form>)}
    {address && <p>{address}</p>}
    {role==="PATHOLOGIST" && <>
      <label>Signing passphrase<input type="password" autoComplete="off" value={password} onChange={e=>setPassword(e.target.value)}/></label>
      <label>Encrypted signing backup<textarea value={backup} onChange={e=>{lock();setBackup(e.target.value);}}/></label>
      {backup && <a download="aarogen-encrypted-signing-key.json" href={"data:application/json;charset=utf-8,"+encodeURIComponent(backup)}>Export encrypted backup</a>}
      <label>Import encrypted backup<input type="file" accept="application/json,.json" onChange={e=>{
        const file=e.target.files?.[0];if(!file)return;lock();if(file.size>2048){setNote("Signing backup is too large.");return;}
        void file.text().then(setBackup).catch(err=>setNote(message(err)));}}/></label>
      <button onClick={()=>void act(async()=>{if(backup)throw new Error("Save and clear the current backup before generating a new key.");
        const x=await createSigningBackup(owner,lab,password);setBackup(x.backup);setProof(JSON.stringify(x.enrollment));setPassword("");})}>Generate encrypted signing backup</button>
      {proof && <label>Public proof for independent enrollment<textarea readOnly value={proof}/></label>}
      <button onClick={()=>void act(async()=>{const passphrase=password;lock();const active=generation.current;
        const k=await apiFetch<{public_key_hex:string;status:string}|null>(base+"/signing-key");
        if(k?.status!=="ACTIVE")throw new Error("An active enrolled key is required.");
        const key=await unlockSigningBackup(backup,owner,lab,passphrase,k.public_key_hex);
        if(active!==generation.current){key.fill(0);return;}secret.current?.fill(0);secret.current=key;setPassword("");setUnlocked(true);})}>Unlock signing key</button>
      <button onClick={lock}>Lock signing key</button>
      {cases.map(c=><button key={c.id} onClick={()=>void act(async()=>{
        setPreview("");setDetails(null);setCase("");setCorrection("");
        const assigned=await apiFetch<CaseDetails>(base+"/cases/"+c.id+"/details");setCase(c.id);setDetails(assigned);
      })}>{c.order_number} · {c.status}</button>)}
      {details && <>
        <h2>{details.patient.full_name} · {details.patient.permanent_patient_id}</h2>
        <p>{details.branch}</p>
        {details.samples.map(sample=><p key={sample.barcode}>{sample.barcode} · {sample.specimen_type} · {sample.status}</p>)}
        {details.results.map(r=><p key={r.id}>{r.parameter_code} · {r.clinical_value} {r.unit} · {r.status}</p>)}
        {details.qc.map(q=><div key={q.result}><p>{q.outcome} · {q.sop} {q.version}</p>
          <ul>{q.evidence.map(run=><li key={run.run}>{run.level} · {run.status}</li>)}</ul></div>)}
        {details.alerts.map(a=><p key={a.id} role="alert">Critical alert for {a.parameter}</p>)}
        {details.reports.map(r=><p key={r.id}>Version {r.version} · {r.status} · {new Date(r.signed_at).toLocaleString()}</p>)}
        {!details.reports.length && <>
          <button onClick={()=>void act(async()=>{
            await send(path+"/verify",{result_ids:details.results.filter(r=>r.status==="TECH_REVIEWED").map(r=>r.id)});
            setDetails(await apiFetch<CaseDetails>(path+"/details"));
          })} disabled={!details.results.some(r=>r.status==="TECH_REVIEWED")}>Verify reviewed results</button>
          <label>Reason for return<input value={correction} onChange={e=>setCorrection(e.target.value)}/></label>
          <button disabled={correction.trim().length<3} onClick={()=>void act(async()=>{
            await send(path+"/return",{reason:correction});setPreview("");setCorrection("");setDetails(await apiFetch<CaseDetails>(path+"/details"));
          })}>Return results for correction</button>
          <button disabled={details.results.some(r=>r.status!=="PATHOLOGIST_VERIFIED")} onClick={()=>void act(async()=>{
            const active=generation.current;
            const pdf=await fetch("/api/v1"+path+"/verified-pdf",{credentials:"same-origin",cache:"no-store"});
            if(!pdf.ok)throw new Error("Verified PDF unavailable ("+pdf.status+").");
            const blob=await pdf.blob();
            if(active===generation.current)setPreview(URL.createObjectURL(blob));
          })}>Preview verified PDF</button>
          {preview && <iframe title="Verified report preview" src={preview} className="h-96 w-full"/>}
          <button disabled={!unlocked || details.results.some(r=>r.status!=="PATHOLOGIST_VERIFIED")} onClick={()=>void act(release)}>Sign and release report</button>
        </>}
      </>}
    </>}
    {(role==="TECHNICIAN" || role==="PATHOLOGIST") && <Corrections base={base} lab={lab} role={role}
      unlocked={unlocked} lock={lock} sign={value=>{
        if(!secret.current)throw new Error("Unlock your signing key.");
        return signReportEd25519(value,secret.current);
      }}/>}
    {note && <p role="status">{note}</p>}
  </fieldset>;
}

