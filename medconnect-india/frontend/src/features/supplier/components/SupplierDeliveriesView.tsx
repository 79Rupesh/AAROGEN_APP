"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { Truck } from "lucide-react";

export function SupplierDeliveriesView() {
  const [orderId, setOrderId] = useState("");
  const [carrier, setCarrier] = useState("");
  const [trackingNo, setTrackingNo] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (!orderId.trim() || !carrier.trim() || !trackingNo.trim()) {
      setNotice("Order ID, Carrier/Transport, and Tracking Number are required.");
      return;
    }
    setNotice(
      "Dispatch details validated locally. Updating delivery status requires POST /api/v1/suppliers/deliveries."
    );
  }

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Delivery Management"
        subtitle="Manage dispatches, courier tracking references, and delivery confirmations."
        currentPage="Deliveries"
      />

      <UnavailableBanner
        title="Delivery & Tracking APIs Pending"
        detail="AAROGEN does not fabricate live GPS tracking. Recording dispatch details and proof-of-delivery requires /api/v1/suppliers/deliveries."
        requirement="GET / POST / PATCH /api/v1/suppliers/deliveries"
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
            value={orderId}
            onChange={(e) => setOrderId(e.target.value)}
            placeholder="Order ID *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <input
            type="text"
            required
            value={carrier}
            onChange={(e) => setCarrier(e.target.value)}
            placeholder="Transport / Courier *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="text"
            required
            value={trackingNo}
            onChange={(e) => setTrackingNo(e.target.value)}
            placeholder="Tracking / AWB Number *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Dispatch Info
        </button>
      </form>

      <EmptyState
        title="No Active Deliveries"
        description="Dispatched orders and proof-of-delivery records will appear here."
      />
    </div>
  );
}
