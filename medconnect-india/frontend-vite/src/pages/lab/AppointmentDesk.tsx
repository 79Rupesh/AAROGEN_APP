import { useEffect, useRef, useState } from "react";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { apiFetch } from "@/lib/api/client";
import { amount, appointments, branchPath, localTime, message, send } from "@/lib/api/appointments";
import type { Appointment } from "@/lib/api/appointments";
import { useActiveLab } from "./labUtils";

interface StaffSite {site: string; branch: string; reception: boolean; owner: boolean}
interface Workflow { invoice_id: string | null; due: string; payment_status: string; samples: {barcode: string; status: string}[] }
const field = "ml-2 rounded border border-aarogen-border p-2";
function DeskItem({row, saved}: {row: Appointment; saved: (b: Appointment) => void}) {
  const [health,setHealth] = useState("");
  const [flow,setFlow] = useState<Workflow | null>(null);
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  const [paid,setPaid] = useState("");
  const [mode,setMode] = useState("CASH");
  const [collector,setCollector] = useState("");
  const request = useRef({value:"",key:""});
  const path = branchPath(row.lab,row.site)+"/bookings/"+row.id;
  async function act(kind: string, data?: unknown) {
    setError(""); setBusy(true);
    try {
      if(kind === "check-in") saved(await send<Appointment>(path+"/check-in",{health_id:health}));
      else if(kind === "no-show") saved(await send<Appointment>(path+"/no-show",{}));
      else if(kind.startsWith("collector/")) await apiFetch(path+"/"+kind,{method:"PUT"});
      else if(kind !== "workflow") await send(path+"/"+kind,data);
      setFlow(await apiFetch<Workflow>(path+"/workflow"));
    } catch(e) {setError(message(e));} finally {setBusy(false);}
  }
  return <li className="grid gap-2 py-4"><strong>{row.reference}</strong>
    <p>{localTime(row.starts,row.timezone)} · {row.status} · {row.method} · {amount(row.total)}</p>
    <p>{row.items.map(i => i.name+" "+amount(i.price)).join(", ")}</p>
    <fieldset disabled={busy} className="flex flex-wrap items-center gap-2">
      {row.status==="CONFIRMED" && row.method==="BRANCH" && <><label>Patient Health ID<input className={field} value={health} onChange={e=>setHealth(e.target.value)} /></label>
        <Button disabled={!health} onClick={()=>void act("check-in")}>Check in patient</Button></>}
      {row.status==="CONFIRMED" && row.method==="HOME" && <><label>Collector ID<input className={field} value={collector} onChange={e=>setCollector(e.target.value)} /></label>
        <Button disabled={!collector} onClick={()=>void act("collector/"+encodeURIComponent(collector))}>Assign collector</Button></>}
      {row.status==="CONFIRMED" && row.ends && Date.parse(row.ends)<=Date.now() &&
        <Button variant="outline" onClick={()=>void act("no-show")}>Record no-show</Button>}
      <Button variant="outline" onClick={()=>void act("workflow")}>Booking details</Button>
      {flow && <div className="w-full space-y-2"><p>Payment {flow.payment_status} · Due {amount(flow.due)}</p>
        {row.order_id && !flow.invoice_id && <Button onClick={()=>void act("invoice")}>Issue invoice</Button>}
        {flow.invoice_id && Number(flow.due)>0 && <><label>Payment amount<input className={field} type="number" step="0.01" min="0.01" value={paid} onChange={e=>setPaid(e.target.value)} /></label>
          <label>Payment mode<select className={field} value={mode} onChange={e=>setMode(e.target.value)}>{["CASH","CARD","UPI","BANK"].map(m=><option key={m}>{m}</option>)}</select></label>
          <Button disabled={Number(paid)<=0} onClick={()=>{const v=paid+" "+mode;if(request.current.value!==v) request.current={value:v,key:crypto.randomUUID()};
            void act("payment",{mode,amount:paid,request_id:request.current.key});}}>Record payment</Button></>}
        {flow.samples.map(s=><p key={s.barcode}>{s.barcode} · {s.status} {s.status==="ORDERED" && row.method==="BRANCH" &&
          <Button onClick={()=>void act("collect/"+s.barcode)}>Collect sample</Button>}</p>)}</div>}
    </fieldset>{error && <p role="alert">{error}</p>}</li>;
}

