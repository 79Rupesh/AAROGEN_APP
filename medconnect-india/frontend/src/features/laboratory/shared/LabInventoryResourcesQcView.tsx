"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, endpoints, getApiErrorMessage } from "@/lib/api";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { LabModuleHeader } from "./LabModuleHeader";
import { DataTable, EmptyState, ErrorState, LoadingSkeleton } from "@/components/ui";

export function LabInventoryView({ roleTitle, baseHref }: { roleTitle: string; baseHref: string }) {
  const { activeLab, reagents, isLoading, error, refresh } = useLaboratoryData({ reagents: true });
  const [feedback,setFeedback]=useState("");
  const [busy,setBusy]=useState(false);
  async function stock(event:React.FormEvent<HTMLFormElement>, lot:boolean){
    event.preventDefault();if(!activeLab || busy)return;const form=event.currentTarget;const data=Object.fromEntries(new FormData(form));setBusy(true);
    try{const base="/laboratories/"+activeLab.laboratory_id+"/reagents";const url=lot?base+"/"+data.reagent+"/lots":base;delete data.reagent;
      const r=await apiFetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});if(!r.ok)throw Error(await getApiErrorMessage(r));form.reset();await refresh();setFeedback(lot?"Stock received.":"Reagent created.");
    }catch(e){setFeedback(e instanceof Error?e.message:"Could not save inventory.");}finally{setBusy(false);}
  }
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Reagent & Consumable Inventory"
        subtitle="Tenant-isolated reagent stock quantities, lot numbers, and low-stock visibility."
        currentPage="Inventory"
        labName={activeLab?.laboratory_name}
      />
      {activeLab?.role==="LAB_ADMIN" && <details className="rounded-xl border bg-white p-5"><summary>Manage reagents and receive stock</summary>
        <form onSubmit={e=>stock(e,false)} className="mt-3 grid gap-2 sm:grid-cols-2">{[["catalog_number","Catalog number"],["name","Reagent name"],["department","Department"],["unit","Unit"]].map(([key,label])=><label key={key}>{label}<input required className="block w-full rounded border p-2" name={key}/></label>)}
          <label>Minimum stock<input required className="block border p-2" type="number" step="any" min="0" name="minimum_threshold"/></label><button disabled={busy}>Create reagent</button></form>
        {reagents.length>0&&<form onSubmit={e=>stock(e,true)} className="mt-6 grid gap-2 sm:grid-cols-2"><label>Reagent <select name="reagent">{reagents.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select></label>
          <label>Lot number <input required className="border" name="lot_number"/></label><label>Expiry date <input required type="date" name="expiry_date"/></label><label>Quantity received <input className="border" required type="number" step="any" min="0.000001" name="quantity_received"/></label><button disabled={busy}>Receive stock</button></form>}</details>}
      {feedback&&<p role="status">{feedback}</p>}
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load reagents" message={error} onRetry={refresh} />
      ) : reagents.length === 0 ? (
        <EmptyState title="No Reagents Recorded" description="Reagents and stock lots added for this laboratory will appear here." />
      ) : (
        <DataTable
          rows={reagents}
          rowKey={(r) => r.id}
          columns={[
            { key: "name", header: "Reagent", render: (r) => <span className="font-bold text-[#123D50]">{r.name}</span> },
            { key: "lot", header: "Lot Number", render: (r) => <code className="font-mono text-xs">{r.lots.map(l => l.lot_number).join(", ") || "—"}</code> },
            { key: "qty", header: "Remaining", render: (r) => r.current_stock },
            { key: "unit", header: "Unit", render: (r) => r.unit },
          ]}
        />
      )}
    </div>
  );
}

