"use client";

import React, { useState, useEffect } from "react";
import { Check, Copy, KeyRound, Phone, ShieldAlert, X } from "lucide-react";

interface PatientIdRecoveryModalProps {
  isOpen: boolean;
  onClose: () => void;
  apiBaseUrl?: string;
}

export function PatientIdRecoveryModal({
  isOpen,
  onClose,
  apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1",
}: PatientIdRecoveryModalProps) {
  const [phone, setPhone] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [legalName, setLegalName] = useState("");
  const [step, setStep] = useState<"PHONE" | "OTP" | "CHALLENGE" | "SUCCESS">("PHONE");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const [recoveredId, setRecoveredId] = useState<string | null>(null);
  const [patientName, setPatientName] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (cooldown > 0) {
      timer = setTimeout(() => setCooldown(cooldown - 1), 1000);
    }
    return () => clearTimeout(timer);
  }, [cooldown]);

  if (!isOpen) return null;

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsLoading(true);

    try {
      const res = await fetch(`${apiBaseUrl}/patients/otp/request`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          phone_number: phone,
          purpose: "ID_RECOVERY",
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to dispatch recovery code.");
      }
      setStep("OTP");
      setCooldown(60);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Network error. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyAndRecover = async (e: React.FormEvent, challengeName?: string) => {
    e.preventDefault();
    setError(null);
    setIsLoading(true);

    try {
      const payload: Record<string, string> = {
        phone_number: phone,
        otp_code: otpCode.trim(),
      };
      if (challengeName || legalName) {
        payload.legal_name_challenge = (challengeName || legalName).trim();
      }

      const res = await fetch(`${apiBaseUrl}/patients/recover`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Recovery failed.");
      }
      if (data.found && data.permanent_patient_id) {
        setRecoveredId(data.permanent_patient_id);
        setPatientName(data.full_name || "Verified Patient");
        setStep("SUCCESS");
      } else if (data.requires_challenge) {
        setStep("CHALLENGE");
        if (data.message) {
          setError(data.message);
        }
      } else {
        setError(data.message || "No registered Patient ID found for this number.");
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Verification failed. Check your OTP code.");
    } finally {
      setIsLoading(false);
    }
  };

  const copyId = async () => {
    if (recoveredId) {
      await navigator.clipboard.writeText(recoveredId);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const resetModal = () => {
    setStep("PHONE");
    setPhone("");
    setOtpCode("");
    setLegalName("");
    setError(null);
    setRecoveredId(null);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-md w-full overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-slate-900 to-slate-800 text-white p-5 flex justify-between items-center">
          <div className="flex items-center space-x-2">
            <KeyRound className="w-5 h-5 text-sky-400" />
            <h3 className="font-bold text-base">Recover Permanent Patient ID</h3>
          </div>
          <button
            onClick={resetModal}
            className="text-slate-400 hover:text-white p-1 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-5">
          {error && (
            <div className="p-3.5 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-start space-x-2">
              <ShieldAlert className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {step === "PHONE" && (
            <form onSubmit={handleRequestOtp} className="space-y-4">
              <p className="text-sm text-slate-600">
                Enter your registered mobile phone number. We will dispatch a 6-digit verification
                code to confirm your identity.
              </p>
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                  Registered Mobile Number
                </label>
                <div className="relative">
                  <Phone className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="tel"
                    required
                    placeholder="e.g. 9876543210"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500 font-mono"
                  />
                </div>
              </div>
              <button
                type="submit"
                disabled={isLoading}
                className="w-full py-2.5 px-4 bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white font-medium text-sm rounded-lg shadow-sm transition-colors"
              >
                {isLoading ? "Dispatching OTP..." : "Send Verification Code"}
              </button>
            </form>
          )}

          {step === "OTP" && (
            <form onSubmit={handleVerifyAndRecover} className="space-y-4">
              <p className="text-sm text-slate-600">
                Enter the 6-digit verification code sent to your registered mobile number{" "}
                <span className="font-mono font-bold text-slate-800">{phone}</span>.
              </p>
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                  6-Digit Verification Code
                </label>
                <input
                  type="text"
                  required
                  maxLength={6}
                  placeholder="••••••"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ""))}
                  className="w-full px-3 py-2 text-center tracking-[0.5em] text-lg font-mono font-bold bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500"
                />
              </div>

              <div className="flex items-center justify-between text-xs">
                <button
                  type="button"
                  disabled={cooldown > 0 || isLoading}
                  onClick={handleRequestOtp}
                  className="text-sky-600 hover:underline disabled:text-slate-400 font-medium"
                >
                  {cooldown > 0 ? `Resend code in ${cooldown}s` : "Resend code"}
                </button>
                <button
                  type="button"
                  onClick={() => setStep("PHONE")}
                  className="text-slate-500 hover:text-slate-800"
                >
                  Change number
                </button>
              </div>

              <button
                type="submit"
                disabled={isLoading || otpCode.length !== 6}
                className="w-full py-2.5 px-4 bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white font-medium text-sm rounded-lg shadow-sm transition-colors"
              >
                {isLoading ? "Verifying..." : "Retrieve Patient ID"}
              </button>
            </form>
          )}

          {step === "CHALLENGE" && (
            <form onSubmit={(e) => handleVerifyAndRecover(e, legalName)} className="space-y-4">
              <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-800 leading-relaxed">
                <span className="font-bold">Security Challenge:</span> To protect against recycled mobile numbers, please confirm your registered legal full name.
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                  Registered Legal Full Name
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Rahul Sharma"
                  value={legalName}
                  onChange={(e) => setLegalName(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500"
                />
              </div>
              <button
                type="submit"
                disabled={isLoading || !legalName.trim()}
                className="w-full py-2.5 px-4 bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white font-medium text-sm rounded-lg shadow-sm transition-colors"
              >
                {isLoading ? "Verifying..." : "Confirm & Retrieve ID"}
              </button>
            </form>
          )}

          {step === "SUCCESS" && (
            <div className="space-y-5 text-center sm:text-left">
              <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl">
                <p className="text-xs font-semibold text-emerald-800 uppercase tracking-wider">
                  Identity Verified
                </p>
                <h4 className="text-lg font-bold text-slate-900 mt-1">{patientName}</h4>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                  Your Permanent Patient ID
                </label>
                <div className="flex items-center justify-between p-3 bg-slate-100 border border-slate-300 rounded-xl">
                  <code className="text-xs sm:text-sm font-mono font-bold text-slate-900 select-all">
                    {recoveredId}
                  </code>
                  <button
                    onClick={copyId}
                    className="p-1.5 text-slate-500 hover:text-sky-600 rounded-md transition-colors"
                    title="Copy Patient ID"
                  >
                    {copied ? (
                      <Check className="w-4 h-4 text-emerald-600" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 leading-relaxed">
                <span className="font-semibold text-slate-800">Security Note:</span> Identity
                recovery retrieves your permanent Patient ID string. To view encrypted diagnostic
                reports, use your passphrase to unlock your private key vault.
              </div>

              <button
                type="button"
                onClick={resetModal}
                className="w-full py-2.5 px-4 bg-slate-900 hover:bg-slate-800 text-white font-medium text-sm rounded-lg shadow-sm transition-colors"
              >
                Done
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
