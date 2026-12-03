import React from "react";
import { AlertCircle, Inbox, Info } from "lucide-react";

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3 animate-pulse" aria-busy="true" aria-label="Loading content">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-12 bg-slate-100 rounded-xl border border-slate-200/60" />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-8 text-center space-y-2.5">
      <div className="w-11 h-11 rounded-xl bg-[#F3F8FA] border border-slate-200 text-[#087E8B] mx-auto flex items-center justify-center">
        <Inbox className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-bold text-[#172B36]">{title}</h3>
      <p className="text-xs text-[#647782] max-w-md mx-auto leading-relaxed">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="bg-rose-50 border border-rose-200 rounded-xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div className="flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-rose-700 shrink-0 mt-0.5" />
        <div>
          <div className="text-sm font-bold text-rose-900">{title}</div>
          <div className="text-xs text-rose-800 mt-0.5">{message}</div>
        </div>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="px-3.5 py-2 rounded-lg bg-white border border-rose-300 text-rose-800 text-xs font-semibold hover:bg-rose-100 shrink-0"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function UnavailableBanner({
  title = "Not available yet",
  detail,
  requirement,
}: {
  title?: string;
  detail: string;
  requirement?: string;
}) {
  return (
    <div className="bg-amber-50/90 border border-amber-200 rounded-xl p-5 flex items-start gap-3">
      <Info className="w-5 h-5 text-amber-800 shrink-0 mt-0.5" />
      <div className="space-y-1">
        <div className="text-sm font-bold text-amber-950">{title}</div>
        <p className="text-xs text-amber-900 leading-relaxed">{detail}</p>
        {requirement && (
          <p className="text-[11px] font-mono text-amber-800 pt-0.5">Dependency: {requirement}</p>
        )}
      </div>
    </div>
  );
}
