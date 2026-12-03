"use client";

import React, { useCallback, useEffect, useState } from "react";
import { platformAdminService } from "../services/platformAdmin.service";
import { AdminModuleHeader } from "./AdminModuleHeader";
import { ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Monitor, RefreshCw } from "lucide-react";
import type { SystemHealthStatus } from "../types/platformAdmin.types";

export function AdminSystemHealthView() {
  const [health, setHealth] = useState<SystemHealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const probe = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setHealth(await platformAdminService.getSystemHealth());
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Backend health probe failed.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    probe();
  }, [probe]);

  return (
    <div className="space-y-6">
      <AdminModuleHeader
        title="System Health & Monitoring"
        subtitle="Live backend API and database connectivity status (no secrets or credentials exposed)."
        currentPage="System Health"
        actions={
          <button
            type="button"
            onClick={probe}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Run Health Probe
          </button>
        }
      />

      {loading ? (
        <LoadingSkeleton rows={3} />
      ) : error ? (
        <ErrorState title="Health Probe Failed" message={error} onRetry={probe} />
      ) : health ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-3">
              <span className="w-10 h-10 rounded-xl bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center">
                <Monitor className="w-5 h-5" />
              </span>
              <div>
                <div className="text-sm font-bold text-[#123D50]">{health.project}</div>
                <div className="text-xs text-[#647782]">
                  Version {health.version} &bull; Environment: {health.environment}
                </div>
              </div>
            </div>
            <StatusBadge
              label={health.status.toUpperCase()}
              tone={health.status === "healthy" ? "success" : "warning"}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-3 border-t border-slate-100 text-xs">
            <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
              <div className="text-[#647782]">Database Connectivity</div>
              <div className="mt-1">
                <StatusBadge label={health.database_connected ? "Connected" : "Degraded"} tone={health.database_connected ? "success" : "error"} />
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
              <div className="text-[#647782]">API Probe Status</div>
              <div className="font-bold text-[#123D50] mt-1">200 OK</div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
              <div className="text-[#647782]">Last Checked</div>
              <div className="font-bold text-[#123D50] mt-1">{new Date(health.timestamp).toLocaleString("en-IN")}</div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
