import React from "react";
import { AppIcon, AppIconName } from "@/lib/icons";

export function StatCard({
  label,
  value,
  subtext,
  iconName,
  tone = "teal",
  loading = false,
}: {
  label: string;
  value: string | number;
  subtext?: string;
  iconName: AppIconName;
  tone?: "teal" | "navy" | "success" | "warning";
  loading?: boolean;
}) {
  const iconBg =
    tone === "success"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : tone === "warning"
      ? "bg-amber-50 text-amber-700 border-amber-200"
      : tone === "navy"
      ? "bg-[#E1EEF4] text-[#123D50] border-[#123D50]/15"
      : "bg-[#DDF4EA] text-[#087E8B] border-[#087E8B]/20";

  return (
    <div className="bg-white p-5 rounded-xl border border-slate-200/90 shadow-sm flex items-start justify-between gap-3">
      <div className="min-w-0">
        <div className="text-xs font-medium text-[#647782] truncate">{label}</div>
        <div className="mt-1.5 text-2xl font-bold text-[#172B36] tracking-tight">
          {loading ? "..." : value}
        </div>
        {subtext && (
          <div className="mt-1 text-[11px] font-medium text-[#087E8B] truncate">{subtext}</div>
        )}
      </div>
      <div className={`w-10 h-10 rounded-xl border flex items-center justify-center shrink-0 ${iconBg}`}>
        <AppIcon name={iconName} size="sidebar" />
      </div>
    </div>
  );
}
