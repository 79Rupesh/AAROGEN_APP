"use client";

import React, { useState } from "react";
import { PRINTING_SERVICE_CATEGORIES } from "../types/printing-partner.types";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";
import { Printer } from "lucide-react";

export function PrintingServicesView() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");
  const [serviceName, setServiceName] = useState("");
  const [serviceCat, setServiceCat] = useState<string>(PRINTING_SERVICE_CATEGORIES[0]);
  const [paperSize, setPaperSize] = useState("A4");
  const [price, setPrice] = useState("");
  const [minQty, setMinQty] = useState("1");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (Number(price) <= 0 || Number(minQty) < 1) {
      setNotice("Service price must be greater than 0 and minimum quantity at least 1.");
      return;
    }
    setNotice(
      "Printing service validated locally. Persistence requires POST /api/v1/printing-partners/services."
    );
  }

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Printing Service Catalog"
        subtitle="Configure supported report printing, barcode label, stationery, and binding services."
        currentPage="Service Catalog"
      />

      <UnavailableBanner
        title="Printing Service Catalog APIs Pending"
        detail="Partners cannot modify global platform categories. Service catalog creation and activation require /api/v1/printing-partners/services."
        requirement="GET / POST / PATCH /api/v1/printing-partners/services"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <Printer className="w-4 h-4 text-[#087E8B]" />
          Add Printing Service (Validation Preview)
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <input
            type="text"
            required
            value={serviceName}
            onChange={(e) => setServiceName(e.target.value)}
            placeholder="Service Name *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <select
            value={serviceCat}
            onChange={(e) => setServiceCat(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
          >
            {PRINTING_SERVICE_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <input
            type="text"
            required
            value={paperSize}
            onChange={(e) => setPaperSize(e.target.value)}
            placeholder="Paper Size *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="number"
            required
            min={1}
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            placeholder="Price (INR) *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="number"
            required
            min={1}
            value={minQty}
            onChange={(e) => setMinQty(e.target.value)}
            placeholder="Min Qty *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Service Input
        </button>
      </form>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search printing services..." />
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Categories</option>
          {PRINTING_SERVICE_CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      <EmptyState
        title="No Printing Services Loaded"
        description="Your configured printing services will appear here once backend catalog APIs are connected."
      />
    </div>
  );
}
