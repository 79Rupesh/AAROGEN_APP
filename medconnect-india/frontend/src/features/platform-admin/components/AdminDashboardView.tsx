"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { platformAdminService } from "../services/platformAdmin.service";
import { DataTable, EmptyState, LoadingSkeleton, StatCard, StatusBadge } from "@/components/ui";
import {
  Activity,
  BadgeCheck,
  Bell,
  Building2,
  ChevronRight,
  CreditCard,
  Headset,
  Monitor,
  Package,
  RefreshCw,
  ScrollText,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Stethoscope,
  UserCog,
  Users,
} from "lucide-react";
import type { AdminLaboratory, SystemHealthStatus } from "../types/platformAdmin.types";

export function AdminDashboardView() {
  const { user } = useAuth();
  const [labs, setLabs] = useState<AdminLaboratory[]>([]);
  const [health, setHealth] = useState<SystemHealthStatus | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [labsRes, healthRes] = await Promise.allSettled([
        platformAdminService.getLaboratories(),
        platformAdminService.getSystemHealth(),
      ]);
      if (labsRes.status === "fulfilled") setLabs(labsRes.value);
      if (healthRes.status === "fulfilled") setHealth(healthRes.value);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const quickLinks = [
    { label: "Organizations", desc: "Labs & partner tenants", href: "/admin/organizations", icon: Building2 },
    { label: "User Management", desc: "Accounts & suspensions", href: "/admin/users", icon: Users },
    { label: "Doctor Verification", desc: "NMC / HPR review queue", href: "/admin/doctor-verification", icon: Stethoscope },
    { label: "Lab Verification", desc: "NABL & ISO checks", href: "/admin/laboratory-verification", icon: BadgeCheck },
    { label: "Roles & Permissions", desc: "5 admin RBAC roles", href: "/admin/roles-permissions", icon: UserCog },
    { label: "Subscriptions", desc: "Plans & billing status", href: "/admin/subscriptions", icon: CreditCard },
    { label: "Modules & Features", desc: "Portal availability", href: "/admin/modules", icon: Package },
    { label: "Platform Analytics", desc: "Non-PHI usage trends", href: "/admin/analytics", icon: Activity },
    { label: "Security Monitoring", desc: "Auth & access alerts", href: "/admin/security", icon: ShieldAlert },
    { label: "Audit Logs", desc: "Immutable event trail", href: "/admin/audit-logs", icon: ScrollText },
    { label: "Support Tickets", desc: "Complaints & helpdesk", href: "/admin/support", icon: Headset },
    { label: "Notifications", desc: "Platform admin alerts", href: "/admin/notifications", icon: Bell },
    { label: "System Config", desc: "Policies & limits", href: "/admin/configuration", icon: Settings },
    { label: "Compliance", desc: "Verification & expiry", href: "/admin/compliance", icon: ShieldCheck },
    { label: "System Health", desc: "Live API & DB probe", href: "/admin/system-health", icon: Monitor },
    { label: "Admin Settings", desc: "Profile & security", href: "/admin/settings", icon: Settings },
  ];

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-36 rounded-2xl bg-gradient-to-r from-[#123D50] to-[#087E8B] animate-pulse" />
        <LoadingSkeleton rows={4} />
      </div>
    );
  }

  const activeLabs = labs.filter((l) => l.is_active).length;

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
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight">AAROGEN Platform Admin</h1>
              <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-[#DDF4EA] border border-white/25">
                <ShieldCheck className="w-3.5 h-3.5" />
                Zero-PHI Governance Mode
              </span>
            </div>
            <p className="text-xs sm:text-sm text-sky-100/90 mt-1.5">
              Signed in as {user?.full_name || "Platform Admin"} &bull; Multi-tenant onboarding, verification, security &amp; audit governance
            </p>
          </div>
          <button
            type="button"
            onClick={() => load()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-xs font-semibold text-white self-start md:self-auto"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </section>

      {/* Least-Privilege Privacy Notice */}
      <div className="p-4 bg-[#DDF4EA]/60 border border-[#087E8B]/20 rounded-2xl text-xs text-[#123D50] flex items-start gap-2.5">
        <ShieldCheck className="w-4 h-4 text-[#087E8B] shrink-0 mt-0.5" />
        <div>
          <strong>Strict Clinical Data Separation:</strong> Platform Admin is an administrative role. Patient medical history, diagnoses, prescriptions, and decrypted diagnostic reports are never exposed here.
        </div>
      </div>

      {/* Live KPI Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Registered Organizations" value={labs.length} subtext="Live tenant count" iconName="building" tone="navy" />
        <StatCard label="Active Laboratories" value={activeLabs} subtext="RLS tenant-isolated" iconName="flask" tone="teal" />
        <StatCard
          label="Backend API Health"
          value={health ? health.status.toUpperCase() : "UNREACHABLE"}
          subtext={health?.database_connected ? "Database connected" : "Check /system-health"}
          iconName="monitor"
          tone={health?.database_connected ? "success" : "warning"}
        />
        <StatCard label="Platform Version" value={health?.version || "—"} subtext={health?.environment || "Environment"} iconName="shieldCheck" tone="navy" />
      </section>

      {/* Quick Navigation to All 16 Sub-Modules */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Administrative Modules</h2>
          <StatusBadge label="17 Modules" tone="info" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {quickLinks.map((lnk) => {
            const Icon = lnk.icon;
            return (
              <Link
                key={lnk.href}
                href={lnk.href}
                className="group flex items-center justify-between gap-2 p-3 rounded-xl bg-[#F3F8FA] hover:bg-white border border-slate-200 hover:border-[#087E8B]/40 hover:shadow-md transition-all"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4" />
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-[#123D50] truncate">{lnk.label}</div>
                    <div className="text-[10px] text-[#647782] truncate">{lnk.desc}</div>
                  </div>
                </div>
                <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-[#087E8B] shrink-0" />
              </Link>
            );
          })}
        </div>
      </section>

      {/* Live Organizations Table */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Registered Laboratory Tenants</h2>
          <Link href="/admin/organizations" className="text-xs font-semibold text-[#087E8B] hover:underline">
            Manage Organizations &rarr;
          </Link>
        </div>
        {labs.length === 0 ? (
          <EmptyState title="No Registered Organizations" description="Onboarded laboratories will appear here." />
        ) : (
          <DataTable
            rows={labs}
            rowKey={(r) => r.id}
            columns={[
              { key: "name", header: "Organization", render: (r) => <span className="font-bold text-[#123D50]">{r.name}</span> },
              { key: "code", header: "Code", render: (r) => <code className="font-mono text-xs">{r.code}</code> },
              { key: "license", header: "License", render: (r) => r.license_number },
              { key: "status", header: "Status", render: (r) => <StatusBadge label={r.is_active ? "Active" : "Suspended"} tone={r.is_active ? "success" : "error"} /> },
            ]}
          />
        )}
      </section>
    </div>
  );
}
