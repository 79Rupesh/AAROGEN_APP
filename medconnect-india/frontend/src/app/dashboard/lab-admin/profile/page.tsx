"use client";
import {useState,useEffect} from "react";
import {useAuth} from "@/lib/auth-context";
import {apiFetch,getApiErrorMessage} from "@/lib/api";
type Info={name:string;code:string;license:string;billing:{invoices:number;billed:number;discounts:number;tax:number};tests:{parameter_code:string;count:number}[];audit:{id:string;created_at:string;event_type:string;actor:string}[]};
export default function Operations(){
 const {user}=useAuth();const lab=user?.memberships.find(m=>m.is_active&&m.role==="LAB_ADMIN");const [data,setData]=useState<Info|null>(null);
 const [day,setDay]=useState(()=>new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Kolkata"}).format(new Date()));const [page,setPage]=useState(1);const [error,setError]=useState("");
 useEffect(()=>{let current=true;if(lab)(async()=>{const r=await apiFetch("/laboratories/"+lab.laboratory_id+"/operations?day="+day+"&page="+page);if(!r.ok)throw Error(await getApiErrorMessage(r));const d=await r.json();if(current){setData(d);setError("");}})().catch(e=>{if(current)setError(e.message);});return()=>{current=false;};},[day,page,lab]);
 return <main className="space-y-5"><h1 className="text-3xl font-bold">Laboratory operations</h1><label>Reporting date (India) <input type="date" value={day} onChange={e=>{if(e.target.value){setDay(e.target.value);setPage(1);}}}/></label>
 {error&&<p role="alert">{error}</p>}{data&&<><section className="rounded-xl border bg-white p-4"><h2>{data.name}</h2><p>{data.code} · License {data.license}</p></section>
 <section className="rounded-xl border bg-white p-4"><h2 className="font-bold">Billing and test activity</h2><p>{data.billing.invoices} invoices · Billed ₹{data.billing.billed} · Discount ₹{data.billing.discounts} · Tax ₹{data.billing.tax}</p>
 {data.tests.map(row=><p key={row.parameter_code}>{row.parameter_code} · {row.count} ordered results</p>)}</section>
 <section className="rounded-xl border bg-white p-4"><h2 className="font-bold">Audit log</h2>{data.audit.map(row=><p key={row.id}>{new Date(row.created_at).toLocaleTimeString()} · {row.event_type.replaceAll("_"," ")} · {row.actor||"System"}</p>)}
 <button disabled={page===1} onClick={()=>setPage(page-1)}>Previous</button> · Page {page} · <button disabled={data.audit.length<50} onClick={()=>setPage(page+1)}>Next</button></section></>}</main>;
}
