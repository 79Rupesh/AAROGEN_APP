"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";

export function SupplierAnalyticsView() {
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Supplier Analytics"
        subtitle="Sales summaries, order fulfillment metrics, and outstanding invoice analytics."
        currentPage="Analytics"
      />

      <UnavailableBanner
        title="Supplier Analytics Endpoint Pending"
        detail="AAROGEN never fabricates sales, revenue, or fulfillment charts. Real analytics will render once /api/v1/suppliers/analytics is connected."
        requirement="GET /api/v1/suppliers/analytics"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center gap-3 text-xs">
        <span className="font-semibold text-[#123D50]">Date Range:</span>
        <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-300" />
        <span className="text-[#647782]">to</span>
        <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-300" />
      </div>

      <EmptyState
        title="No Analytics Data Available"
        description="Sales, product demand, and payment analytics will appear here once backend supplier data is connected."
      />
    </div>
  );
}
