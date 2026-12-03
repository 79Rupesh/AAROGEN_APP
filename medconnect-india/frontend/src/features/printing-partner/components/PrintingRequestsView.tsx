"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";

export function PrintingRequestsView() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Print Request Management"
        subtitle="Review incoming printing requests addressed exclusively to your printing partner account."
        currentPage="Print Requests"
      />

      <UnavailableBanner
        title="Incoming Print Requests API Pending"
        detail="Only requests addressed to your authenticated partner account are visible. Request acceptance, rejection, and quotation preparation await /api/v1/printing-partners/requests."
        requirement="GET / POST /api/v1/printing-partners/requests"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search request ID or organization..." />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Statuses</option>
          <option value="PENDING">PENDING</option>
          <option value="ACCEPTED">ACCEPTED</option>
          <option value="REJECTED">REJECTED</option>
        </select>
      </div>

      <EmptyState
        title="No Incoming Print Requests"
        description="Laboratory and organization print requests will appear here once backend endpoints are connected."
      />
    </div>
  );
}
