"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { getDefaultRouteForUser } from "@/lib/navigation";
import { PasswordField } from "@/components/ui";
import { ShieldCheck, CreditCard, Stethoscope, FlaskConical } from "lucide-react";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { login } = useAuth();
  const router = useRouter();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const result = await login(email, password);
      if (result.success) {
        // The server remains authoritative; this only selects the matching UI entry point.
        router.push(getDefaultRouteForUser(result.user ?? null));
      } else {
        setError(result.error || "Authentication failed");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="max-w-5xl mx-auto my-6 sm:my-10 bg-white border border-slate-200 rounded-2xl shadow-sm overflow-hidden grid lg:grid-cols-12">
      {/* Left: Login Form */}
      <div className="lg:col-span-6 p-6 sm:p-10 flex flex-col justify-center">
        <div className="mb-7">
          <div className="inline-flex items-center gap-2 mb-3">
            <span className="h-8 w-8 rounded-lg bg-[#123D50] flex items-center justify-center text-[#DDF4EA] font-bold">
              +
            </span>
            <span className="font-bold text-lg text-[#123D50]">
              AARO<span className="text-[#087E8B]">GEN</span>
            </span>
          </div>
          <h1 className="text-2xl font-bold text-[#172B36] tracking-tight">Log in to your account</h1>
          <p className="text-sm text-[#647782] mt-1">
            Access your Patient, Doctor, or Laboratory workspace
          </p>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-5 p-3.5 bg-rose-50 border border-rose-200 rounded-xl text-xs sm:text-sm text-rose-800"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div className="space-y-1">
            <label htmlFor="email" className="block text-xs font-semibold text-[#172B36]">
              Registered Email Address <span className="text-rose-600">*</span>
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3.5 py-2.5 bg-[#F3F8FA] border border-slate-300 rounded-xl text-sm text-[#172B36] focus:bg-white focus:border-[#087E8B] transition-colors"
              placeholder="name@example.com"
            />
          </div>

          <PasswordField
            id="password"
            label="Password"
            value={password}
            onChange={setPassword}
            placeholder="Enter your password"
          />

          <div className="flex items-center justify-between text-xs pt-0.5">
            <Link href="/patient/recover" className="font-semibold text-[#087E8B] hover:underline">
              Recover Health ID
            </Link>
            <Link href="/contact" className="text-[#647782] hover:text-[#123D50]">
              Need help signing in?
            </Link>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-3 px-4 bg-[#087E8B] hover:bg-[#0B5F70] disabled:bg-slate-400 text-white font-semibold text-sm rounded-xl shadow-sm transition-colors flex items-center justify-center gap-2 min-h-[46px]"
          >
            {isSubmitting ? (
              <>
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                <span>Signing in...</span>
              </>
            ) : (
              <span>Sign In</span>
            )}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-100 text-center text-xs text-[#647782]">
          New to AAROGEN?{" "}
          <Link href="/register" className="font-semibold text-[#087E8B] hover:text-[#123D50]">
            Create an Account
          </Link>
        </div>
      </div>

      {/* Right: Platform Preview Panel (Vesper-inspired Medical Navy) */}
      <div className="hidden lg:flex lg:col-span-6 bg-gradient-to-br from-[#123D50] to-[#087E8B] p-10 text-white flex-col justify-between">
        <div className="space-y-2">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#DDF4EA]">
            Connected Healthcare Platform
          </div>
          <h2 className="text-2xl font-bold leading-snug">
            One secure account for health cards, reports &amp; clinical workflows
          </h2>
          <p className="text-xs text-slate-200 leading-relaxed">
            Authenticated via HttpOnly cookies with CSRF protection and zero localStorage tokens.
          </p>
        </div>

        <div className="bg-white/10 border border-white/15 rounded-2xl p-5 space-y-3 text-xs">
          <div className="flex items-center justify-between pb-2 border-b border-white/15">
            <span className="font-bold text-[#DDF4EA]">Role Workspaces</span>
            <span className="px-2 py-0.5 rounded-full bg-white/15 text-[10px]">RBAC + RLS</span>
          </div>
          <div className="flex items-center gap-2.5">
            <CreditCard className="w-4 h-4 text-[#DDF4EA]" />
            <span>Patient Portal: Permanent Health ID, QR Card &amp; Encrypted Vault</span>
          </div>
          <div className="flex items-center gap-2.5">
            <Stethoscope className="w-4 h-4 text-[#DDF4EA]" />
            <span>Doctor Portal: Consent Requests &amp; Ed25519 Verification</span>
          </div>
          <div className="flex items-center gap-2.5">
            <FlaskConical className="w-4 h-4 text-[#DDF4EA]" />
            <span>Laboratory Suite: Intake, QC, Signing &amp; Inventory</span>
          </div>
          <div className="flex items-center gap-2.5 pt-1 text-[#DDF4EA]">
            <ShieldCheck className="w-4 h-4" />
            <span>Zero-Knowledge PDF Decryption in Browser</span>
          </div>
        </div>
      </div>
    </div>
  );
}
