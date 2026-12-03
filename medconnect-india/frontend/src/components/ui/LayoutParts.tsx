import React from "react";
import Link from "next/link";
import { ChevronRight, Bell } from "lucide-react";

export function Breadcrumbs({
  items,
}: {
  items: { label: string; href?: string }[];
}) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-[#647782]">
      {items.map((item, idx) => (
        <React.Fragment key={`${item.label}-${idx}`}>
          {idx > 0 && <ChevronRight className="w-3.5 h-3.5 text-slate-400" />}
          {item.href ? (
            <Link href={item.href} className="hover:text-[#087E8B] transition-colors">
              {item.label}
            </Link>
          ) : (
            <span className="font-semibold text-[#172B36]">{item.label}</span>
          )}
        </React.Fragment>
      ))}
    </nav>
  );
}

export function PageHeader({
  title,
  subtitle,
  breadcrumbs,
  actions,
}: {
  title: string;
  subtitle?: string;
  breadcrumbs?: { label: string; href?: string }[];
  actions?: React.ReactNode;
}) {
  return (
    <div className="bg-white p-5 sm:p-6 rounded-2xl border border-slate-200 shadow-sm space-y-2">
      {breadcrumbs && breadcrumbs.length > 0 && <Breadcrumbs items={breadcrumbs} />}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-[#172B36] tracking-tight">{title}</h1>
          {subtitle && <p className="text-xs sm:text-sm text-[#647782] mt-1">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </div>
  );
}

export function UserAvatar({ name }: { name: string }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("") || "MC";
  return (
    <span className="w-8 h-8 rounded-full bg-[#123D50] text-white text-xs font-bold inline-flex items-center justify-center shrink-0">
      {initials}
    </span>
  );
}

export function ActivityTimeline({
  items,
  emptyText = "No activity recorded yet.",
}: {
  items: { id: string; title: string; timestamp: string; detail?: string }[];
  emptyText?: string;
}) {
  if (items.length === 0) {
    return (
      <div className="p-6 text-center text-xs text-[#647782] bg-white rounded-xl border border-slate-200">
        {emptyText}
      </div>
    );
  }
  return (
    <div className="bg-white rounded-xl border border-slate-200 divide-y divide-slate-100">
      {items.map((item) => (
        <div key={item.id} className="px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-xs">
          <div>
            <div className="font-semibold text-[#172B36]">{item.title}</div>
            {item.detail && <div className="text-[#647782] mt-0.5">{item.detail}</div>}
          </div>
          <div className="text-[11px] text-[#647782] shrink-0">
            {new Date(item.timestamp).toLocaleString()}
          </div>
        </div>
      ))}
    </div>
  );
}

export function NotificationPanel({
  items,
  emptyText = "No notifications at this time.",
}: {
  items: { id: string; event_type: string; created_at: string; summary?: string }[];
  emptyText?: string;
}) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2 font-bold text-sm text-[#172B36]">
        <Bell className="w-4 h-4 text-[#087E8B]" />
        <span>Notifications ({items.length})</span>
      </div>
      {items.length === 0 ? (
        <div className="p-8 text-center text-xs text-[#647782]">{emptyText}</div>
      ) : (
        <div className="divide-y divide-slate-100 text-xs">
          {items.map((n) => (
            <div key={n.id} className="px-5 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-1">
              <div>
                <div className="font-mono font-semibold text-[#172B36]">{n.event_type}</div>
                {n.summary && <div className="text-[#647782] mt-0.5">{n.summary}</div>}
              </div>
              <span className="text-[#647782] shrink-0">{new Date(n.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
