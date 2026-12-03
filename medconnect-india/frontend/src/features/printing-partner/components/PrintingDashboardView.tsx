"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { printingPartnerService } from "../services/printingPartner.service";
import { EmptyState, LoadingSkeleton, StatCard, StatusBadge, UnavailableBanner } from "@/components/ui";
import {
  Bell,
  ChevronRight,
  ClipboardCheck,
  ClipboardList,
  FileText,
  Mail,
  Printer,
  Receipt,
  ScanLine,
  ShieldCheck,
  Truck,
  UserRound,
} from "lucide-react";
import type { PrintingConnectedOrganization } from "../types/printing-partner.types";

export function PrintingDashboardView() {
  const { user } = useAuth();
  const [orgs, setOrgs] = useState<PrintingConnectedOrganization[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    printingPartnerService
      .getConnectedOrganizations()
      .then(setOrgs)
      .catch(() => setOrgs([]))
      .finally(() => setLoading(false));
  }, []);

  const quickLinks = [
    { label: "Business Profile", desc: "Facility & verification", href: "/dashboard/printing-partner/profile", icon: UserRound },
    { label: "Service Catalog", desc: "Print specs & pricing", href: "/dashboard/printing-partner/services", icon: Printer },
    { label: "Print Requests", desc: "Incoming org requests", href: "/dashboard/printing-partner/requests", icon: ClipboardList },
    { label: "Job Management", desc: "8-stage job lifecycle", href: "/dashboard/printing-partner/jobs", icon: ClipboardCheck },
    { label: "Secure Documents", desc: "Job-scoped access only", href: "/dashboard/printing-partner/documents", icon: FileText },
    { label: "Print Queue", desc: "Pending & active queue", href: "/dashboard/printing-partner/queue", icon: ScanLine },
    { label: "Quality Control", desc: "Print & barcode QC", href: "/dashboard/printing-partner/quality-control", icon: ShieldCheck },
    { label: "Deliveries", desc: "Dispatch & POD logs", href: "/dashboard/printing-partner/deliveries", icon: Truck },
    { label: "Invoices", desc: "Billing & payments", href: "/dashboard/printing-partner/invoices", icon: Receipt },
    { label: "Communication", desc: "Org job discussions", href: "/dashboard/printing-partner/messages", icon: Mail },
    { label: "Notifications", desc: "Job & QC alerts", href: "/dashboard/printing-partner/notifications", icon: Bell },
  ];

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-36 rounded-2xl bg-gradient-to-r from-[#123D50] to-[#087E8B] animate-pulse" />
        <LoadingSkeleton rows={4} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[#0D2F3F] via-[#123D50] to-[#087E8B] text-white p-6 sm:p-7 shadow-lg">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-10 -top-12 w-56 h-56 rounded-full bg-white/10 blur-2xl"
        />
        <div className="relative flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight">AAROGEN Printing Partner Portal</h1>
              <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-[#DDF4EA] border border-white/25">
                <ShieldCheck className="w-3.5 h-3.5" />
                Scoped Print Fulfillment
              </span>
            </div>
            <p className="text-xs sm:text-sm text-sky-100/90 mt-1.5">
              Signed in as {user?.full_name || "Printing Partner"} &bull; Time-bound, audit-logged medical &amp; laboratory print fulfillment
            </p>
          </div>
          <Link
            href="/dashboard/printing-partner/documents"
            className="inline-flex items-center px-4 py-2 rounded-xl bg-white text-[#123D50] hover:bg-[#DDF4EA] text-xs font-bold shadow-sm self-start md:self-auto"
          >
            Secure Documents
          </Link>
        </div>
      </section>

      <div className="bg-white p-4 rounded-2xl border border-slate-200 border-l-4 border-l-[#087E8B] text-xs text-[#172B36]">
        <strong>Print Security Policy:</strong> Printing Partners may only access explicitly assigned, expiring job-linked documents. Permanent/public report URLs and unrestricted patient search are strictly prohibited.
      </div>

      <UnavailableBanner
        title="Printing Partner Commercial Backend APIs Pending (Phase 6)"
        detail="Active AAROGEN organizations are loaded live below. Print requests, jobs, scoped document tokens, QC checks, deliveries, and invoices require /api/v1/printing-partners/* backend endpoints."
        requirement="/api/v1/printing-partners/*"
      />

      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Connected Organizations" value={orgs.length} subtext="Live active AAROGEN labs" iconName="building" tone="teal" />
        <StatCard label="Print Requests" value={0} subtext="Awaiting /printing-partners/requests" iconName="printer" tone="navy" />
        <StatCard label="Active Print Jobs" value={0} subtext="Awaiting /printing-partners/jobs" iconName="clipboardCheck" tone="warning" />
        <StatCard label="Completed & Delivered" value={0} subtext="Awaiting /printing-partners/deliveries" iconName="truck" tone="success" />
      </section>

      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Printing Partner Modules</h2>
          <StatusBadge label="14 Modules Ready" tone="info" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {quickLinks.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className="group flex items-center justify-between gap-2 p-3 rounded-xl bg-[#F3F8FA] hover:bg-white border border-slate-200 hover:border-[#087E8B]/40 hover:shadow-md transition-all"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4" />
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-[#123D50] truncate">{item.label}</div>
                    <div className="text-[10px] text-[#647782] truncate">{item.desc}</div>
                  </div>
                </div>
                <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-[#087E8B] shrink-0" />
              </Link>
            );
          })}
        </div>
      </section>

      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <h2 className="text-sm font-bold text-[#123D50]">Active AAROGEN Organizations (Live Directory)</h2>
        {orgs.length === 0 ? (
          <EmptyState title="No Active Organizations Found" description="Active diagnostic laboratories will appear here." />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {orgs.slice(0, 6).map((o) => (
              <div key={o.id} className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200 text-xs">
                <div className="font-bold text-[#123D50]">{o.name}</div>
                <div className="text-[#647782] mt-0.5">
                  Code: <code className="font-mono">{o.code}</code> {o.city ? `· ${o.city}` : ""}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
