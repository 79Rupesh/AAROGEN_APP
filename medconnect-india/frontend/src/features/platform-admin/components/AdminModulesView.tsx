"use client";

import React from "react";
import Link from "next/link";
import { PLATFORM_MODULES } from "../types/platformAdmin.types";
import { AdminModuleHeader } from "./AdminModuleHeader";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { Package } from "lucide-react";

export function AdminModulesView() {
  return (
    <div className="space-y-6">
      <AdminModuleHeader
        title="Module & Feature Management"
        subtitle="Platform-level portal availability and feature-flag governance."
        currentPage="Modules & Features"
      />

      <UnavailableBanner
        title="Runtime Feature-Flag Toggle API Pending"
        detail="Enabling or disabling organization-level modules without bypassing tenant isolation awaits /api/v1/admin/modules."
        requirement="GET / PATCH /api/v1/admin/modules"
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {PLATFORM_MODULES.map((m) => (
          <div key={m.name} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="w-9 h-9 rounded-xl bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center">
                <Package className="w-4 h-4" />
              </span>
              <div>
                <div className="text-sm font-bold text-[#123D50]">{m.name}</div>
                <Link href={m.route} className="text-xs font-mono text-[#087E8B] hover:underline">
                  {m.route}
                </Link>
              </div>
            </div>
            <StatusBadge label={m.status} tone={m.status === "Active" ? "success" : "warning"} />
          </div>
        ))}
      </div>
    </div>
  );
}
