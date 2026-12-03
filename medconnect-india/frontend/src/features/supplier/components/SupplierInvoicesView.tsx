"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";

export function SupplierInvoicesView() {
  const [search, setSearch] = useState("");
  const [paymentStatus, setPaymentStatus] = useState("ALL");

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Invoice Management"
        subtitle="Track supplier invoices, GST breakdowns, due dates, and payment confirmations."
        currentPage="Invoices"
      />

      <UnavailableBanner
        title="Supplier Billing & Payment APIs Pending"
        detail="Invoices are never marked paid without authoritative payment-provider or backend confirmation. Requires /api/v1/suppliers/invoices."
        requirement="GET / POST /api/v1/suppliers/invoices"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search invoice ID or order..." />
        <select
          value={paymentStatus}
          onChange={(e) => setPaymentStatus(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Payment Statuses</option>
          <option value="PENDING">PENDING</option>
          <option value="PAID">PAID</option>
          <option value="OVERDUE">OVERDUE</option>
        </select>
      </div>

      <EmptyState
        title="No Invoices Recorded"
        description="Generated and uploaded supplier invoices will appear here once backend billing APIs are connected."
      />
    </div>
  );
}
