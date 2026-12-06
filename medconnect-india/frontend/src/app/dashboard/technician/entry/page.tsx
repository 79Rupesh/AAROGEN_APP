"use client";
import {useCallback,useEffect,useState} from "react";
import {useAuth} from "@/lib/auth-context";
import {apiFetch,getApiErrorMessage} from "@/lib/api";

type Row={id:string;barcode:string;code:string;name:string;value:string;unit:string;status:string;flag:string;reference:{low?:number;high?:number}|null;remark:string;profile:string;department:string;pathologist:string};
type Sheet={name:string;order:string;mrn:string;health_id:string;dob:string;birth_year:number;gender:string;mobile:string;bill_date:string;referrer:string;items:Row[]};
export default function EntryPage(){
 const {user}=useAuth();const lab=user?.memberships.find(m=>m.is_active&&m.role==="TECHNICIAN");
 const [order,setOrder]=useState("");const [sheet,setSheet]=useState<Sheet|null>(null);const [message,setMessage]=useState("");const [busy,setBusy]=useState(false);const [bench,setBench]=useState("Pathology");
 const base="/laboratories/"+lab?.laboratory_id;useEffect(()=>setOrder(new URLSearchParams(location.search).get("order")||""),[]);
 const load=useCallback(async()=>{if(!lab||!order)return;const r=await apiFetch(base+"/orders/"+order+"/entry");if(!r.ok)throw Error(await getApiErrorMessage(r));setSheet(await r.json());},[base,order,lab]);
 useEffect(()=>{load().catch(e=>setMessage(e.message));},[load]);
 async function submit(e:React.FormEvent<HTMLFormElement>,row:Row){
   e.preventDefault();const f=new FormData(e.currentTarget);const value=String(f.get("value")||"").trim();const button=(e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement;
   const clear=button.value==="clear";const reason=String(f.get("reason")||"").trim();if(clear && reason.length<3){setMessage("Enter a reason to clear this draft.");return;}
   if(!clear&&!value){setMessage("Enter a result.");return;}setBusy(true);
   try{const r=await apiFetch(base+(clear?"/results/"+row.id+"/clear-draft":"/results/ingest"),{method:"POST",headers:{"Content-Type":"application/json"},
     body:JSON.stringify(clear?{reason}:{barcode:row.barcode,parameter_code:row.code,parameter_name:row.name,raw_value:value,numeric_value:Number.isFinite(Number(value))?Number(value):undefined,unit:String(f.get("unit")||"")||undefined,remark:f.get("remark")})});
     if(!r.ok)throw Error(await getApiErrorMessage(r));await load();setMessage(clear?"Draft cleared.":"Draft saved.");}catch(err){setMessage(err instanceof Error?err.message:"Could not save.");}finally{setBusy(false);}
 }
 return <main className="space-y-4"><h1 className="text-2xl font-bold">Diagnostic report entry</h1><p role="status">{message}</p>{sheet&&<>
 <section className="rounded-xl border bg-white p-4"><h2 className="font-bold">{sheet.name||sheet.mrn} · {sheet.order}</h2><p>UHID {sheet.health_id||"Unlinked"} · MRN {sheet.mrn}</p><p>{sheet.gender||"Sex unrecorded"} · Born {sheet.dob||sheet.birth_year||"unrecorded"} · {sheet.mobile||"Mobile unrecorded"}</p><p>Referrer {sheet.referrer||"Unrecorded"} · Bill date {sheet.bill_date?new Date(sheet.bill_date).toLocaleDateString():"Unbilled"}</p></section>
 <div className="flex gap-3">{["Pathology","Microbiology"].map(b=><button className="rounded border p-2" key={b} aria-pressed={bench===b} onClick={()=>setBench(b)}>{b}</button>)}</div>
 {sheet.items.filter(r=>bench==="Microbiology"?r.department?.toLowerCase().includes("micro"):!r.department?.toLowerCase().includes("micro")).map(r=><form key={[r.id,r.value,r.remark,r.status].join("|")} onSubmit={e=>submit(e,r)} className="space-y-3 rounded-xl border bg-white p-4">
 <h2 className="font-bold">{r.name} · {r.code}</h2><p>{r.department} · Profile {r.profile||"Individual test"} · {r.status} · {r.flag}</p><p>Reference {r.reference?.low??"—"} to {r.reference?.high??"—"} · Verified by {r.pathologist||"Pending"}</p>
 <fieldset disabled={busy||r.status!=="RAW_MACHINE_UNVERIFIED"} className="flex flex-wrap gap-3"><label>Result <input className="border" name="value" defaultValue={r.value==="PENDING"?"":r.value}/></label>
 {bench==="Microbiology"&&<label><input type="checkbox" onChange={e=>{const input=e.currentTarget.form?.elements.namedItem("value") as HTMLInputElement;if(input)input.value=e.target.checked?"Negative":"";}}/> Negative</label>}
 <label>Unit <input className="border" name="unit" defaultValue={r.unit||""}/></label><label>Remark <input className="border" name="remark" maxLength={500} defaultValue={r.remark||""}/></label><button value="save">Save draft</button>
 <label>Reason to clear <input className="border" name="reason" maxLength={200}/></label><button value="clear">Clear draft</button></fieldset></form>)}</>}</main>;
}
