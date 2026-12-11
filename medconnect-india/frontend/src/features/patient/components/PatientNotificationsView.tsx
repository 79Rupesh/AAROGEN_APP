"use client";

import React, { useMemo, useState } from "react";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge, UnavailableBanner } from "@/components/ui";
import { Bell, CheckCheck } from "lucide-react";
import type { PatientNotificationItem } from "../types/patient.types";

export function PatientNotificationsView() {
  const { reports, history, isLoading, error, refresh } = usePatientPortalData({ reports: true, history: true });
  const [category, setCategory] = useState<"ALL" | "REPORT" | "CONSENT" | "SECURITY">("ALL");
  const [readIds, setReadIds] = useState<Set<string>>(new Set());

  const items = useMemo<PatientNotificationItem[]>(() => {
    const consentItems: PatientNotificationItem[] = history.map((ev) => {
      const isSecurity = ev.event_type.includes("KEY") || ev.event_type.includes("REVOKE");
      return {
        id: `hist-${ev.id}`,
        category: isSecurity ? "SECURITY" : "CONSENT",
        title: ev.event_type.replace(/_/g, " "),
        description:
          typeof ev.details?.scope === "string"
            ? `Consent scope: ${ev.details.scope}`
            : "Recorded in AAROGEN patient consent & security audit log.",
        timestamp: ev.created_at,
        read: readIds.has(`hist-${ev.id}`),
      };
    });

    const reportItems: PatientNotificationItem[] = reports.map((rep) => ({
      id: `rep-${rep.report_id}`,
      category: "REPORT",
      title: `New Medical Report: ${rep.test_title}`,
      description: `${rep.report_number} published by ${rep.laboratory_name}`,
      timestamp: rep.reported_at,
      read: readIds.has(`rep-${rep.report_id}`),
    }));

    return [...consentItems, ...reportItems].sort(
      (a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
    );
  }, [history, reports, readIds]);

  const filtered = useMemo(() => {
    if (category === "ALL") return items;
    return items.filter((i) => i.category === category);
  }, [items, category]);

  function markAllRead() {
    setReadIds(new Set(items.map((i) => i.id)));
  }

  function markOneRead(id: string) {
    setReadIds((prev) => new Set(prev).add(id));
  }

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Notifications"
        subtitle="Real report publications, consent updates, and security audit events."
        currentPage="Notifications"
        actions={
          items.length > 0 ? (
            <button
              type="button"
              onClick={markAllRead}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-[#F3F8FA] text-xs font-semibold text-[#123D50]"
            >
              <CheckCheck className="w-4 h-4 text-[#087E8B]" />
              Mark All Read (Session)
            </button>
          ) : undefined
        }
      />

      <UnavailableBanner
        title="Persistent Notification Read-State Pending Backend Endpoint"
        detail="Events below are fetched live from your consent audit trail and published reports. Read/unread status is currently tracked in your active browser session until a dedicated notification inbox API is added."
        requirement="GET /api/v1/patients/me/notifications & PATCH /api/v1/patients/me/notifications/{id}/read"
      />

      <div className="flex flex-wrap gap-2">
        {(["ALL", "REPORT", "CONSENT", "SECURITY"] as const).map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setCategory(cat)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
              category === cat
                ? "bg-[#087E8B] text-white border-[#087E8B]"
                : "bg-white text-[#123D50] border-slate-200 hover:bg-[#F3F8FA]"
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load notifications" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No Notifications"
          description="No healthcare, consent, or security notifications match the selected category."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <div
              key={item.id}
              className={`rounded-2xl border p-4 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                item.read ? "bg-white border-slate-200" : "bg-[#F3F8FA] border-[#087E8B]/30"
              }`}
            >
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-xl bg-[#E1EEF4] text-[#123D50] flex items-center justify-center shrink-0">
                  <Bell className="w-4 h-4" />
                </div>
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-bold text-[#123D50]">{item.title}</span>
                    <StatusBadge label={item.category} tone={item.category === "SECURITY" ? "warning" : "info"} />
                    {!item.read && <StatusBadge label="Unread" tone="success" />}
                  </div>
                  <p className="text-xs text-[#647782] mt-1">{item.description}</p>
                  <p className="text-[11px] text-slate-400 mt-1">
                    {new Date(item.timestamp).toLocaleString("en-IN")}
                  </p>
                </div>
              </div>
              {!item.read && (
                <button
                  type="button"
                  onClick={() => markOneRead(item.id)}
                  className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-[#123D50] hover:bg-slate-50 shrink-0"
                >
                  Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
