"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";

export function PrintingAnalyticsView() {
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Printing Partner Analytics"
        subtitle="Print job volumes, reprint rates, turnaround times, and revenue summaries."
        currentPage="Analytics"
      />

      <UnavailableBanner
        title="Printing Partner Analytics API Pending"
        detail="AAROGEN never generates fake business statistics or charts. Real analytics will render once /api/v1/printing-partners/analytics is connected."
        requirement="GET /api/v1/printing-partners/analytics"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center gap-3 text-xs">
        <span className="font-semibold text-[#123D50]">Date Range:</span>
        <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-300" />
        <span className="text-[#647782]">to</span>
        <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-300" />
      </div>

      <EmptyState
        title="No Analytics Data Available"
        description="Job volume, quality pass rate, and delivery metrics will appear here once backend endpoints are connected."
      />
    </div>
  );
}
