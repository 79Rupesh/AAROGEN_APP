"use client";

import React, { useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { platformAdminService } from "../services/platformAdmin.service";
import { AdminModuleHeader } from "./AdminModuleHeader";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { KeyRound, Lock } from "lucide-react";

export function AdminSettingsView() {
  const { user } = useAuth();
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  async function handlePasswordReset() {
    if (!user?.email) return;
    setBusy(true);
    setMsg(null);
    setErr(null);
    try {
      const res = await platformAdminService.requestPasswordReset(user.email);
      setMsg(res.message || "Password reset instructions dispatched if eligible.");
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Failed to initiate password reset.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <AdminModuleHeader
        title="Admin Profile & Settings"
        subtitle="Manage administrator account security, password reset, and active session protection."
        currentPage="Settings"
      />

      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2.5">
          <div className="font-bold text-[#123D50] flex items-center gap-1.5">
            <Lock className="w-4 h-4 text-[#087E8B]" />
            Administrator Account
          </div>
          <p className="text-[#647782]">
            Signed in as <strong>{user?.full_name}</strong> ({user?.email}).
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
          {msg && <div className="text-emerald-800 font-medium">{msg}</div>}
          {err && <div className="text-rose-800 font-medium">{err}</div>}
        </div>

        <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2.5">
          <div className="font-bold text-[#123D50]">Session Security</div>
          <p className="text-[#647782]">
            Protected by HttpOnly cookies, CSRF double-submit tokens, and 15-minute inactivity auto-logout.
          </p>
          <StatusBadge label="Platform Admin Session Protected" tone="success" />
        </div>
      </section>

      <UnavailableBanner
        title="Admin Login History & Multi-Device Session Controls Pending"
        detail="Listing historical admin logins and terminating remote sessions require /api/v1/auth/sessions."
        requirement="GET /api/v1/auth/sessions & GET /api/v1/auth/login-history"
      />
    </div>
  );
}
