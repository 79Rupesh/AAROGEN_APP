"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { FileSignature } from "lucide-react";

export function SupplierQuotationsView() {
  const [requestId, setRequestId] = useState("");
  const [qty, setQty] = useState("10");
  const [unitPrice, setUnitPrice] = useState("500");
  const [taxRate, setTaxRate] = useState("18");
  const [deliveryFee, setDeliveryFee] = useState("0");
  const [notice, setNotice] = useState<string | null>(null);

  const subtotal = Math.max(0, Number(qty) * Number(unitPrice));
  const tax = (subtotal * Math.max(0, Number(taxRate))) / 100;
  const total = subtotal + tax + Math.max(0, Number(deliveryFee));

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (!requestId.trim() || total <= 0) {
      setNotice("Enter a valid Request Reference and positive quotation pricing.");
      return;
    }
    setNotice(
      "Quotation totals validated locally. Submitting quotes to laboratories requires POST /api/v1/suppliers/quotations."
    );
  }

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Quotation Management"
        subtitle="Prepare, calculate, and submit commercial quotations for laboratory purchase requests."
        currentPage="Quotations"
      />

      <UnavailableBanner
        title="Quotation Submission APIs Pending"
        detail="AAROGEN never fabricates quotation acceptance. Submitting and tracking Draft/Submitted/Accepted/Rejected quotations requires backend endpoints."
        requirement="GET / POST /api/v1/suppliers/quotations"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <FileSignature className="w-4 h-4 text-[#087E8B]" />
          Quotation Calculator &amp; Builder
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <input
            type="text"
            required
            value={requestId}
            onChange={(e) => setRequestId(e.target.value)}
            placeholder="Lab Request ID *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <input
            type="number"
            min={1}
            value={qty}
            onChange={(e) => setQty(e.target.value)}
            placeholder="Quantity"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="number"
            min={1}
            value={unitPrice}
            onChange={(e) => setUnitPrice(e.target.value)}
            placeholder="Unit Price (INR)"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="number"
            min={0}
            value={taxRate}
            onChange={(e) => setTaxRate(e.target.value)}
            placeholder="GST %"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="number"
            min={0}
            value={deliveryFee}
            onChange={(e) => setDeliveryFee(e.target.value)}
            placeholder="Delivery (INR)"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
        </div>
        <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200 text-xs flex flex-wrap gap-6">
          <span>Subtotal: <strong>₹{subtotal.toFixed(2)}</strong></span>
          <span>Tax: <strong>₹{tax.toFixed(2)}</strong></span>
          <span>Total Quote: <strong className="text-[#087E8B]">₹{total.toFixed(2)}</strong></span>
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Quotation
        </button>
      </form>

      <EmptyState
        title="No Quotations Submitted"
        description="Your draft, submitted, accepted, and rejected quotations will appear here."
      />
    </div>
  );
}
