"use client";
import {useEffect,useRef,useState} from "react";
import {apiFetch,getApiErrorMessage} from "@/lib/api";

export default function BookingPage() {
  const [labs,setLabs]=useState<{id:string;name:string}[]>([]);
  const [lab,setLab]=useState("");
  const [tests,setTests]=useState<{code:string;name:string;price:number}[]>([]);
  const [codes,setCodes]=useState<string[]>([]);
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState("");
  const request=useRef("");
  useEffect(()=>{(async()=>{const r=await apiFetch("/patients/sharing-laboratories");if(!r.ok)throw Error(await getApiErrorMessage(r));setLabs(await r.json());})().catch(e=>setMessage(e.message));},[]);
  useEffect(()=>{let current=true;setTests([]);setCodes([]);request.current="";if(lab)(async()=>{const r=await apiFetch("/patients/me/booking/"+lab);if(!r.ok)throw Error(await getApiErrorMessage(r));const data=await r.json();if(current)setTests(data);})().catch(e=>{if(current)setMessage(e.message);});return()=>{current=false;};},[lab]);
  async function book() {
    setBusy(true);setMessage("");request.current ||= crypto.randomUUID();
    try{const r=await apiFetch("/patients/me/booking/"+lab,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({request_id:request.current,test_codes:codes})});
      if(!r.ok)throw Error(await getApiErrorMessage(r));const order=await r.json();setMessage("Booking confirmed · "+order.order_number);setCodes([]);request.current="";
    } catch(e){setMessage(e instanceof Error?e.message:"Booking failed.");}finally{setBusy(false);}
  }
  return <main className="space-y-5 rounded-2xl border bg-white p-6"><h1 className="text-3xl font-semibold">Book laboratory tests</h1>
    <label className="block">Laboratory <select className="rounded border p-2" disabled={busy} value={lab} onChange={e=>{setLab(e.target.value);setMessage("");}}><option value="">Select laboratory</option>{labs.map(l=><option key={l.id} value={l.id}>{l.name}</option>)}</select></label>
    {tests.map(t=><label key={t.code} className="block"><input type="checkbox" disabled={busy} checked={codes.includes(t.code)} onChange={e=>{request.current="";setCodes(e.target.checked?[...codes,t.code]:codes.filter(c=>c!==t.code));}}/> {t.name} · ₹{t.price}</label>)}
    <button className="rounded-lg bg-teal-700 px-4 py-2 text-white disabled:opacity-50" disabled={busy||!codes.length} onClick={book}>Confirm booking</button>
    {message&&<p role="status">{message}</p>}</main>;
}
