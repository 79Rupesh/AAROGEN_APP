"use client";

import React, { useState } from "react";
import { AdminModuleHeader } from "./AdminModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";

export function AdminBoundaryView({
  title,
  subtitle,
  currentPage,
  bannerTitle,
  detail,
  requirement,
  searchPlaceholder,
  filterOptions,
  policyNote,
}: {
  title: string;
  subtitle: string;
  currentPage: string;
  bannerTitle: string;
  detail: string;
  requirement: string;
  searchPlaceholder?: string;
  filterOptions?: string[];
  policyNote?: string;
}) {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("ALL");

  return (
    <div className="space-y-6">
      <AdminModuleHeader title={title} subtitle={subtitle} currentPage={currentPage} />

      {policyNote && (
        <div className="bg-white rounded-2xl border border-slate-200 border-l-4 border-l-[#087E8B] p-4 text-xs text-[#123D50]">
          {policyNote}
        </div>
      )}

      <UnavailableBanner title={bannerTitle} detail={detail} requirement={requirement} />

      {(searchPlaceholder || filterOptions) && (
        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
          {searchPlaceholder && (
            <SearchInput value={search} onChange={setSearch} placeholder={searchPlaceholder} />
          )}
          {filterOptions && (
            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
            >
              <option value="ALL">All</option>
              {filterOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          )}
        </div>
      )}

      <EmptyState
        title={`${title} — No Backend Records`}
        description="AAROGEN never fabricates users, verifications, subscriptions, security alerts, or audit logs. Live data will appear once the required backend API is connected."
      />
    </div>
  );
}
