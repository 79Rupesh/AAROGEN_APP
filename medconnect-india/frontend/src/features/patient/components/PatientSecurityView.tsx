"use client";

import React, { useState } from "react";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { patientService } from "../services/patient.service";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { PatientVaultPanel } from "./PatientVaultPanel";
import { ActivityTimeline, EmptyState, StatusBadge, UnavailableBanner } from "@/components/ui";
import { KeyRound, Lock, ShieldCheck } from "lucide-react";

export function PatientSecurityView() {
  const { user, card, history } = usePatientPortalData();
  const [resetMessage, setResetMessage] = useState<string | null>(null);
  const [resetError, setResetError] = useState<string | null>(null);
  const [resetBusy, setResetBusy] = useState(false);

  async function handleRequestPasswordReset() {
    if (!user?.email) return;
    setResetBusy(true);
    setResetMessage(null);
    setResetError(null);
    try {
      const res = await patientService.requestPasswordReset(user.email);
      setResetMessage(res.message || "Password reset instructions dispatched if the account is eligible.");
    } catch (err: unknown) {
      setResetError(err instanceof Error ? err.message : "Failed to initiate password reset.");
    } finally {
      setResetBusy(false);
    }
  }

  const securityEvents = history.slice(0, 8).map((ev) => ({
    id: ev.id,
    title: ev.event_type.replace(/_/g, " "),
    timestamp: new Date(ev.created_at).toLocaleString("en-IN"),
    tone: (ev.event_type.includes("REVOKED") ? "warning" : "info") as "warning" | "info",
    description: "Verified server-side audit log entry",
  }));

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Security & Privacy"
        subtitle="Manage your zero-knowledge decryption vault, account verification, and data access audit."
        currentPage="Security"
      />

      {/* A. Account Security & Cryptographic Vault */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="w-5 h-5 text-[#087E8B]" />
            <h2 className="text-sm font-bold text-[#123D50]">Account Security</h2>
          </div>
          <StatusBadge
            label={card?.permanent_patient_id ? "Patient Identity Verified" : "Verification Pending"}
            tone={card?.permanent_patient_id ? "success" : "warning"}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2">
            <div className="font-bold text-[#123D50] flex items-center gap-1.5">
              <Lock className="w-4 h-4 text-[#087E8B]" />
              Password Management
            </div>
            <p className="text-[#647782]">
              Signed in as <strong>{user?.email}</strong>. Password resets use server-verified tokens.
            </p>
            <button
              type="button"
              onClick={handleRequestPasswordReset}
              disabled={resetBusy}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white font-semibold"
            >
              <KeyRound className="w-3.5 h-3.5" />
              {resetBusy ? "Requesting..." : "Request Password Reset"}
            </button>
            {resetMessage && <div className="text-emerald-800 font-medium">{resetMessage}</div>}
            {resetError && <div className="text-rose-800 font-medium">{resetError}</div>}
          </div>

          <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2">
            <div className="font-bold text-[#123D50]">Current Browser Session</div>
            <p className="text-[#647782]">
              Authenticated via HttpOnly Cookies + CSRF Double-Submit Protection with 15-minute inactivity auto-logout.
            </p>
            <StatusBadge label="Active Session Protected" tone="success" />
          </div>
        </div>
      </section>

      <PatientVaultPanel />

      {/* B & C. Active Sessions & Login History */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <UnavailableBanner
          title="Multi-Device Active Sessions Pending Backend API"
          detail="Your current session is protected by HttpOnly cookies. Listing and remotely terminating other active device sessions requires a dedicated session-management endpoint."
          requirement="GET /api/v1/auth/sessions & DELETE /api/v1/auth/sessions/{id}"
        />
        <UnavailableBanner
          title="Login History Log Pending Backend API"
          detail="AAROGEN does not fabricate device or IP login history. Detailed historical login events await a dedicated audit endpoint."
          requirement="GET /api/v1/auth/login-history"
        />
      </div>

      {/* D & E. Security Alerts & Data Access Overview */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-sm font-bold text-[#123D50]">Privacy &amp; Data Access Audit Trail</h2>
        {securityEvents.length === 0 ? (
          <EmptyState
            title="No Recorded Access Events"
            description="Consent grants, approvals, rejections, and revocations will appear in this audit trail."
          />
        ) : (
          <ActivityTimeline items={securityEvents} />
        )}
      </section>
    </div>
  );
}
