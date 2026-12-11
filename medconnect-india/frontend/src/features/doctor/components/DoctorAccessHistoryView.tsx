"use client";

import React from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { History } from "lucide-react";

export function DoctorAccessHistoryView() {
  const { requests, notifications, isLoading, error, refresh } = useDoctorPortalData({ requests: true, notifications: true });

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Access History"
        subtitle="Immutable, read-only audit log of your patient record consent requests and authorization events."
        currentPage="Access History"
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 text-xs text-[#647782] flex items-center gap-2">
        <History className="w-4 h-4 text-[#087E8B] shrink-0" />
        <span>
          Only your own doctor account&apos;s authorization and audit events are displayed. Audit entries are append-only and cannot be edited or deleted.
        </span>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load access history" message={error} onRetry={refresh} />
      ) : requests.length === 0 && notifications.length === 0 ? (
        <EmptyState
          title="No Access History Recorded"
          description="Consent requests, approvals, expirations, and revocations for your account will appear here."
        />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#F3F8FA] text-[#647782] uppercase tracking-wider border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-semibold">Patient</th>
                <th className="px-4 py-3 font-semibold">Scope &amp; Purpose</th>
                <th className="px-4 py-3 font-semibold">Requested At</th>
                <th className="px-4 py-3 font-semibold">Expires At</th>
                <th className="px-4 py-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {requests.map((req) => (
                <tr key={req.id} className="hover:bg-[#F3F8FA]/60">
                  <td className="px-4 py-3">
                    <div className="font-bold text-[#123D50]">{req.patient_name}</div>
                    <div className="font-mono text-[11px] text-[#647782]">{req.permanent_patient_id}</div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-semibold text-[#172B36]">{req.scope}</div>
                    <div className="text-[#647782]">{req.purpose || "Clinical review"}</div>
                  </td>
                  <td className="px-4 py-3 text-[#647782]">{new Date(req.created_at).toLocaleString("en-IN")}</td>
                  <td className="px-4 py-3 text-[#647782]">{new Date(req.expires_at).toLocaleString("en-IN")}</td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      label={req.status}
                      tone={req.status === "ACTIVE" ? "success" : req.status === "PENDING" ? "warning" : "neutral"}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
