import { useState } from "react";
import { Card } from "@/components/ui/Card";
import { apiFetch } from "@/lib/api/client";
import { branchPath, message, send } from "@/lib/api/appointments";

export function ClinicalAdministration({lab}:{lab:string}){
  const [site,setSite]=useState(""),[notice,setNotice]=useState(""),[busy,setBusy]=useState(false);
  const [handoff,setHandoff]=useState(""),[counts,setCounts]=useState<Record<string,string|number>|null>(null);
  const base=branchPath(lab,site);
  async function action(fn:()=>Promise<string>){setBusy(true);setNotice("");try{setNotice(await fn());}catch(e){setNotice(message(e));}finally{setBusy(false);}}
  return <Card title="Clinical administration"><label>Managing branch UUID<input value={site} onChange={e=>{setSite(e.target.value);setCounts(null);setHandoff("");}}/></label>
    <fieldset className="grid gap-4" disabled={busy || !site}>
      <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);e.currentTarget.reset();void action(async()=>{
        await send("/lab-booking/labs/"+lab+"/session/confirm",{password:f.get("password")});return "Session confirmed.";});}}>
        <label>Confirm account password<input type="password" required name="password"/></label><button>Confirm session</button>
      </form>
      <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void action(async()=>{
        const proof=JSON.parse(String(f.get("proof")));
        const key=await send<{id:string}>(base+"/signing-keys",{...proof,previous_key_id:f.get("previous")||null});
        return "Enrolled signing key "+key.id;});}}>
        <label>Pathologist public enrollment proof<textarea required name="proof"/></label>
        <label>Previous key ID for rotation<input name="previous"/></label><button>Enroll signing key</button>
      </form>
      <form onSubmit={e=>{e.preventDefault();const id=new FormData(e.currentTarget).get("key");void action(async()=>{
        await send(base+"/signing-keys/"+id+"/revoke",{});return "Signing key revoked.";});}}>
        <label>Signing key ID to revoke<input required name="key"/></label><button>Revoke signing key</button>
      </form>
      <form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void action(async()=>{
        const r=await send<{id:string}>(base+"/handoffs",{order:f.get("order"),receiving_site:f.get("receive"),worker:f.get("worker"),
          expires:new Date(String(f.get("expires"))).toISOString(),purpose:f.get("purpose")});setHandoff(r.id);return "Handoff proposed.";});}}>
        <label>Order UUID<input required name="order"/></label><label>Receiving branch UUID<input required name="receive"/></label>
        <label>Assigned worker UUID<input required name="worker"/></label><label>Handoff expiry<input type="datetime-local" required name="expires"/></label>
        <label>Purpose<select name="purpose"><option>PROCESS</option><option>VERIFY</option></select></label><button>Propose handoff</button>
      </form>
      <label>Receiving handoff UUID<input value={handoff} onChange={e=>setHandoff(e.target.value)}/></label>
      <button disabled={!handoff} onClick={()=>void action(async()=>{await send(base+"/handoffs/"+handoff+"/accept",{});return "Handoff accepted.";})}>Accept handoff at this branch</button>
      <button onClick={()=>void action(async()=>{const r=await apiFetch<{status:string;at?:string;metrics?:Record<string,string|number>}>(base+"/booking-statistics");
        setCounts(r.metrics??null);return r.at?"Published "+new Date(r.at).toLocaleString():"No published booking statistics.";})}>View published booking statistics</button>
      {counts && <dl>{Object.entries(counts).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>}
    </fieldset>{notice && <p role="status">{notice}</p>}</Card>;
}

