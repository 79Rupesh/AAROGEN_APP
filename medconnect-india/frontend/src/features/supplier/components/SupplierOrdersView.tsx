"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";

const ORDER_STAGES = [
  "Order Received",
  "Order Confirmed",
  "Processing",
  "Packed",
  "Dispatched",
  "Delivered",
];

export function SupplierOrdersView() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Order Management"
        subtitle="Manage laboratory supply orders through their verified fulfillment lifecycle."
        currentPage="Orders"
      />

      <UnavailableBanner
        title="Supplier Order Management APIs Pending"
        detail="Orders are never marked confirmed or delivered without backend confirmation. Lifecycle tracking requires /api/v1/suppliers/orders endpoints."
        requirement="GET / PATCH /api/v1/suppliers/orders"
      />

      <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
        <div className="text-xs font-bold uppercase tracking-wider text-[#123D50]">
          Standard Fulfillment Lifecycle
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {ORDER_STAGES.map((stage, i) => (
            <React.Fragment key={stage}>
              <span className="px-3 py-1.5 rounded-xl bg-[#F3F8FA] border border-slate-200 font-semibold text-[#123D50]">
                {stage}
              </span>
              {i < ORDER_STAGES.length - 1 && <span className="text-slate-400">&rarr;</span>}
            </React.Fragment>
          ))}
        </div>
      </section>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search order ID or laboratory..." />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Order Statuses</option>
          {ORDER_STAGES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <EmptyState
        title="No Laboratory Orders Found"
        description="Confirmed laboratory orders will appear here once /api/v1/suppliers/orders is connected."
      />
    </div>
  );
}
