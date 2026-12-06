"use client";
import {useEffect,useState} from "react";
import {useAuth} from "@/lib/auth-context";
import {apiFetch,getApiErrorMessage} from "@/lib/api";

interface EventRow {id:string;created_at?:string;order_number:string;parameter?:string;barcode?:string;status?:string;acknowledged?:boolean}
export function LabNotificationFeed({role}:{role:string}){
  const {user}=useAuth();const lab=user?.memberships.find(m=>m.is_active&&m.role===role);
  const reception=role==="RECEPTIONIST";const base="/laboratories/"+lab?.laboratory_id;
  const [rows,setRows]=useState<EventRow[]>([]);const [error,setError]=useState("");const [revision,refresh]=useState(0);
  useEffect(()=>{if(!lab)return;let active=true;(async()=>{const r=await apiFetch(base+(reception?"/samples":"/critical-alerts"));if(!r.ok)throw Error(await getApiErrorMessage(r));const data=await r.json();
    if(active){setRows(reception?data.items.filter((row:EventRow)=>row.status==="ORDERED"||row.status==="REJECTED"):data);setError("");}})().catch(e=>{if(active)setError(e.message);});
    return()=>{active=false;};},[base,lab,reception,revision]);
  return <main className="space-y-4"><h1 className="text-2xl font-bold">{reception?"Collection queue":"Critical value alerts"}</h1><button onClick={()=>refresh(n=>n+1)}>Refresh</button>
    {error&&<p role="alert">{error}</p>}{!error&&!rows.length&&<p>No items to show.</p>}{rows.map(r=><article className="rounded-xl border bg-white p-4" key={r.id}><b>{r.order_number} · {r.parameter||r.barcode}</b>
    <p>{r.created_at?new Date(r.created_at).toLocaleString():r.status}</p>{!reception&&(r.acknowledged?"Acknowledged":<button className="text-teal-700 underline" onClick={async()=>{try{const result=await apiFetch(base+"/critical-alerts/"+r.id+"/acknowledge",{method:"POST"});if(!result.ok)throw Error(await getApiErrorMessage(result));refresh(n=>n+1);}catch(e){setError(e instanceof Error?e.message:"Could not acknowledge alert.");}}}>Acknowledge</button>)}</article>)}</main>;
}
