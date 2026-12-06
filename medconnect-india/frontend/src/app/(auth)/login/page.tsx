"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { getDefaultRouteForUser } from "@/lib/navigation";
import { PasswordField } from "@/components/ui";
import { BrandLogo } from "@/components/BrandLogo";
import Image from "next/image";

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
        router.replace(getDefaultRouteForUser(result.user ?? null));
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
            <BrandLogo size={38} priority />
            <span className="font-bold text-lg text-[#123D50]">
              AARO<span className="text-[#12B8DC]">GEN</span>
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

        <form onSubmit={handleSubmit} className="space-y-4">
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
            <Link href="/reset-password" className="text-[#647782] hover:text-[#123D50]">
              Forgot password?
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

      <aside className="relative hidden overflow-hidden bg-[#103848] lg:col-span-6 lg:block">
        <Image src="/assets/doctor-reviewing-reports.webp" alt="" fill sizes="(min-width: 1024px) 500px, 0px" priority className="object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#092c38] via-[#113841]/45 to-transparent" />
        <div className="absolute inset-x-0 bottom-0 p-10 text-white">
          <h2 className="text-3xl font-semibold tracking-tight">Your care, connected.</h2>
          <p className="mt-3 max-w-sm text-sm leading-relaxed text-teal-50">
            Find your reports, review patient requests or open your laboratory worklist from one account.
          </p>
        </div>
      </aside>
    </div>
  );
}
