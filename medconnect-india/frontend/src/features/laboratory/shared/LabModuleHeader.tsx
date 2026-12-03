"use client";

import React from "react";
import Link from "next/link";
import { ChevronRight } from "lucide-react";

export function LabModuleHeader({
  roleTitle,
  baseHref,
  title,
  subtitle,
  currentPage,
  labName,
  actions,
}: {
  roleTitle: string;
  baseHref: string;
  title: string;
  subtitle: string;
  currentPage?: string;
  labName?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200/90 p-5 sm:p-6 shadow-sm relative overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-12 -top-12 w-40 h-40 rounded-full bg-gradient-to-br from-[#DDF4EA]/60 to-[#087E8B]/10 blur-xl"
      />
      <div className="relative space-y-2.5">
        <div className="flex flex-wrap items-center gap-2">
          {currentPage && (
            <nav
              aria-label="Breadcrumb"
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#F3F8FA] border border-slate-200/80 text-[11px] text-[#647782]"
            >
              <Link href={baseHref} className="hover:text-[#087E8B] font-semibold">
                {roleTitle}
              </Link>
              <ChevronRight className="w-3 h-3 text-slate-400" />
              <span className="font-bold text-[#123D50]">{currentPage}</span>
            </nav>
          )}
          {labName && (
            <span className="px-2.5 py-1 rounded-full bg-[#E1EEF4] text-[#123D50] text-[11px] font-semibold">
              Tenant: {labName}
            </span>
          )}
        </div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-[#123D50] tracking-tight">{title}</h1>
            <p className="text-xs sm:text-sm text-[#647782] mt-1 leading-relaxed">{subtitle}</p>
          </div>
          {actions && <div className="flex flex-wrap items-center gap-2.5 shrink-0">{actions}</div>}
        </div>
      </div>
    </div>
  );
}
