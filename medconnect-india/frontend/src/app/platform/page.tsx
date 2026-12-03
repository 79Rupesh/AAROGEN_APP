"use client";

import React, { useEffect, useState } from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import { AppIcon, AppIconName } from "@/lib/icons";
import {
  PageHeader,
  StatCard,
  DataTable,
  SearchInput,
  FilterBar,
  StatusBadge,
  UnavailableBanner,
  LoadingSkeleton,
} from "@/components/ui";
import { ShieldCheck } from "lucide-react";

interface Laboratory {
  id: string;
  name: string;
  code: string;
  license_number: string;
  is_active: boolean;
}

const ADMIN_TABS: { id: string; label: string; iconName: AppIconName }[] = [
  { id: "OVERVIEW", label: "Overview", iconName: "dashboard" },
  { id: "LABS", label: "Laboratories", iconName: "building" },
  { id: "USERS", label: "Users", iconName: "users" },
  { id: "DOCTORS", label: "Doctors", iconName: "stethoscope" },
  { id: "VERIFICATION", label: "Verification", iconName: "badgeCheck" },
  { id: "SUBSCRIPTIONS", label: "Subscriptions", iconName: "creditCard" },
  { id: "TRANSACTIONS", label: "Transactions", iconName: "receipt" },
  { id: "ANALYTICS", label: "Platform Analytics", iconName: "analytics" },
  { id: "SECURITY", label: "Security Events", iconName: "shieldAlert" },
  { id: "AUDIT", label: "Audit Logs", iconName: "scrollText" },
  { id: "SUPPORT", label: "Support", iconName: "headset" },
  { id: "SETTINGS", label: "Settings", iconName: "settings" },
];

export default function PlatformDashboard() {
  const { user } = useAuth();
  const [labs, setLabs] = useState<Laboratory[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("OVERVIEW");
  const [search, setSearch] = useState("");

  useEffect(() => {
    async function fetchLabs() {
      if (!user) return;
      try {
        const res = await apiFetch("/laboratories");
        if (res.ok) setLabs(await res.json());
      } finally {
        setLoading(false);
      }
    }
    fetchLabs();
  }, [user]);

  const q = search.trim().toLowerCase();
  const filteredLabs = labs.filter(
    (l) => !q || l.name.toLowerCase().includes(q) || l.code.toLowerCase().includes(q)
  );
  const currentTab = ADMIN_TABS.find((t) => t.id === activeTab) || ADMIN_TABS[0];

  return (
    <ProtectedRoute requiredRole="PLATFORM_ADMIN">
      <div className="space-y-6">
        <PageHeader
          title="Platform Admin Console"
          subtitle="Multi-tenant laboratory governance with strict least-privilege (no patient PHI exposed)"
          breadcrumbs={[{ label: "Home", href: "/" }, { label: "Platform Admin" }]}
          actions={<StatusBadge label="Platform Operator Mode" tone="info" />}
        />

        <div className="p-4 bg-[#DDF4EA]/60 border border-[#087E8B]/20 rounded-xl text-xs text-[#123D50] flex items-start gap-2.5">
          <ShieldCheck className="w-4 h-4 text-[#087E8B] shrink-0 mt-0.5" />
          <div>
            <strong>Least-Privilege Enforcement:</strong> Platform administrators manage tenant onboarding and governance only. Cross-tenant patient medical records and decrypted PHI are never exposed in this console.
          </div>
        </div>

        <div className="flex flex-wrap gap-1 bg-white p-1.5 rounded-xl border border-slate-200 shadow-sm">
          {ADMIN_TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold transition-colors ${
                activeTab === tab.id ? "bg-[#123D50] text-white" : "text-[#647782] hover:text-[#123D50] hover:bg-[#F3F8FA]"
              }`}
            >
              <AppIcon name={tab.iconName} size="button" />
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {activeTab === "OVERVIEW" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
              <StatCard label="Registered Laboratories" value={labs.length} subtext="Live DB Count" iconName="building" tone="navy" loading={loading} />
              <StatCard label="Active Tenants" value={labs.filter((l) => l.is_active).length} subtext="RLS Enforced" iconName="shieldCheck" tone="success" loading={loading} />
              <StatCard label="NMC / SMS Integrations" value="Pending" subtext="Fail-Closed Default" iconName="shieldAlert" tone="warning" />
            </div>
            {loading ? (
              <LoadingSkeleton rows={3} />
            ) : (
              <DataTable
                rows={labs}
                rowKey={(r) => r.id}
                columns={[
                  { key: "name", header: "Laboratory Name", sortable: true, sortValue: (r) => r.name, render: (r) => <span className="font-semibold">{r.name}</span> },
                  { key: "code", header: "Code", render: (r) => <span className="font-mono">{r.code}</span> },
                  { key: "license", header: "License", render: (r) => r.license_number },
                  { key: "status", header: "Status", render: (r) => <StatusBadge label={r.is_active ? "Active" : "Suspended"} tone={r.is_active ? "success" : "error"} /> },
                ]}
              />
            )}
          </div>
        )}

        {activeTab === "LABS" && (
          <div className="space-y-4">
            <FilterBar>
              <SearchInput value={search} onChange={setSearch} placeholder="Search laboratory name or code..." />
            </FilterBar>
            <DataTable
              rows={filteredLabs}
              rowKey={(r) => r.id}
              columns={[
                { key: "name", header: "Laboratory Name", sortable: true, sortValue: (r) => r.name, render: (r) => <span className="font-semibold">{r.name}</span> },
                { key: "code", header: "Code", render: (r) => <span className="font-mono">{r.code}</span> },
                { key: "license", header: "License", render: (r) => r.license_number },
                { key: "status", header: "Status", render: (r) => <StatusBadge label={r.is_active ? "Active" : "Suspended"} tone={r.is_active ? "success" : "error"} /> },
              ]}
            />
          </div>
        )}

        {activeTab !== "OVERVIEW" && activeTab !== "LABS" && (
          <UnavailableBanner
            title={`${currentTab.label} — Not available yet`}
            detail="Dedicated platform-admin APIs for global user directory, doctor NMC/HPR verification queue, subscriptions, transactions, and aggregated non-PHI telemetry are pending backend implementation."
            requirement={`Phase 6 Platform Admin APIs (${currentTab.label})`}
          />
        )}
      </div>
    </ProtectedRoute>
  );
}
