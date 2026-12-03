"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { Truck } from "lucide-react";

export function PrintingDeliveriesView() {
  const [jobId, setJobId] = useState("");
  const [courier, setCourier] = useState("");
  const [trackingNo, setTrackingNo] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (!jobId.trim() || !courier.trim() || !trackingNo.trim()) {
      setNotice("Job ID, Courier, and Tracking Number are required.");
      return;
    }
    setNotice(
      "Dispatch details validated locally. Recording dispatches requires POST /api/v1/printing-partners/deliveries."
    );
  }

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Delivery Management"
        subtitle="Manage print dispatches, courier tracking numbers, and delivery confirmations."
        currentPage="Deliveries"
      />

      <UnavailableBanner
        title="Printing Delivery APIs Pending"
        detail="Deliveries are never marked complete without confirmation and no simulated courier tracking is shown."
        requirement="GET / POST / PATCH /api/v1/printing-partners/deliveries"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <Truck className="w-4 h-4 text-[#087E8B]" />
          Dispatch Update Form (Validation Preview)
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            type="text"
            required
            value={jobId}
            onChange={(e) => setJobId(e.target.value)}
            placeholder="Print Job ID *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <input
            type="text"
            required
            value={courier}
            onChange={(e) => setCourier(e.target.value)}
            placeholder="Courier / Dispatch Partner *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="text"
            required
            value={trackingNo}
            onChange={(e) => setTrackingNo(e.target.value)}
            placeholder="Tracking Reference *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Dispatch Details
        </button>
      </form>

      <EmptyState
        title="No Delivery Records"
        description="Dispatched print jobs and proof-of-delivery logs will appear here."
      />
    </div>
  );
}
