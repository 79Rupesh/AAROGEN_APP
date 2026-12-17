import { useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api/client";
import { message, send } from "@/lib/api/appointments";
import { base64ToUint8Array, uint8ArrayToHex } from "@/lib/crypto/reportCrypto";

type Task = {family:string; order_number:string; version:number; stage:string|null};
type Edit = {value:string; flag:string};
type Item = {id:string; parameter_code:string; clinical_value:string; unit:string; flag:string;
  applied_range:Record<string, unknown>|null; barcode:string; serial:string; technician_id:string};
type Review = { stage:string; family:string; source:string; source_version:number; digest:string; state:string;
  request_id:string; revision:number; draft:string; role:"AUTHOR"|"REVIEW"; category:string;
  support:string; notice:string; results:Item[]; changes:Record<string,Edit>;
  history:{stage:string;revision:number;reason:string;at:string;source:string;version:number;actor:string;
    changes:Record<string,Edit>;notice:string}[];
  qc:{result:string;policy:string;runs:{level:string;status:string;at:string}[]}[] };
type Prepared = {stage:string;revision:number;challenge:string;digest:string;message:string;pdf:string};
type Props = {base:string;lab:string;role:string;unlocked:boolean;sign:(value:string)=>string;lock:()=>void};

export function Corrections({base,lab,role,unlocked,sign,lock}:Props) {
  const [tasks,setTasks]=useState<Task[]>([]);
  const [item,setItem]=useState<Review>();
  const [busy,setBusy]=useState(false);
  const [info,setInfo]=useState("");
  const [category,setCategory]=useState("CLINICAL");
  const [reason,setReason]=useState("");
  const [notice,setNotice]=useState("");
  const [support,setSupport]=useState("");
  const [changes,setChanges]=useState<Record<string,Edit>>({});
  const [prepared,setPrepared]=useState<(Prepared & {url:string})>();
  const [offset,setOffset]=useState(0);
  const password=useRef<HTMLInputElement>(null);
  const generation=useRef(0);
  const root=base+"/corrections";
  useEffect(()=>()=>{if(prepared)URL.revokeObjectURL(prepared.url);},[prepared]);
  useEffect(()=>{
    const clear=()=>{generation.current++;setItem(undefined);setTasks([]);setPrepared(undefined);
      setSupport("");setReason("");setChanges({});setNotice("");if(password.current)password.current.value="";};
    const hide=()=>{if(document.hidden)clear();};
    document.addEventListener("visibilitychange",hide);
    const invalidate=()=>{generation.current++;};
    return ()=>{invalidate();document.removeEventListener("visibilitychange",hide);};
  },[]);
  async function run(job:(token:number)=>Promise<void>){
    if(busy)return;
    setBusy(true);setInfo("");
    try {await job(++generation.current);}
    catch(e){setItem(undefined);setPrepared(undefined);setChanges({});setSupport("");setReason("");setNotice("");setInfo(message(e));}
    finally{setBusy(false);}
  }
  function list(start:number){
    void run(async token=>{
      setItem(undefined);setPrepared(undefined);
      const page=await apiFetch<Task[]>(root+"?offset="+start);
      if(generation.current!==token)return;
      setTasks(page);setOffset(start);if(!page.length)setInfo("No eligible reports.");
    });
  }
  async function load(id:string,token:number){
    const next=await apiFetch<Review>(root+"/"+id);
    if(generation.current!==token)return;
    setItem(next);setPrepared(undefined);setSupport("");setReason("");setNotice(next.notice||"");setChanges(next.changes);
  }
  const reviewer=item?.role==="REVIEW" && role==="PATHOLOGIST";
  const recall=["WITHDRAWAL","IDENTITY_INCIDENT"].includes(item?.category||"");
  function submit(action:string){
    if(!item)return;
    void run(async token=>{
      const payload:Record<string,unknown>={action,request_id:item.request_id,revision:item.revision};
      if(action==="REQUEST"){
        delete payload.revision;
        Object.assign(payload,{source:item.source,source_version:item.source_version,digest:item.digest,
          request_id:crypto.randomUUID(),category,reason,support});
      }else if(action==="SAVE"){
        Object.assign(payload,{notice,changes:Object.entries(changes).map(([result_id,v])=>({result_id,...v}))});
      }else if(action==="RELEASE"){
        if(!prepared || !unlocked)throw new Error("Prepare and unlock the signing key.");
        Object.assign(payload,{challenge:prepared.challenge,digest:prepared.digest,signature:sign(prepared.message)});
        lock();
      }else if(!["PREPARE","SUBMIT"].includes(action))payload.reason=reason;
      const response=await send<Prepared>(root+"/"+item.family,payload);
      if(token!==generation.current)return;
      if(action==="PREPARE"){
        const bytes=base64ToUint8Array(response.pdf);
        try{
          const digest=uint8ArrayToHex(new Uint8Array(await crypto.subtle.digest("SHA-256",new Uint8Array(bytes))));
          const f=response.message.split(":");
          if(f.length!==14 || f[0]!=="aarogen-report" || f[1]!=="v2" || f[2]!==lab ||
            f[3]!==item.family || f[5]!==digest || digest!==response.digest || f[6]!==item.draft ||
            Number(f[7])!==item.source_version+1 || f[8]!==item.source ||
            f[10]!==base.split("/").at(-1) || f[11]!==response.challenge) throw new Error("Signing context mismatch.");
          if(token!==generation.current)return;
          setPrepared({...response,pdf:"",url:URL.createObjectURL(new Blob([new Uint8Array(bytes)],{type:"application/pdf"}))});
          setItem({...item,revision:response.revision,stage:response.stage});
        }finally{bytes.fill(0);}
      }else{
        setTasks([]);
        await load(item.family,token);
      }
      setInfo("Recorded · "+response.stage);
    });
  }
  const button=(action:string,title:string,ok=true)=><button type="button" disabled={!ok} onClick={()=>submit(action)}>{title}</button>;
  const valid=reason.trim().length>=3;
  return <fieldset disabled={busy} className="grid gap-3 rounded-xl border p-4">
    <legend className="font-semibold">Issued report corrections · TEST ONLY</legend>
    <button type="button" onClick={()=>list(0)}>Load correction work</button>
    {tasks.map(t=><button key={t.family} onClick={()=>void run(token=>load(t.family,token))}>
      {t.order_number} · V{t.version} · {t.stage||"ISSUED"}</button>)}
    {offset>0 && <button onClick={()=>list(offset-50)}>Previous reports</button>}
    {tasks.length===50 && <button onClick={()=>list(offset+50)}>More reports</button>}
    {item && <>
      <p>V{item.source_version} · {item.source} · {item.state} · {item.stage} {item.category}</p>
      <button onClick={()=>void run(token=>load(item.family,token))}>Refresh correction</button>
      {item.support && <p>{item.support}</p>}
      {item.history.length>0 && <details open><summary>Review history</summary>
        {item.history.map(h=><div key={h.at+h.revision}>
          V{h.version} · {h.stage} · {h.actor} · {new Date(h.at).toLocaleString()} · {h.reason}
          {h.notice && <p>{h.notice}</p>}
          {Object.entries(h.changes).map(([id,c])=><p key={id}>{item.results.find(r=>r.id===id)?.parameter_code} · {c.value} · {c.flag}</p>)}
        </div>)}</details>}
      {item.notice && <p>Proposed notice · {item.notice}</p>}
      {item.results.map(r=><div key={r.id} className="rounded-lg bg-slate-50 p-3">
        <p>{r.parameter_code} · Original {r.clinical_value} {r.unit} · {r.flag}</p>
        <p>{r.barcode} · {r.serial} · {r.technician_id}</p>
        {r.applied_range && <p>Recorded reference · {JSON.stringify(r.applied_range)}</p>}
        {changes[r.id] && <p>Proposed {changes[r.id].value} {r.unit} · {changes[r.id].flag}</p>}
        {!reviewer && item.category==="CLINICAL" && ["ACCEPTED","DRAFT"].includes(item.stage) &&
          <><label>Proposed result<input maxLength={64} value={changes[r.id]?.value||""} onChange={e=>setChanges({...changes,[r.id]:{flag:changes[r.id]?.flag||"",value:e.target.value}})}/></label>
          <label>Reviewed flag<select value={changes[r.id]?.flag||""} onChange={e=>setChanges({...changes,[r.id]:{flag:e.target.value,value:changes[r.id]?.value||""}})}>
            <option value="">Select if changing result</option>
            {["UNASSESSED","NORMAL","LOW","HIGH","CRITICAL_PANIC"].map(f=><option key={f}>{f}</option>)}</select></label></>}
      </div>)}
      {item.qc.map(q=><p key={q.result}>QC · {q.policy} · {q.runs.map(r=>[r.level,r.status,r.at].join(" ")).join(", ")}</p>)}
      {item.stage!=="WITHDRAWN" && <>
        <label>Correction reason<input maxLength={400} value={reason} onChange={e=>setReason(e.target.value)}/></label>
        {!reviewer && <>
          {["ISSUED","REJECTED","RELEASED"].includes(item.stage) && <>
            <label>Supporting information (optional)<input maxLength={600} value={support} onChange={e=>setSupport(e.target.value)}/></label>
            <label>Correction category<select value={category} onChange={e=>setCategory(e.target.value)}>
              {["CLINICAL","ADMINISTRATIVE","WITHDRAWAL","IDENTITY_INCIDENT"].map(c=><option key={c}>{c}</option>)}</select></label>
            {button("REQUEST","Request correction",valid)}</>}
          {item.stage==="CLARIFY" && button("ANSWER","Provide clarification",valid)}
          {!recall && ["ACCEPTED","DRAFT"].includes(item.stage) && <>
            <label>Amendment notice<input value={notice} maxLength={400} onChange={e=>setNotice(e.target.value)}/></label>
            {button("SAVE","Confirm and save amendment",notice.trim().length>=3)}
            {item.stage==="DRAFT" && button("SUBMIT","Submit amendment for review",notice===item.notice && JSON.stringify(changes)===JSON.stringify(item.changes))}</>}
        </>}
        {reviewer && <>
          <label>Workstation password<input type="password" autoComplete="off" ref={password}/></label>
          <button onClick={()=>void run(async()=>{
            const passwordValue=password.current?.value;if(password.current)password.current.value="";
            await send("/lab-booking/labs/"+lab+"/session/confirm",{password:passwordValue});
            setInfo("Workstation password confirmed.");
          })}>Confirm workstation session</button>
          {item.stage==="REQUESTED" && button("ACCEPT","Accept correction request",valid)}
          {["REQUESTED","SUBMITTED"].includes(item.stage) && button("CLARIFY","Request clarification",valid)}
          {item.category!=="IDENTITY_INCIDENT" && ["REQUESTED","ACCEPTED","SUBMITTED","APPROVED","PREPARED"].includes(item.stage) && button("REJECT","Reject request",valid)}
          {item.stage==="ACCEPTED" && recall && button("WITHDRAW","Confirm report withdrawal",valid)}
          {item.stage==="SUBMITTED" && button("APPROVE","Revalidate QC and approve amendment",valid)}
          {["APPROVED","PREPARED"].includes(item.stage) && button("PREPARE","Prepare amended PDF")}
          {prepared && <><iframe title="Amended report preview" className="h-96 w-full" src={prepared.url}/>
            {button("RELEASE","Sign and publish amendment",unlocked)}</>}
        </>}
      </>}
    </>}
    {info && <p role="status">{info}</p>}
  </fieldset>;
}
