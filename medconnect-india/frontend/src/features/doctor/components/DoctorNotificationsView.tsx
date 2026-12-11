"use client";

import React, { useMemo, useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge, UnavailableBanner } from "@/components/ui";
import { Bell, CheckCheck } from "lucide-react";

export function DoctorNotificationsView() {
  const { notifications, isLoading, error, refresh } = useDoctorPortalData({ notifications: true });
  const [filter, setFilter] = useState("ALL");
  const [readIds, setReadIds] = useState<Set<string>>(new Set());

  const filtered = useMemo(() => {
    if (filter === "ALL") return notifications;
    return notifications.filter((n) => n.event_type.includes(filter));
  }, [notifications, filter]);

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Notifications"
        subtitle="Real-time consent approvals, rejections, revocations, and request events for your account."
        currentPage="Notifications"
        actions={
          notifications.length > 0 ? (
            <button
              type="button"
              onClick={() => setReadIds(new Set(notifications.map((n) => n.id)))}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-[#123D50]"
            >
              <CheckCheck className="w-4 h-4 text-[#087E8B]" />
              Mark All Read (Session)
            </button>
          ) : undefined
        }
      />

      <UnavailableBanner
        title="Persistent Notification Read-State Pending Backend Endpoint"
        detail="Events below are fetched live from GET /api/v1/doctors/notifications. Read/unread markers are tracked in your active browser session until persistent notification state is added."
        requirement="PATCH /api/v1/doctors/notifications/{id}/read"
      />

      <div className="flex flex-wrap gap-2">
        {["ALL", "APPROVED", "REJECTED", "REVOKED", "REQUESTED"].map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setFilter(cat)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
              filter === cat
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
        <EmptyState title="No Notifications" description="No consent or security notifications match this filter." />
      ) : (
        <div className="space-y-3">
          {filtered.map((n) => {
            const isRead = readIds.has(n.id);
            return (
              <div
                key={n.id}
                className={`rounded-2xl border p-4 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                  isRead ? "bg-white border-slate-200" : "bg-[#F3F8FA] border-[#087E8B]/30"
                }`}
              >
                <div className="flex items-start gap-3">
                  <span className="w-9 h-9 rounded-xl bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center shrink-0">
                    <Bell className="w-4 h-4" />
                  </span>
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-bold text-[#123D50]">{n.event_type.replace(/_/g, " ")}</span>
                      {!isRead && <StatusBadge label="Unread" tone="success" />}
                    </div>
                    <p className="text-[11px] text-[#647782] mt-1">
                      {new Date(n.created_at).toLocaleString("en-IN")}
                    </p>
                  </div>
                </div>
                {!isRead && (
                  <button
                    type="button"
                    onClick={() => setReadIds((prev) => new Set(prev).add(n.id))}
                    className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-[#123D50] shrink-0"
                  >
                    Mark Read
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