function Queue({lab,site}:{lab:string;site:string}) {
  const [ref,setRef] = useState("");
  const [card,setCard] = useState("");
  const [day,setDay] = useState("");
  const [status,setStatus] = useState("");
  const [query,setQuery] = useState("");
  const [rows,setRows] = useState<Appointment[]>([]);
  const [err,setErr] = useState("");
  const [tick,setTick] = useState(0);
  useEffect(()=>{const abort=new AbortController(); setErr(""); setRows([]);
    apiFetch<Appointment[]>(branchPath(lab,site)+"/queue?"+query,{signal:abort.signal})
      .then(r=>{if(!abort.signal.aborted)setRows(r);}).catch(e=>{if(!abort.signal.aborted)setErr(message(e));});
    return ()=>abort.abort();
  },[lab,site,query,tick]);
  return <><form className="flex flex-wrap items-end gap-3" onSubmit={e=>{e.preventDefault();
    const q=new URLSearchParams({reference:ref.trim(),health_id:card.trim(),status});if(day)q.set("day",day);setQuery(q.toString());setTick(t=>t+1);}}>
    <label>Booking reference<input className={field} value={ref} onChange={e=>setRef(e.target.value)} /></label>
    <label>Health ID search<input className={field} value={card} onChange={e=>setCard(e.target.value)} /></label>
    <label>Appointment date<input type="date" className={field} value={day} onChange={e=>setDay(e.target.value)} /></label>
    <label>Booking status<select className={field} value={status} onChange={e=>setStatus(e.target.value)}><option value="">All</option>
      {["CONFIRMED","CHECKED_IN","CANCELLED","NO_SHOW"].map(s=><option key={s}>{s}</option>)}</select></label>
    <Button type="submit">Search bookings</Button></form>
    {err && <p role="alert">{err}</p>}<ul className="divide-y">{rows.map(b=><DeskItem key={b.id} row={b} saved={next=>setRows(old=>old.map(x=>x.id===next.id?next:x))} />)}</ul>
    {!err && !rows.length && <p>No matching bookings.</p>}</>;
}

