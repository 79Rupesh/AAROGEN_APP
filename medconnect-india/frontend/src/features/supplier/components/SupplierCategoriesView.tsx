"use client";

import React from "react";
import { SUPPLIER_PRODUCT_CATEGORIES } from "../types/supplier.types";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { ClipboardList } from "lucide-react";

export function SupplierCategoriesView() {
  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Product Category Management"
        subtitle="Standard AAROGEN laboratory supply categories for catalog classification."
        currentPage="Categories"
      />

      <UnavailableBanner
        title="Global Category Modification Restricted"
        detail="Suppliers can view and assign products to standard platform categories. Creating or modifying global categories requires backend platform-admin authorization."
        requirement="GET /api/v1/suppliers/categories"
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {SUPPLIER_PRODUCT_CATEGORIES.map((cat, idx) => (
          <div key={cat} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="w-9 h-9 rounded-xl bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center">
                <ClipboardList className="w-4 h-4" />
              </span>
              <div>
                <div className="text-sm font-bold text-[#123D50]">{cat}</div>
                <div className="text-[11px] text-[#647782]">Category #{idx + 1}</div>
              </div>
            </div>
            <StatusBadge label="Standard" tone="info" />
          </div>
        ))}
      </div>
    </div>
  );
}
