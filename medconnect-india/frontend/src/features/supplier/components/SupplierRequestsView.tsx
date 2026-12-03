"use client";

import React, { useEffect, useState } from "react";
import { supplierService } from "../services/supplier.service";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";
import type { ConnectedLaboratory } from "../types/supplier.types";

export function SupplierRequestsView() {
  const [labs, setLabs] = useState<ConnectedLaboratory[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  useEffect(() => {
    supplierService.getConnectedLaboratories().then(setLabs).catch(() => setLabs([]));
  }, []);

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Laboratory Purchase Requests"
        subtitle="Incoming reagent and equipment supply requests from verified AAROGEN laboratories."
        currentPage="Lab Requests"
      />

      <UnavailableBanner
        title="Laboratory-to-Supplier Request APIs Pending (Zero-PHI Isolation)"
        detail={`Connected to ${labs.length} active AAROGEN laboratories. Incoming B2B supply requests contain only commercial item quantities and never expose patient clinical records.`}
        requirement="GET / POST /api/v1/suppliers/requests"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search request ID or laboratory..." />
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
        title="No Incoming Laboratory Requests"
        description="Supply requests dispatched by laboratories will appear here for quotation preparation."
      />
    </div>
  );
}