function Configuration({lab,site}:{lab:string;site:string}) {
  const [password,setPassword] = useState("");
  const [info,setInfo] = useState("");
  const [err,setErr] = useState("");
  const [busy,setBusy] = useState(false);
  const path=branchPath(lab,site);
  const [profile,setProfile] = useState<Record<string,string>>({});
  const [closed,setClosed]=useState(false);
  const [home,setHome]=useState(false);
  const [active,setActive]=useState(true);
  useEffect(()=>{const abort=new AbortController();
    apiFetch<Record<string,unknown>|null>(path+"/schedule",{signal:abort.signal}).then(p=>{
      if(!p || abort.signal.aborted)return;
      setProfile(Object.fromEntries(Object.entries(p).map(([k,v])=>[k,Array.isArray(v)?v.join(","):String(v??"")])));
      setClosed(Boolean(p.closed));
    }).catch(e=>{if(!abort.signal.aborted)setErr(message(e));}); return ()=>abort.abort();
  },[path]);
  const fields=(entries:[string,string,string?][])=>entries.map(([key,label,type])=><label className="grid gap-1" key={key}>{label}
    <input className={field} type={type || "text"} value={profile[key]??""} onChange={e=>setProfile(p=>({...p,[key]:e.target.value}))}/></label>);
  async function save(kind:"auth"|"schedule"|"offers") {
    setBusy(true);setInfo("");setErr("");
    const split=(k:string)=>(profile[k]??"").split(",").map(s=>s.trim()).filter(Boolean);
    try{
      if(kind==="auth") {await send(appointments+"/labs/"+lab+"/session/confirm",{password});setPassword("");}
      if(kind==="schedule") await send(path+"/schedule",{city:profile.city,district:profile.district,pin:profile.pin,address:profile.address,
        contact:profile.contact,email:profile.email||null,timezone:profile.timezone||"Asia/Kolkata",opens:profile.opens,closes:profile.closes,
        weekdays:split("weekdays").map(Number),holidays:split("holidays"),minutes:Number(profile.minutes),capacity:Number(profile.capacity),
        cutoff_minutes:Number(profile.cutoff_minutes),service_pins:split("service_pins"),collection_fee:profile.collection_fee||"0",
        closed,latitude:profile.latitude?Number(profile.latitude):null,longitude:profile.longitude?Number(profile.longitude):null},"PUT");
      if(kind==="offers") await send(path+"/offers",{code:profile.code,effective:profile.effective,price:profile.price,
        home,active,per_slot:profile.per_slot?Number(profile.per_slot):null,turnaround_hours:profile.turnaround_hours?Number(profile.turnaround_hours):null},"PUT");
      setInfo(kind==="auth"?"Identity confirmed for five minutes.":"Saved.");
    }catch(e){setErr(message(e));}finally{setBusy(false);}
  }
  return <fieldset disabled={busy} className="space-y-4"><label>Confirm account password<input className={field} type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} /></label>
    <Button onClick={()=>void save("auth")}>Confirm identity</Button>
    <details><summary>Branch hours and collection settings</summary><div className="grid gap-3 py-3 sm:grid-cols-2">
      {fields([["city","City"],["district","District"],["pin","PIN"],["address","Published address"],["contact","Published phone"],["email","Published email"],
        ["timezone","Time zone"],["latitude","Latitude"],["longitude","Longitude"],["weekdays","Working days (Monday 0 through Sunday 6, comma separated)"],
        ["opens","Opens","time"],["closes","Closes","time"],["minutes","Slot minutes","number"],["capacity","Appointments per slot","number"],
        ["cutoff_minutes","Booking cutoff in minutes","number"],["holidays","Holiday dates (YYYY-MM-DD, comma separated)"],
        ["service_pins","Home collection PINs (comma separated)"],["collection_fee","Collection fee"]])}
      <label><input type="checkbox" checked={closed} onChange={e=>setClosed(e.target.checked)}/> Temporarily closed</label>
      <Button onClick={()=>void save("schedule")}>Save branch settings</Button></div></details>
    <details><summary>Branch tests and packages</summary><div className="grid gap-3 py-3 sm:grid-cols-2">
      {fields([["code","Catalog code"],["effective","Effective date","date"],["price","Price"],["per_slot","Test capacity per slot"],["turnaround_hours","Turnaround in hours"]])}
      <label><input type="checkbox" checked={active} onChange={e=>setActive(e.target.checked)}/> Available</label>
      <label><input type="checkbox" checked={home} onChange={e=>setHome(e.target.checked)}/> Supports home collection</label>
      <Button onClick={()=>void save("offers")}>Save offering</Button></div></details>
    {info && <p role="status">{info}</p>}{err && <p role="alert">{err}</p>}</fieldset>;
}

export function AppointmentDesk() {
  const {labId}=useActiveLab(); const [sites,setSites]=useState<StaffSite[]>([]); const [site,setSite]=useState(""); const [err,setErr]=useState("");
  useEffect(()=>{const abort=new AbortController(); setSites([]);setSite("");setErr("");
    if(labId) apiFetch<StaffSite[]>(appointments+"/labs/"+labId+"/staff-sites",{signal:abort.signal}).then(s=>{
      if(!abort.signal.aborted){setSites(s);setSite(s[0]?.site??"");}}).catch(e=>{if(!abort.signal.aborted)setErr(message(e));});return ()=>abort.abort();
  },[labId]);
  const selected=sites.find(s=>s.site===site);
  return <Card title="Branch appointments"><label>Assigned branch<select className={field} value={site} onChange={e=>setSite(e.target.value)}>
    {sites.map(s=><option key={s.site} value={s.site}>{s.branch}</option>)}</select></label>
    {err && <p role="alert">{err}</p>}{!selected && !err && <p>No authorized branches.</p>}
    {selected?.reception && <Queue key={site} lab={labId} site={site}/>}
    {selected?.owner && <Configuration key={site} lab={labId} site={site}/>}
    {selected && !selected.reception && !selected.owner && <p>Your current mandate permits branch profile review. Booking controls require an additional grant.</p>}
  </Card>;
}