export function LabResourcesView({ roleTitle, baseHref }: { roleTitle: string; baseHref: string }) {
  const { activeLab, resources, isLoading, error, refresh } = useLaboratoryData({ resources: true });
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Equipment & Analyzers"
        subtitle="Laboratory analyzers, instruments, and operational availability."
        currentPage="Equipment"
        labName={activeLab?.laboratory_name}
      />
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load equipment" message={error} onRetry={refresh} />
      ) : resources.length === 0 ? (
        <EmptyState title="No Equipment Registered" description="Laboratory analyzers and instruments configured for this tenant will appear here." />
      ) : (
        <DataTable
          rows={resources}
          rowKey={(res) => res.id}
          columns={[
            { key: "name", header: "Equipment Name", render: (res) => <span className="font-bold text-[#123D50]">{res.name}</span> },
            { key: "type", header: "Type", render: (res) => res.resource_type },
          ]}
        />
      )}
    </div>
  );
}

export function LabQcView({ roleTitle, baseHref }: { roleTitle: string; baseHref: string }) {
  const { activeLab, qcLots, isLoading, error, refresh } = useLaboratoryData({ qcLots: true });
  const [message, setMessage] = useState("");
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const field = "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm";
  const [trendLot,setTrendLot]=useState("");
  const [trend,setTrend]=useState<{id:string;z_score:number;observed_value:number;run_timestamp:string}[]>([]);
  const [revision,setRevision]=useState(0);
  const trendId=trendLot || qcLots[0]?.id;
  const labId=activeLab?.laboratory_id;
  useEffect(()=>{
    let current=true;
    if(labId && trendId)(async()=>{
      const r=await apiFetch(endpoints.laboratories.qcLotRuns(labId,trendId));
      if(!r.ok)throw Error(await getApiErrorMessage(r));
      const rows=await r.json();if(current)setTrend(rows.slice(-30));
    })().catch(e=>{if(current){setTrend([]);setFailure(e.message);}});
    return()=>{current=false;};
  },[labId,trendId,revision]);
  const span=Math.max(3, ...trend.map(point=>Math.abs(Number(point.z_score))));
  const y=(z:number)=>76-(Number(z)/span)*60;
  const x=(index:number)=>42+index*494/Math.max(1,trend.length-1);
  const canManage = activeLab?.role === "LAB_ADMIN";

  async function submit(event: React.FormEvent<HTMLFormElement>, kind: "lot" | "run") {
    event.preventDefault();
    if (!activeLab || !canManage || busy) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    const payload = Object.fromEntries(values);
    const body = kind === "lot"
      ? { ...payload, target_mean: Number(values.get("target_mean")), target_sd: Number(values.get("target_sd")) }
      : { ...payload, observed_value: Number(values.get("observed_value")) };
    setBusy(true);
    setMessage("");
    setFailure("");
    try {
      const id = activeLab.laboratory_id;
      const url = kind === "lot" ? endpoints.laboratories.qcLots(id) : endpoints.laboratories.qcRuns(id);
      const response = await apiFetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!response.ok) throw new Error(await getApiErrorMessage(response));
      const saved = await response.json();
      setMessage(kind === "lot" ? "Control lot registered." : ["Run saved", saved.status, saved.violated_rules].filter(Boolean).join(" · "));
      form.reset();
      if (kind === "lot") await refresh();
      else {setTrendLot(String(values.get("qc_lot_id")));setRevision(n=>n+1);}
    } catch (cause) {
      setFailure(cause instanceof Error ? cause.message : "Unable to save the QC record.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Quality Control (Westgard QC)"
        subtitle="Configured QC lots, target means, and standard deviation thresholds."
        currentPage="Quality Control"
        labName={activeLab?.laboratory_name}
      />
      {message && <p role="status" className="text-sm text-[#123D50]">{message}</p>}
      {failure && <p role="alert" className="text-sm text-rose-700">{failure}</p>}
      {qcLots.length>0 && <section className="rounded-xl border bg-white p-5"><h2 className="font-bold">Levey–Jennings chart</h2>
        <label>Control lot <select value={trendId} onChange={e=>setTrendLot(e.target.value)}>{qcLots.map(q=><option key={q.id} value={q.id}>{q.lot_number} · {q.parameter_code}</option>)}</select></label>
        {trend.length ? <svg viewBox="0 0 560 165" role="img" aria-label="Last 30 control observations in standard deviations from the target mean" className="w-full max-w-3xl">
          {[-3,-2,-1,0,1,2,3].map(n=><g key={n}><line x1={40} x2={540} y1={y(n)} y2={y(n)} stroke={n===0?"#475569":"#cbd5e1"}/><text x={4} y={y(n)+3} fontSize={9}>{n} SD</text></g>)}
          <polyline fill="none" stroke="#087E8B" strokeWidth={2} points={trend.map((t,i)=>[x(i),y(t.z_score)].join(",")).join(" ")}/>
          {trend.map((t,i)=><circle key={t.id} cx={x(i)} cy={y(t.z_score)} r={3} fill="#087E8B"><title>{new Date(t.run_timestamp).toLocaleString()} · {t.observed_value} · {t.z_score} SD</title></circle>)}
          <text x={40} y={160} fontSize={9}>{new Date(trend[0].run_timestamp).toLocaleDateString()}</text><text x={540} y={160} textAnchor="end" fontSize={9}>{new Date(trend[trend.length-1].run_timestamp).toLocaleDateString()}</text>
        </svg> : <p>No QC runs for this lot.</p>}</section>}
      {canManage && <div className="grid gap-4 lg:grid-cols-2">
        <details className="rounded-2xl bg-white border p-5">
          <summary className="cursor-pointer text-sm font-bold">Register control lot</summary>
          <form onSubmit={event => submit(event, "lot")} className="mt-4 grid gap-3 sm:grid-cols-2 text-xs">
            {([["analyzer_serial", "Analyzer serial"], ["parameter_code", "Parameter code"], ["lot_number", "Lot number"],
              ["unit", "Unit"], ["target_mean", "Target mean"], ["target_sd", "Target standard deviation"]] as const).map(([name, label]) =>
              <label key={name}>{label}<input name={name} className={field} required type={name.startsWith("target_") ? "number" : "text"} step="any" /></label>)}
            <label>Control level<select name="control_level" className={field}><option>LOW</option><option>NORMAL</option><option>HIGH</option></select></label>
            <button disabled={busy} className="self-end rounded-lg bg-[#087E8B] p-2.5 text-white">Register lot</button>
          </form>
        </details>
        {qcLots.length > 0 && <form onSubmit={event => submit(event, "run")} className="rounded-2xl bg-white border p-5 space-y-3 text-xs">
          <h2 className="text-sm font-bold">Record a QC run</h2>
          <label className="block">Control lot<select name="qc_lot_id" className={field} required>{qcLots.filter(lot => lot.is_active).map(lot =>
            <option key={lot.id} value={lot.id}>{lot.lot_number} · {lot.parameter_code}</option>)}</select></label>
          <label className="block">Observed value<input required type="number" step="any" name="observed_value" className={field} /></label>
          <button disabled={busy} className="rounded-lg bg-[#087E8B] px-4 py-2 text-white">Save and evaluate</button>
        </form>}
      </div>}
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load QC lots" message={error} onRetry={refresh} />
      ) : qcLots.length === 0 ? (
        <EmptyState title="No QC Lots Configured" description="Registered control materials and their target values appear here." />
      ) : (
        <DataTable
          rows={qcLots}
          rowKey={(q) => q.id}
          columns={[
            { key: "analyte", header: "Analyte Code", render: (q) => <code className="font-mono font-bold text-[#123D50]">{q.parameter_code}</code> },
            { key: "lot", header: "Lot Number", render: (q) => <code className="font-mono text-xs">{q.lot_number}</code> },
            { key: "mean", header: "Target Mean", render: (q) => q.target_mean },
            { key: "sd", header: "SD", render: (q) => q.target_sd },
          ]}
        />
      )}
    </div>
  );
}
