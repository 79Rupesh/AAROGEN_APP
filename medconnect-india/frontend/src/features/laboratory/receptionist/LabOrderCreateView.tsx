"use client";

import React, { useEffect, useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { LoadingSkeleton } from "@/components/ui";
import { Barcode, ClipboardPlus } from "lucide-react";

export function LabOrderCreateView({
  roleTitle,
  baseHref,
}: {
  roleTitle: string;
  baseHref: string;
}) {
  const { activeLab, labId, patients, catalog, isLoading } = useLaboratoryData({ patients: true, catalog: true });
  const [patientRecordId, setPatientRecordId] = useState("");
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [barcode, setBarcode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (patients.length > 0 && !patientRecordId) setPatientRecordId(patients[0].id);
  }, [patients, patientRecordId]);

  function toggleCode(code: string) {
    setSelectedCodes((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  }

  async function handleCreateOrder(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !patientRecordId || selectedCodes.length === 0) {
      setMsg({ type: "error", text: "Select a patient MRN and at least one test from the catalog." });
      return;
    }
    setSubmitting(true);
    setMsg(null);
    try {
      const res = await laboratoryService.createOrder(labId, {
        lab_patient_record_id: patientRecordId,
        test_codes: selectedCodes,
      });
      setMsg({
        type: "success",
        text: `Order ${res.order_number} created. Order ID ${res.id}. Sample barcodes: ${res.samples.map(s => s.barcode).join(", ")}`,
      });
      setBarcode(res.samples[0]?.barcode ?? "");
      setSelectedCodes([]);
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Order creation failed." });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCollectSample(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !barcode.trim()) return;
    setSubmitting(true);
    setMsg(null);
    try {
      const res = await laboratoryService.collectSample(labId, barcode);
      setMsg({
        type: "success",
        text: res.message || `Sample barcode ${barcode.trim()} recorded as collected.`,
      });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Sample collection failed." });
    } finally {
      setSubmitting(false);
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Order Creation & Sample Collection"
        subtitle="Create diagnostic test orders from the live catalog and record specimen barcode collection."
        currentPage="Orders & Collection"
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleCreateOrder} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <ClipboardPlus className="w-4 h-4 text-[#087E8B]" />
            Create Test Order
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Registered Lab Patient (MRN)</label>
            <select
              value={patientRecordId}
              onChange={(e) => setPatientRecordId(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
            >
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.lab_mrn} {p.blood_group ? `(${p.blood_group})` : ""}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <div className="text-xs font-semibold text-[#123D50]">Select Tests</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-56 overflow-y-auto">
              {catalog.map((t) => (
                <label
                  key={t.id}
                  className={`p-2.5 rounded-xl border text-xs flex items-start gap-2 cursor-pointer ${
                    selectedCodes.includes(t.code) ? "bg-[#E1EEF4] border-[#087E8B]" : "bg-[#F3F8FA] border-slate-200"
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={selectedCodes.includes(t.code)}
                    onChange={() => toggleCode(t.code)}
                    className="mt-0.5"
                  />
                  <div>
                    <div className="font-bold text-[#123D50]">{t.name}</div>
                    <div className="text-[11px] text-[#647782]">
                      {t.code} &bull; ₹{t.price}
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {submitting ? "Submitting..." : "Confirm & Create Order"}
          </button>
        </form>

        <form onSubmit={handleCollectSample} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <Barcode className="w-4 h-4 text-[#087E8B]" />
            Record Sample Collection (Barcode)
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Sample Barcode</label>
            <input
              type="text"
              required
              value={barcode}
              onChange={(e) => setBarcode(e.target.value)}
              placeholder="Scan or enter sample barcode"
              className="w-full px-3 py-2.5 rounded-xl border border-slate-300 font-mono text-xs"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="px-5 py-2.5 rounded-xl bg-[#123D50] hover:bg-[#0D2F3F] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {submitting ? "Recording..." : "Mark Sample Collected"}
          </button>
        </form>
      </div>
    </div>
  );
}
