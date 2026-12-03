import React from "react";

export type StatusTone = "success" | "warning" | "error" | "info" | "neutral";

export function StatusBadge({
  label,
  tone = "neutral",
}: {
  label: string;
  tone?: StatusTone;
}) {
  const styles: Record<StatusTone, string> = {
    success: "bg-emerald-50 text-emerald-800 border-emerald-200",
    warning: "bg-amber-50 text-amber-800 border-amber-200",
    error: "bg-rose-50 text-rose-800 border-rose-200",
    info: "bg-[#E1EEF4] text-[#123D50] border-[#087E8B]/25",
    neutral: "bg-slate-100 text-[#172B36] border-slate-200",
  };
  const dotColors: Record<StatusTone, string> = {
    success: "bg-emerald-600",
    warning: "bg-amber-600",
    error: "bg-rose-600",
    info: "bg-[#087E8B]",
    neutral: "bg-slate-500",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border whitespace-nowrap ${styles[tone]}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${dotColors[tone]}`} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
