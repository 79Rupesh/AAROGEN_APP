"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";

export function PrintingInvoicesView() {
  const [search, setSearch] = useState("");
  const [paymentStatus, setPaymentStatus] = useState("ALL");

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Invoice Management"
        subtitle="Track printing job invoices, taxes, due dates, and payment confirmations."
        currentPage="Invoices"
      />

      <UnavailableBanner
        title="Printing Partner Billing & Invoice APIs Pending"
        detail="Invoices are never marked paid without backend or payment-provider confirmation."
        requirement="GET / POST /api/v1/printing-partners/invoices"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search invoice ID or job..." />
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
        description="Printing partner invoices and transaction history will appear here."
      />
    </div>
  );
}
