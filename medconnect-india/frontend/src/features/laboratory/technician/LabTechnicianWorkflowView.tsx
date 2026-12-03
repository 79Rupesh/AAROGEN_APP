"use client";

import React, { useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { FileInput, PackageCheck } from "lucide-react";

export function LabTechnicianWorkflowView({
  mode,
}: {
  mode: "SAMPLE_RECEIVING" | "RESULT_ENTRY";
}) {
  const { activeLab, labId } = useLaboratoryData();
  const [barcode, setBarcode] = useState("");
  const [paramCode, setParamCode] = useState("");
  const [rawValue, setRawValue] = useState("");
  const [unit, setUnit] = useState("");
  const [refRange, setRefRange] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  async function handleReceiveSample(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !barcode.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      const res = await laboratoryService.collectSample(labId, barcode);
      setMsg({ type: "success", text: res.message || `Sample ${barcode.trim()} verified & received.` });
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
      await laboratoryService.ingestResult(labId, {
        barcode: barcode.trim(),
        parameter_code: paramCode.trim().toUpperCase(),
        raw_value: rawValue.trim(),
        unit: unit.trim() || undefined,
        reference_range: refRange.trim() || undefined,
      });
      setMsg({
        type: "success",
        text: "Result submitted for Pathologist review. Technicians cannot approve or digitally sign final reports.",
      });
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
        </form>
      ) : (
        <form onSubmit={handleIngestResult} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <FileInput className="w-4 h-4 text-[#087E8B]" />
            Enter Test Result (Requires Pathologist Verification)
          </div>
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
              value={refRange}
              onChange={(e) => setRefRange(e.target.value)}
              placeholder="Ref Range (optional)"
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
    </div>
  );
}
