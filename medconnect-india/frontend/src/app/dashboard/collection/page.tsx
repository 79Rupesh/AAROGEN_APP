"use client";
import { useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { laboratoryService } from "@/features/laboratory/services/laboratory.service";

export default function Collection(){
  const {user}=useAuth();const labs=user?.memberships.filter(m=>m.role==="PHLEBOTOMIST"&&m.is_active)||[];
  const [barcode,setBarcode]=useState("");const [message,setMessage]=useState("");const [busy,setBusy]=useState(false);
  return <ProtectedRoute requiredRole="PHLEBOTOMIST"><main className="space-y-4 rounded-xl bg-white p-6"><h1 className="text-2xl font-bold">Sample collection</h1>
    <form className="flex flex-wrap gap-4" onSubmit={async e=>{e.preventDefault();setBusy(true);const lab=String(new FormData(e.currentTarget).get("lab"));
      try{await laboratoryService.collectSample(lab,barcode);setMessage("Collected "+barcode);setBarcode("");}
      catch(err){setMessage(err instanceof Error?err.message:"Collection failed.");}finally{setBusy(false);}}}>
      <label>Laboratory <select required name="lab">{labs.map(m=><option key={m.laboratory_id} value={m.laboratory_id}>{m.laboratory_name}</option>)}</select></label>
      <label>Sample barcode <input required className="rounded border p-2" value={barcode} onChange={e=>setBarcode(e.target.value)}/></label>
      <button disabled={busy} className="rounded bg-teal-700 px-4 text-white">Record collection</button></form><p role="status">{message}</p>
  </main></ProtectedRoute>;
}
