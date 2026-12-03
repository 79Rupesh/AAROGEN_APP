"use client";

import React, { useState } from "react";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";

const CATEGORIES = ["ALL", "REQUESTS", "QUOTATIONS", "ORDERS", "PAYMENTS", "INVENTORY"] as const;

export function SupplierNotificationsView() {
  const [cat, setCat] = useState<(typeof CATEGORIES)[number]>("ALL");

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Supplier Notifications"
        subtitle="New laboratory requests, quotation outcomes, order updates, and inventory alerts."
        currentPage="Notifications"
      />

      <UnavailableBanner
        title="Supplier Notifications Endpoint Pending"
        detail="Real-time vendor notifications await /api/v1/suppliers/notifications. No synthetic alerts are generated."
        requirement="GET / PATCH /api/v1/suppliers/notifications"
      />

      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((c) => (
          <button
            key={c}
            type="button"
            onClick={() => setCat(c)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
              cat === c
                ? "bg-[#087E8B] text-white border-[#087E8B]"
                : "bg-white text-[#123D50] border-slate-200 hover:bg-[#F3F8FA]"
            }`}
          >
            {c}
          </button>
        ))}
      </div>

      <EmptyState
        title="No Supplier Notifications"
        description={`No ${cat === "ALL" ? "" : cat.toLowerCase() + " "}notifications are available yet.`}
      />
    </div>
  );
}
