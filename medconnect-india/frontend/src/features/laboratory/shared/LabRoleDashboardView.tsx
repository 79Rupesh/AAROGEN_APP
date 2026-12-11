"use client";

import React from "react";
import Link from "next/link";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { useCallback } from "react";
import { useScreenData } from "@/lib/use-screen-data";
import { getLaboratoryMetrics } from "../services/laboratory.service";
import { EmptyState, ErrorState, LoadingSkeleton, StatCard, StatusBadge } from "@/components/ui";
import { ChevronRight, RefreshCw, ShieldCheck } from "lucide-react";
import type { AppIconName } from "@/lib/icons";
import { AppIcon } from "@/lib/icons";

export interface LabQuickLink {
  label: string;
  desc: string;
  href: string;
  iconName: AppIconName;
}

export function LabRoleDashboardView({
  roleTitle,
  subtitle,
  quickLinks,
}: {
  roleTitle: string;
  subtitle: string;
  quickLinks: LabQuickLink[];
}) {
  const { user, activeLab, labId } = useLaboratoryData({});
  const load = useCallback(() => getLaboratoryMetrics(labId!), [labId]);
  const { data, isLoading, error, refresh } = useScreenData(labId && user ? user.id + ":" + labId : undefined, load);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="h-36 rounded-2xl bg-gradient-to-r from-[#123D50] to-[#087E8B] animate-pulse" />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error) {
    return <ErrorState title={`${roleTitle} Unavailable`} message={error} onRetry={refresh} />;
  }

  if (!activeLab) {
    return (
      <EmptyState
        title="No Active Laboratory Membership"
        description="Your account is not currently assigned to an active laboratory tenant."
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[#0D2F3F] via-[#123D50] to-[#087E8B] text-white p-6 sm:p-7 shadow-lg">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-10 -top-12 w-56 h-56 rounded-full bg-white/10 blur-2xl"
        />
        <div className="relative flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight">{roleTitle}</h1>
              <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-[#DDF4EA] border border-white/25">
                <ShieldCheck className="w-3.5 h-3.5" />
                {activeLab.laboratory_name} ({activeLab.laboratory_code})
              </span>
            </div>
            <p className="text-xs sm:text-sm text-sky-100/90 mt-1.5">
              {user?.full_name} &bull; {subtitle}
            </p>
          </div>
          <button
            type="button"
            onClick={() => refresh()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-xs font-semibold text-white self-start md:self-auto"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </section>

      {/* Live Tenant KPIs */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard label="Lab Patients" value={data?.patientsCount ?? "—"} subtext="Registered MRNs" iconName="users" tone="teal" />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard label="Test Catalog" value={data?.catalogCount ?? "—"} subtext="Configured lab tests" iconName="testTube" tone="navy" />
        </div>
        {data?.reagentsCount != null && data.resourcesCount != null && (
          <StatCard label="Reagents & Equipment" value={data.reagentsCount + data.resourcesCount}
            subtext={`${data.reagentsCount} reagents · ${data.resourcesCount} equipment records`} iconName="package" tone="success" />
        )}
        {data?.qcLotsCount != null && (
          <StatCard label="QC Lots" value={data.qcLotsCount}
            subtext={data.activeMembersCount === undefined ? undefined : `${data.activeMembersCount} active lab members`}
            iconName="shieldCheck" tone="warning" />
        )}
      </section>

      {/* Role Quick Actions */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Role Workflows &amp; Quick Navigation</h2>
          <StatusBadge label={`Role: ${activeLab.role}`} tone="info" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {quickLinks.map((lnk) => (
            <Link
              key={lnk.href}
              href={lnk.href}
              className="group flex items-center justify-between gap-2.5 p-3.5 rounded-xl bg-[#F3F8FA] hover:bg-white border border-slate-200 hover:border-[#087E8B]/40 hover:shadow-md transition-all"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
                  <AppIcon name={lnk.iconName} size="button" />
                </span>
                <div className="min-w-0">
                  <div className="text-xs font-bold text-[#123D50] truncate">{lnk.label}</div>
                  <div className="text-[11px] text-[#647782] truncate">{lnk.desc}</div>
                </div>
              </div>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-[#087E8B] group-hover:translate-x-0.5 transition-all shrink-0" />
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
