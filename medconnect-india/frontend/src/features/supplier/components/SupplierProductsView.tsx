"use client";

import React, { useState } from "react";
import { SUPPLIER_PRODUCT_CATEGORIES } from "../types/supplier.types";
import { SupplierModuleHeader } from "./SupplierModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";
import { Package } from "lucide-react";

export function SupplierProductsView() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [prodCat, setProdCat] = useState<string>(SUPPLIER_PRODUCT_CATEGORIES[1]);
  const [unitPrice, setUnitPrice] = useState("");
  const [moq, setMoq] = useState("1");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (Number(unitPrice) <= 0 || Number(moq) < 1) {
      setNotice("Unit price must be greater than 0 and minimum order quantity at least 1.");
      return;
    }
    setNotice(
      "Product validated locally. Persisting vendor catalog items requires POST /api/v1/suppliers/products."
    );
  }

  return (
    <div className="space-y-6">
      <SupplierModuleHeader
        title="Product Catalog Management"
        subtitle="Manage your laboratory equipment, reagents, consumables, and diagnostic supplies."
        currentPage="Products"
      />

      <UnavailableBanner
        title="Supplier Product Catalog APIs Pending"
        detail="AAROGEN never hardcodes vendor products. Catalog listing, creation, image upload, and activation require /api/v1/suppliers/products endpoints."
        requirement="GET / POST / PATCH /api/v1/suppliers/products"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <Package className="w-4 h-4 text-[#087E8B]" />
          Add Product Form (Validation Preview)
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <input
            type="text"
            required
            value={sku}
            onChange={(e) => setSku(e.target.value)}
            placeholder="SKU / Code *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Product Name *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <select
            value={prodCat}
            onChange={(e) => setProdCat(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
          >
            {SUPPLIER_PRODUCT_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <input
            type="number"
            required
            min={1}
            value={unitPrice}
            onChange={(e) => setUnitPrice(e.target.value)}
            placeholder="Unit Price (INR) *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="number"
            required
            min={1}
            value={moq}
            onChange={(e) => setMoq(e.target.value)}
            placeholder="Min Order Qty *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Product Input
        </button>
      </form>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search SKU, product name, or brand..." />
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Categories</option>
          {SUPPLIER_PRODUCT_CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      <EmptyState
        title="No Supplier Products Loaded"
        description="Your vendor product catalog will appear here once /api/v1/suppliers/products is connected."
      />
    </div>
  );
}
