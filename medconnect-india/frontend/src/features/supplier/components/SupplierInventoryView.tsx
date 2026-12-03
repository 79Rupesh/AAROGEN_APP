"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { PackageCheck } from "lucide-react";

export function SupplierInventoryView() {
  const [sku, setSku] = useState("");
  const [batch, setBatch] = useState("");
  const [deltaQty, setDeltaQty] = useState("");
  const [expiry, setExpiry] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    const qty = Number(deltaQty);
    if (Number.isNaN(qty) || qty < 0) {
      setNotice("Invalid stock adjustment: negative stock quantities are blocked.");
      return;
    }
    setNotice(
      "Inventory adjustment validated locally (batch & non-negative stock checked). Persistence requires POST /api/v1/suppliers/inventory."
    );
  }

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Supplier Inventory Management"
        subtitle="Track available stock, batches, expiry dates, and minimum stock thresholds."
        currentPage="Inventory"
      />

      <UnavailableBanner
        title="Supplier Inventory APIs Pending"
        detail="Reserved stock, stock movement history, and low-stock/expiry alerts require backend /api/v1/suppliers/inventory endpoints."
        requirement="GET / POST /api/v1/suppliers/inventory"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <PackageCheck className="w-4 h-4 text-[#087E8B]" />
          Stock &amp; Batch Adjustment Check
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <input
            type="text"
            required
            value={sku}
            onChange={(e) => setSku(e.target.value)}
            placeholder="Product SKU *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <input
            type="text"
            required
            value={batch}
            onChange={(e) => setBatch(e.target.value)}
            placeholder="Batch Number *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <input
            type="number"
            required
            min={0}
            value={deltaQty}
            onChange={(e) => setDeltaQty(e.target.value)}
            placeholder="Quantity (>= 0) *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="date"
            value={expiry}
            onChange={(e) => setExpiry(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Inventory Entry
        </button>
      </form>

      <EmptyState
        title="No Inventory Records Loaded"
        description="Warehouse stock levels, batch numbers, and movement logs will appear here once backend inventory APIs are connected."
      />
    </div>
  );
}
