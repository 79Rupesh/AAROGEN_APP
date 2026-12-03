"use client";

import React, { useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { doctorService } from "../services/doctor.service";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { DoctorVaultPanel } from "./DoctorVaultPanel";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { KeyRound, Lock } from "lucide-react";

export function DoctorSettingsView() {
  const { user, overview, refresh } = useDoctorPortalData();
  const [resetMsg, setResetMsg] = useState<string | null>(null);
  const [resetErr, setResetErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handlePasswordReset() {
    const email = overview?.email || user?.email;
    if (!email) return;
    setBusy(true);
    setResetMsg(null);
    setResetErr(null);
    try {
      const res = await doctorService.requestPasswordReset(email);
      setResetMsg(res.message || "Password reset instructions dispatched if eligible.");
    } catch (err: unknown) {
      setResetErr(err instanceof Error ? err.message : "Failed to initiate password reset.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Doctor Settings & Security"
        subtitle="Manage account security, password reset, and X25519 cryptographic vault preferences."
        currentPage="Settings"
      />

      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2.5">
          <div className="font-bold text-[#123D50] flex items-center gap-1.5">
            <Lock className="w-4 h-4 text-[#087E8B]" />
            Password Management
          </div>
          <p className="text-[#647782]">
            Signed in as <strong>{overview?.email || user?.email}</strong>.
          </p>
          <button
            type="button"
            onClick={handlePasswordReset}
            disabled={busy}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white font-semibold"
          >
            <KeyRound className="w-3.5 h-3.5" />
            {busy ? "Requesting..." : "Request Password Reset"}
          </button>
          {resetMsg && <div className="text-emerald-800 font-medium">{resetMsg}</div>}
          {resetErr && <div className="text-rose-800 font-medium">{resetErr}</div>}
        </div>

        <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2.5">
          <div className="font-bold text-[#123D50]">Active Session Protection</div>
          <p className="text-[#647782]">
            Protected via HttpOnly cookies, CSRF double-submit tokens, and 15-minute inactivity auto-logout.
          </p>
          <StatusBadge label="Session Protected" tone="success" />
        </div>
      </section>

      <DoctorVaultPanel overview={overview} onChanged={refresh} />

      <UnavailableBanner
        title="Multi-Device Sessions & Notification Preferences Pending Backend API"
        detail="Listing/terminating other active sessions and saving custom notification preferences await dedicated backend endpoints."
        requirement="GET /api/v1/auth/sessions & PUT /api/v1/doctors/settings/preferences"
      />
    </div>
  );
}
