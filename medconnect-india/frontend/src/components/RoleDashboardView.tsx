"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/lib/auth-context";
import { getLaboratoryMetrics, LaboratoryMetrics } from "@/features/laboratory/services/laboratory.service";

export interface DashboardSection {
  title: string;
  description: string;
  status: "LIVE_API" | "WORKBENCH_LINK" | "PHASE_6_UNAVAILABLE";
  href?: string;
}

interface RoleDashboardProps {
  title: string;
  subtitle: string;
  requiredRole?: string;
  isLabRole?: boolean;
  isUpcomingPhase6?: boolean;
  introImage?: {
    src: string;
    alt: string;
    heading: string;
    summary: string;
  };
  statusBadges?: string[];
  sections: DashboardSection[];
}

export function RoleDashboardView({
  title,
  subtitle,
  requiredRole,
  isLabRole = false,
  isUpcomingPhase6 = false,
  introImage,
  statusBadges,
  sections,
}: RoleDashboardProps) {
  const { user } = useAuth();
  const activeLab = user?.memberships?.find((m) => m.is_active);
  const [metrics, setMetrics] = useState<LaboratoryMetrics>({
    patientsCount: null,
    catalogCount: null,
    reagentsCount: null,
    resourcesCount: null,
    qcLotsCount: null,
  });
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    if (!isLabRole || !activeLab || isUpcomingPhase6) return;
    const laboratoryId = activeLab.laboratory_id;
    let cancelled = false;

    async function loadRealMetrics() {
      setLoading(true);
      setApiError(null);
      try {
        const next = await getLaboratoryMetrics(laboratoryId);
        if (cancelled) return;
        setMetrics(next);
      } catch {
        if (!cancelled) {
          setApiError("Unable to reach backend API for live laboratory metrics.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadRealMetrics();
    return () => {
      cancelled = true;
    };
  }, [isLabRole, activeLab, isUpcomingPhase6]);

  return (
    <ProtectedRoute requiredRole={requiredRole}>
      <div className="space-y-6">
        {/* Header */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#123D50]">{title}</h1>
            <p className="text-sm text-slate-500 mt-1">{subtitle}</p>
          </div>
          {activeLab && (
            <div className="px-3 py-1.5 bg-[#DDF4EA] border border-[#087E8B]/20 rounded-lg text-xs font-semibold text-[#123D50]">
              Tenant: {activeLab.laboratory_name} ({activeLab.role})
            </div>
          )}
        </div>

        {/* Optional Workflow Intro Card (Text & Badges Only — Data-First) */}
        {introImage && (
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-2">
            <h2 className="font-bold text-base text-[#123D50]">{introImage.heading}</h2>
            <p className="text-sm text-slate-600 leading-relaxed">{introImage.summary}</p>
            {statusBadges && statusBadges.length > 0 && (
              <div className="pt-2 flex flex-wrap gap-1.5">
                {statusBadges.map((badge) => (
                  <span
                    key={badge}
                    className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#F3F8FA] border border-slate-200 text-[#123D50]"
                  >
                    {badge}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Phase 6 Notice */}
        {isUpcomingPhase6 && (
          <div className="p-5 bg-amber-50 border border-amber-200 rounded-xl text-sm text-amber-900">
            <div className="font-bold mb-1">Module Under Development (Phase 6)</div>
            <p>
              The backend APIs and database models for this role are not yet implemented.
              No synthetic or placeholder clinical data is shown here.
            </p>
          </div>
        )}

        {/* Real Database Metrics for Active Lab Roles */}
        {isLabRole && !isUpcomingPhase6 && (
          <div className="space-y-3">
            {apiError && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
                {apiError}
              </div>
            )}
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
              {[
                { label: "Lab Patients", val: metrics.patientsCount },
                { label: "Test Catalog", val: metrics.catalogCount },
                { label: "Reagent Items", val: metrics.reagentsCount },
                { label: "Equipment / Resources", val: metrics.resourcesCount },
                { label: "QC Lots", val: metrics.qcLotsCount },
              ].map((stat) => (
                <div
                  key={stat.label}
                  className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"
                >
                  <div className="text-xs font-medium text-slate-500">{stat.label}</div>
                  <div className="mt-1 text-2xl font-bold text-[#123D50]">
                    {loading ? "..." : stat.val !== null ? stat.val : "—"}
                  </div>
                  <div className="mt-1 text-[11px] text-[#087E8B] font-medium">
                    {stat.val !== null ? "Live DB Count" : "Restricted / No Access"}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Role Sections Grid */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {sections.map((sec) => (
            <div
              key={sec.title}
              className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between space-y-4"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-bold text-[#123D50]">{sec.title}</h2>
                  {sec.status === "LIVE_API" && (
                    <span className="px-2 py-0.5 text-[10px] font-semibold uppercase rounded bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">
                      Live API
                    </span>
                  )}
                  {sec.status === "WORKBENCH_LINK" && (
                    <span className="px-2 py-0.5 text-[10px] font-semibold uppercase rounded bg-sky-50 text-sky-700 border border-sky-200 shrink-0">
                      Workspace
                    </span>
                  )}
                  {sec.status === "PHASE_6_UNAVAILABLE" && (
                    <span className="px-2 py-0.5 text-[10px] font-semibold uppercase rounded bg-amber-50 text-amber-700 border border-amber-200 shrink-0">
                      Unavailable
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-600">{sec.description}</p>
              </div>
              {sec.href && sec.status !== "PHASE_6_UNAVAILABLE" && (
                <Link
                  href={sec.href}
                  className="inline-flex items-center justify-center px-3 py-2 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold transition-colors min-h-[40px]"
                >
                  Open Module
                </Link>
              )}
            </div>
          ))}
        </div>
      </div>
    </ProtectedRoute>
  );
}
