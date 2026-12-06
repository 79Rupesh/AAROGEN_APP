"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {useAuth} from "@/lib/auth-context";
import {apiFetch,getApiErrorMessage} from "@/lib/api";

interface Report {id:string;order_id:string;order_number:string;patient:string;lab_mrn:string;pathologist:string;bill_date:string|null;signed_at:string;version:number;status:string;amendment_reason:string|null}
export default function ReportList(){
  const {user}=useAuth();const lab=user?.memberships.find(m=>m.is_active && m.role==="PATHOLOGIST");
  const [rows,setRows]=useState<Report[]>([]);const [params,setParams]=useState("");const [page,setPage]=useState(1);const [error,setError]=useState("");
  useEffect(()=>{let active=true;if(lab)(async()=>{const r=await apiFetch("/laboratories/"+lab.laboratory_id+"/released-reports?page="+page+"&"+params);
    if(!r.ok)throw Error(await getApiErrorMessage(r));const data=await r.json();if(active){setRows(data);setError("");}})().catch(e=>{if(active)setError(e.message);});return()=>{active=false;};},[lab,page,params]);
  return <main className="space-y-5"><h1 className="text-3xl font-semibold">Released pathology reports</h1>
    <form className="flex flex-wrap items-end gap-3" onSubmit={e=>{e.preventDefault();const p=new URLSearchParams();for(const [k,v] of new FormData(e.currentTarget))if(v)p.set(k,String(v));setPage(1);setParams(p.toString());}}>
      <label>Search <input className="rounded border p-2" name="q" placeholder="Patient, order, report or pathologist"/></label>
      <label>From <input type="date" name="since"/></label><label>To <input type="date" name="until"/></label><button className="rounded bg-teal-700 p-2 text-white">Search</button></form>
    {error&&<p role="alert">{error}</p>}{!rows.length&&!error&&<p>No released reports match this search.</p>}
    {rows.map(r=><details key={r.id} className="rounded-xl border bg-white p-4"><summary>{r.patient||r.lab_mrn} · {r.order_number} · Version {r.version} · {r.status}</summary>
    <p>Report {r.id} · Entry {r.order_id}</p><p>Bill date {r.bill_date?new Date(r.bill_date).toLocaleDateString():"Unbilled"}</p><p>{r.pathologist} · Modified {new Date(r.signed_at).toLocaleString()}</p>
    {r.amendment_reason&&<p>{r.amendment_reason}</p>}<Link className="text-teal-700 underline" href={"/dashboard/pathologist/digital-signature?order="+r.order_id+"&report="+r.id}>Prepare amendment</Link></details>)}
    <button disabled={page===1} onClick={()=>setPage(page-1)}>Previous</button> · Page {page} · <button disabled={rows.length<50} onClick={()=>setPage(page+1)}>Next</button></main>;
}
