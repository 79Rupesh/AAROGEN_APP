"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getDefaultRouteForUser } from "@/lib/navigation";
import { useAuth } from "@/lib/auth-context";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { DigitalPatientCard } from "@/components/DigitalPatientCard";
import { Check, CreditCard, Phone, ShieldCheck, User } from "lucide-react";

export default function RegisterPage() {
  const [activeTab, setActiveTab] = useState<"PATIENT" | "DOCTOR" | "STAFF">("PATIENT");
  const [patientRegMode, setPatientRegMode] = useState<"EMAIL" | "OTP">("EMAIL");

  // Patient registration state
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [isRequestingOtp, setIsRequestingOtp] = useState(false);

  // Success state for patient
  const [registeredCard, setRegisteredCard] = useState<{
    permanent_patient_id: string;
    full_name: string;
    card_status: string;
    card_issued_at?: string;
    qr_payload: Record<string, unknown>;
  } | null>(null);

  // Common form states
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { register } = useAuth();
  const router = useRouter();

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (cooldown > 0) {
      timer = setTimeout(() => setCooldown(cooldown - 1), 1000);
    }
    return () => clearTimeout(timer);
  }, [cooldown]);

  // Handle Request OTP for Patient Registration
  const handleRequestOtp = async () => {
    if (!phone || phone.length < 10) {
      setError("Please enter a valid 10-digit mobile number.");
      return;
    }
    setError(null);
    setIsRequestingOtp(true);
    try {
      const res = await apiFetch("/patients/otp/request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          phone_number: phone,
          purpose: "REGISTRATION",
        }),
      });
      if (!res.ok) {
        throw new Error(await getApiErrorMessage(res, "OTP verification could not be started."));
      }
      setOtpSent(true);
      setCooldown(60);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to request OTP.");
    } finally {
      setIsRequestingOtp(false);
    }
  };

  // Handle Patient Registration Submit
  const handlePatientSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!otpCode || otpCode.length !== 6) {
      setError("Please enter the 6-digit verification code sent to your mobile.");
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await apiFetch("/patients/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: fullName.trim(),
          phone_number: phone.trim(),
          otp_code: otpCode.trim(),
          email: email.trim() ? email.trim() : undefined,
          password: password ? password : undefined,
        }),
      });
      if (!res.ok) {
        throw new Error(await getApiErrorMessage(res, "Registration could not be completed."));
      }
      const data = await res.json();
      setRegisteredCard(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Registration failed. Please check your OTP and try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handle Laboratory Staff Registration Submit
  const handleStaffSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await register(email, password, fullName, activeTab === "PATIENT" ? undefined : phone, activeTab);
      if (result.success) {
        router.replace(getDefaultRouteForUser(result.user ?? null));
      } else {
        setError(result.error || "Registration failed.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto my-12 bg-white p-6 sm:p-8 border border-slate-200 rounded-2xl shadow-xl">
      <div className="text-center mb-6">
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
          Join AAROGEN
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          National Interoperable Diagnostic Healthcare Platform
        </p>
      </div>

      {/* Role Selection Tabs */}
      {!registeredCard && (
        <div className="flex flex-wrap bg-slate-100 p-1 rounded-xl mb-6 text-xs sm:text-sm font-semibold gap-1">
          <button
            type="button"
            onClick={() => {
              setActiveTab("PATIENT");
              setError(null);
            }}
            className={`flex-1 py-2 px-2 rounded-lg transition flex items-center justify-center gap-1.5 ${
              activeTab === "PATIENT"
                ? "bg-white text-[#087E8B] shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <CreditCard className="w-4 h-4" />
            Patient
          </button>
          <button
            type="button"
            onClick={() => {
              setActiveTab("DOCTOR");
              setError(null);
            }}
            className={`flex-1 py-2 px-2 rounded-lg transition flex items-center justify-center gap-1.5 ${
              activeTab === "DOCTOR"
                ? "bg-white text-[#087E8B] shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <User className="w-4 h-4" />
            Doctor
          </button>
          <button
            type="button"
            onClick={() => {
              setActiveTab("STAFF");
              setError(null);
            }}
            className={`flex-1 py-2 px-2 rounded-lg transition flex items-center justify-center gap-1.5 ${
              activeTab === "STAFF"
                ? "bg-white text-[#087E8B] shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <ShieldCheck className="w-4 h-4" />
            Laboratory
          </button>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-start space-x-2"
        >
          <span className="font-bold text-sm">&bull;</span>
          <span>{error}</span>
        </div>
      )}

      {/* SUCCESS SCREEN: DIGITAL PATIENT CARD ISSUED */}
      {registeredCard ? (
        <div className="space-y-6">
          <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-center">
            <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-emerald-100 text-emerald-700 mb-1">
              <Check className="w-5 h-5" />
            </span>
            <h3 className="text-base font-bold text-slate-900">
              Permanent Patient Health ID Issued!
            </h3>
            <p className="text-xs text-emerald-800 mt-0.5">
              Your verified AAROGEN identity is active across all participating laboratories.
            </p>
          </div>

          <DigitalPatientCard
            permanentPatientId={registeredCard.permanent_patient_id}
            fullName={registeredCard.full_name}
            cardStatus={registeredCard.card_status}
            cardIssuedAt={registeredCard.card_issued_at}
            qrPayload={registeredCard.qr_payload}
          />

          <div className="pt-2 flex flex-col sm:flex-row gap-3">
            <Link
              href="/patient"
              className="flex-1 py-2.5 px-4 bg-sky-600 hover:bg-sky-700 text-white text-center font-medium text-sm rounded-lg shadow-sm transition"
            >
              Open Patient Portal
            </Link>
            <Link
              href="/login"
              className="py-2.5 px-4 border border-slate-300 hover:bg-slate-50 text-slate-700 text-center text-xs font-semibold rounded-lg transition"
            >
              Sign In to Account
            </Link>
          </div>
        </div>
      ) : activeTab === "PATIENT" ? (
        <div className="space-y-4">
          <div className="flex gap-2 text-xs bg-[#F3F8FA] p-1 rounded-xl border border-slate-200">
            <button
              type="button"
              onClick={() => { setPatientRegMode("EMAIL"); setError(null); }}
              className={`flex-1 py-2 px-3 rounded-lg font-semibold transition ${
                patientRegMode === "EMAIL" ? "bg-[#123D50] text-white" : "text-[#647782] hover:text-[#123D50]"
              }`}
            >
              Email &amp; Password (Instant)
            </button>
            <button
              type="button"
              onClick={() => { setPatientRegMode("OTP"); setError(null); }}
              className={`flex-1 py-2 px-3 rounded-lg font-semibold transition ${
                patientRegMode === "OTP" ? "bg-[#123D50] text-white" : "text-[#647782] hover:text-[#123D50]"
              }`}
            >
              Mobile OTP Verification
            </button>
          </div>

          {patientRegMode === "EMAIL" ? (
            <form onSubmit={handleStaffSubmit} className="space-y-4">
              <div className="p-3 rounded-xl bg-[#DDF4EA]/70 border border-[#087E8B]/20 text-xs text-[#123D50]">
                Create your Patient account instantly with email &amp; password (recommended in local mode without a live SMS gateway). Your Permanent Health ID is issued automatically in the Patient Portal.
              </div>
              <div>
                <label htmlFor="patient-name" className="block text-xs font-semibold text-[#172B36] mb-1">Full Name *</label>
                <input id="patient-name" autoComplete="name" type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full px-3.5 py-2.5 bg-[#F3F8FA] border border-slate-300 rounded-xl text-sm" placeholder="Rahul Kumar Sharma" />
              </div>
              <div>
                <label htmlFor="patient-email" className="block text-xs font-semibold text-[#172B36] mb-1">Email Address *</label>
                <input id="patient-email" autoComplete="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3.5 py-2.5 bg-[#F3F8FA] border border-slate-300 rounded-xl text-sm" placeholder="patient@example.com" />
              </div>
              <div>
                <label htmlFor="patient-password" className="block text-xs font-semibold text-[#172B36] mb-1">Password (min 8 chars) *</label>
                <input id="patient-password" autoComplete="new-password" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3.5 py-2.5 bg-[#F3F8FA] border border-slate-300 rounded-xl text-sm" placeholder="Minimum 8 characters" />
              </div>
              <button type="submit" disabled={isSubmitting} className="w-full py-3 px-4 bg-[#087E8B] hover:bg-[#0B5F70] text-white font-semibold text-sm rounded-xl">
                {isSubmitting ? "Creating Account..." : "Create Patient Account"}
              </button>
            </form>
          ) : (
        /* PATIENT REGISTRATION FORM WITH OTP */
        <form onSubmit={handlePatientSubmit} className="space-y-4">
          <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
            <strong>SMS Notice:</strong> Real mobile OTP delivery requires configured Twilio credentials. In local development (mock SMS mode), use <strong>Email &amp; Password</strong> above.
          </div>
          <div>
            <label htmlFor="p_fullName" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
              Full Legal Name *
            </label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                id="p_fullName"
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full pl-9 pr-3.5 py-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
                placeholder="Rahul Kumar Sharma"
              />
            </div>
          </div>

          <div>
            <label htmlFor="p_phone" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
              Mobile Number (For Verified Permanent ID) *
            </label>
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Phone className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  id="p_phone"
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="w-full pl-9 pr-3.5 py-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-sm font-mono focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
                  placeholder="9876543210"
                />
              </div>
              <button
                type="button"
                onClick={handleRequestOtp}
                disabled={isRequestingOtp || cooldown > 0}
                className="px-3.5 py-2 bg-slate-900 hover:bg-slate-800 disabled:bg-slate-300 text-white text-xs font-semibold rounded-lg transition whitespace-nowrap"
              >
                {cooldown > 0 ? `Resend (${cooldown}s)` : isRequestingOtp ? "Sending..." : "Get OTP"}
              </button>
            </div>
            {otpSent && (
              <p className="text-[11px] text-emerald-600 font-medium mt-1">
                ✓ 6-digit OTP code dispatched to your mobile.
              </p>
            )}
          </div>

          {otpSent && (
            <div>
              <label htmlFor="p_otp" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
                6-Digit Verification Code *
              </label>
              <input
                id="p_otp"
                type="text"
                required
                maxLength={6}
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ""))}
                className="w-full px-3.5 py-2 tracking-[0.4em] font-mono font-bold text-center bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-base focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
                placeholder="••••••"
              />
            </div>
          )}

          <div className="pt-2 border-t border-slate-100">
            <p className="text-xs text-slate-600 mb-3">Optional portal login</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="patient-portal-email" className="block text-xs font-semibold text-slate-700 mb-1">Portal email</label>
                <input
                  id="patient-portal-email"
                  autoComplete="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-3 py-1.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-xs focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
                  required={Boolean(password)}
                  placeholder="Email for portal access"
                />
              </div>
              <div>
                <label htmlFor="patient-portal-password" className="block text-xs font-semibold text-slate-700 mb-1">Portal password</label>
                <input
                  id="patient-portal-password"
                  autoComplete="new-password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-3 py-1.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-xs focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
                  minLength={8}
                  maxLength={128}
                  required={Boolean(email)}
                  placeholder="Password (8 characters or more)"
                />
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting || !otpSent}
            className="w-full py-2.5 px-4 bg-sky-600 hover:bg-sky-700 disabled:bg-slate-300 text-white font-semibold text-sm rounded-lg shadow-sm transition flex items-center justify-center space-x-2 mt-4"
          >
            {isSubmitting ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Generating Permanent Health ID...</span>
              </>
            ) : (
              <span>Verify Mobile &amp; Generate Patient Card</span>
            )}
          </button>
        </form>
          )}
        </div>
      ) : (
        /* STAFF REGISTRATION FORM */
        <form onSubmit={handleStaffSubmit} className="space-y-4">
          <p className="rounded-xl bg-teal-50 p-3 text-sm text-teal-900">
            {activeTab === "DOCTOR" ? "Complete your practice profile after registration. Report access requires patient consent."
              : "Register with your work email. Your laboratory administrator will assign your workspace and role."}
          </p>
          <div>
            <label htmlFor="fullName" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
              Full Professional Name
            </label>
            <input
              id="fullName"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3.5 py-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
              placeholder="Dr. Rajesh Patel"
            />
          </div>

          <div>
            <label htmlFor="email" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
              Work Email Address
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3.5 py-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
              placeholder="r.patel@pathology.in"
            />
          </div>

          <div>
            <label htmlFor="phone" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
              Mobile Number
            </label>
            <input
              id="phone"
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full px-3.5 py-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-sm font-mono focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
              placeholder="+91 98765 43210"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-xs font-semibold text-slate-700 mb-1 uppercase tracking-wider">
              Password (Min 8 characters)
            </label>
            <input
              id="password"
              minLength={8}
              maxLength={128}
              autoComplete="new-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3.5 py-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-sky-500"
              placeholder="&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-2.5 px-4 bg-slate-900 hover:bg-slate-800 disabled:bg-slate-300 text-white font-semibold text-sm rounded-lg shadow-sm transition flex items-center justify-center space-x-2 mt-4"
          >
            {isSubmitting ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Creating Account...</span>
              </>
            ) : (
              <span>{activeTab === "DOCTOR" ? "Create Doctor Account" : "Create Laboratory Staff Account"}</span>
            )}
          </button>
        </form>
      )}

      <div className="mt-6 pt-6 border-t border-slate-100 flex flex-col sm:flex-row justify-between items-center text-xs text-slate-600 gap-2">
        <div>
          Already have credentials?{" "}
          <Link href="/login" className="font-semibold text-sky-600 hover:text-sky-700">
            Sign In
          </Link>
        </div>
        <Link href="/patient/recover" className="text-slate-500 hover:text-slate-800">
          Forgot Patient ID?
        </Link>
      </div>
    </div>
  );
}
