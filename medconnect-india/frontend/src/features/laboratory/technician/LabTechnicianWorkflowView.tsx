"use client";

import { apiFetch, getApiErrorMessage } from "@/lib/api";
import React, { useEffect, useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { FileInput, PackageCheck } from "lucide-react";

export function LabTechnicianWorkflowView({
  mode,
}: {
  mode: "SAMPLE_RECEIVING" | "RESULT_ENTRY";
}) {
  const { activeLab, labId } = useLaboratoryData({});
  const [barcode, setBarcode] = useState("");
  const [paramCode, setParamCode] = useState("");
  const [remark,setRemark]=useState("");
  const [bench,setBench]=useState("Pathology");
  const [rawValue, setRawValue] = useState("");
  const [reason,setReason] = useState("");
  const [unit, setUnit] = useState("");
  const [paramName, setParamName] = useState("");
  const [reviewId, setReviewId] = useState("");
  useEffect(() => {
    const query = new URLSearchParams(window.location.search);
    setBarcode(query.get("barcode") || ""); setReviewId(query.get("result") || "");
  }, []);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  async function handleReceiveSample(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !barcode.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      await laboratoryService.receiveSample(labId, barcode);
      setMsg({ type: "success", text: `Sample ${barcode.trim()} verified & received.` });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Sample receiving failed." });
    } finally {
      setBusy(false);
    }
  }

  async function handleIngestResult(e: React.FormEvent) {
    e.preventDefault();
    if (!labId) return;
    setBusy(true);
    setMsg(null);
    try {
      const result = await laboratoryService.ingestResult(labId, {
        barcode: barcode.trim(),
        parameter_code: paramCode.trim().toUpperCase(),
        raw_value: rawValue.trim(), remark: remark.trim() || undefined,
        unit: unit.trim() || undefined,
        parameter_name: paramName.trim(),
        numeric_value: rawValue.trim() && Number.isFinite(Number(rawValue)) ? Number(rawValue) : undefined,
      });
      setMsg({
        type: "success",
        text: `Result saved. Result ID ${result.id}. Review it before pathologist verification.`,
      });
      setReviewId(String(result.id));
      setRawValue("");
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Result submission failed." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle="Technician"
        baseHref="/dashboard/technician"
        title={mode === "SAMPLE_RECEIVING" ? "Sample Receiving & Verification" : "Technician Result Entry"}
        subtitle={
          mode === "SAMPLE_RECEIVING"
            ? "Verify sample barcodes and record laboratory receipt."
            : "Enter raw analytical values for Pathologist clinical verification."
        }
        currentPage={mode === "SAMPLE_RECEIVING" ? "Sample Receiving" : "Result Entry"}
        labName={activeLab?.laboratory_name}
      />

      {msg && (
        <div
          className={`p-4 rounded-xl text-xs border ${
            msg.type === "success"
              ? "bg-emerald-50 border-emerald-200 text-emerald-900"
              : "bg-rose-50 border-rose-200 text-rose-900"
          }`}
        >
          {msg.text}
        </div>
      )}

      {mode === "SAMPLE_RECEIVING" ? (
        <form onSubmit={handleReceiveSample} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 max-w-xl">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <PackageCheck className="w-4 h-4 text-[#087E8B]" />
            Scan / Enter Sample Barcode
          </div>
          <input
            type="text"
            required
            value={barcode}
            onChange={(e) => setBarcode(e.target.value)}
            placeholder="e.g. BAR-98214-CBC"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Verifying..." : "Verify & Receive Sample"}
          </button>
          <label className="block text-sm">Reason for rejection<input className="mt-1 w-full rounded-lg border p-2" maxLength={255} value={reason} onChange={e=>setReason(e.target.value)} /></label>
          <button type="button" disabled={busy || reason.trim().length<3 || !barcode.trim()} className="rounded-lg border px-4 py-2" onClick={async()=>{
            setBusy(true);
            try {const r=await apiFetch("/laboratories/"+labId+"/samples/"+encodeURIComponent(barcode)+"/reject",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({reason:reason.trim()})});
              if(!r.ok)throw Error(await getApiErrorMessage(r));const saved=await r.json();setMsg({type:"success",text:"Rejected. Recollect using barcode "+saved.barcode});setReason("");}
            catch(e){setMsg({type:"error",text:e instanceof Error?e.message:"Rejection failed."});}finally{setBusy(false);}
          }}>Reject and request recollection</button>
        </form>
      ) : (
        <form onSubmit={handleIngestResult} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <FileInput className="w-4 h-4 text-[#087E8B]" />
            Enter Test Result (Requires Pathologist Verification)
          </div>
          <label>Bench <select value={bench} onChange={e=>setBench(e.target.value)}><option>Pathology</option><option>Microbiology</option></select></label>
          {bench==="Microbiology" && <label className="ml-4"><input type="checkbox" checked={rawValue==="Negative"} onChange={e=>setRawValue(e.target.checked?"Negative":"")}/> Negative result</label>}
          <label className="block">Result remark<input maxLength={500} className="block w-full rounded border p-2" value={remark} onChange={e=>setRemark(e.target.value)}/></label>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <input
              type="text"
              required
              value={barcode}
              onChange={(e) => setBarcode(e.target.value)}
              placeholder="Sample Barcode *"
              className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
            />
            <input
              type="text"
              required
              value={paramCode}
              onChange={(e) => setParamCode(e.target.value)}
              placeholder="Parameter (e.g. HGB) *"
              className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
            />
            <input
              type="text"
              required
              value={rawValue}
              onChange={(e) => setRawValue(e.target.value)}
              placeholder="Observed Value *"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
            <input
              type="text"
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              placeholder="Unit (e.g. g/dL)"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
            <input
              type="text"
              value={paramName}
              onChange={(e) => setParamName(e.target.value)}
              required placeholder="Parameter name *"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Submitting..." : "Submit Result for Review"}
          </button>
        </form>
      )}
      {mode === "RESULT_ENTRY" && <form className="space-y-3 rounded-2xl border bg-white p-6" onSubmit={async (e) => {
        e.preventDefault();
        if (!labId) return;
        setBusy(true);
        try {
          await laboratoryService.reviewResult(labId, reviewId.trim());
          setMsg({ type: "success", text: `Result ${reviewId} reviewed. It is ready for pathologist verification.` });
          setReviewId("");
        } catch (err) {
          setMsg({ type: "error", text: err instanceof Error ? err.message : "Unable to review result." });
        } finally { setBusy(false); }
      }}>
        <label className="block font-medium">Review a recorded result
          <input required value={reviewId} onChange={e => setReviewId(e.target.value)} placeholder="Result UUID" className="mt-2 block w-full rounded-lg border p-2" />
        </label>
        <button disabled={busy} className="rounded-lg bg-teal-700 px-4 py-2 text-white">Confirm technician review</button>
      </form>}
    </div>
  );
}
