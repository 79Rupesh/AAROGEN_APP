"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";

const field = "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900";
const primary = "w-full rounded-lg bg-[#0756B8] px-4 py-2.5 font-medium text-white disabled:opacity-50";

export function PatientIdRecoveryForm({ children }: { children: ReactNode }) {
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [year, setYear] = useState("");
  const [needsYear, setNeedsYear] = useState(false);
  const [codeSent, setCodeSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [message, setMessage] = useState("");
  const [card, setCard] = useState<{ id: string; name: string } | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!cooldown) return;
    const timer = window.setTimeout(() => setCooldown(cooldown - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [cooldown]);

  async function requestCode() {
    setBusy(true);
    setMessage("");
    try {
      const res = await apiFetch("/patients/otp/request", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ phone_number: phone.trim(), purpose: "ID_RECOVERY" }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res, "Could not request a verification code."));
      setCode("");
      setCodeSent(true);
      setCooldown(60);
      setMessage("If this number is registered, a verification code will arrive by SMS.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not request a verification code.");
    } finally {
      setBusy(false);
    }
  }

  async function recover(event: FormEvent) {
    event.preventDefault();
    if (!codeSent) return requestCode();
    setBusy(true);
    setMessage("");
    try {
      const res = await apiFetch("/patients/recover", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          phone_number: phone.trim(), otp_code: code, legal_name_challenge: name.trim(),
          ...(year ? { birth_year_challenge: Number(year) } : {}),
        }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res, "Could not recover your Health ID."));
      const result = await res.json();
      if (result.found && result.permanent_patient_id) {
        setCard({ id: result.permanent_patient_id, name: result.full_name ?? "Verified patient" });
      } else {
        // The server consumes a valid OTP even when it needs another identity challenge.
        setNeedsYear(result.challenge_type === "BIRTH_YEAR");
        setCode("");
        setCooldown(0);
        setMessage(result.message + " Request a fresh code for another attempt.");
      }
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not recover your Health ID.");
    } finally {
      setBusy(false);
    }
  }

  function changeNumber() {
    setCodeSent(false);
    setCode("");
    setName("");
    setYear("");
    setNeedsYear(false);
    setCooldown(0);
    setMessage("");
  }

  async function copyId() {
    if (!card) return;
    try {
      await navigator.clipboard.writeText(card.id);
      setCopied(true);
    } catch {
      setMessage("Select the Health ID to copy it manually.");
    }
  }

  return (
    <div className="space-y-4 text-sm text-[#172B36]">
      {message && <p role="status" className="rounded-lg bg-slate-100 p-3">{message}</p>}
      {card ? (
        <div className="space-y-4">
          <p>Identity verified for {card.name}.</p>
          <div className="rounded-xl border border-[#D9E4E9] p-4">
            <p className="text-xs text-slate-600">Your permanent Health ID</p>
            <code className="select-all text-xl font-bold">{card.id}</code>
            <button type="button" className="ml-3 text-[#0756B8]" onClick={copyId}>{copied ? "Copied" : "Copy ID"}</button>
          </div>
          <p>Your encrypted reports use your separate vault passphrase.</p>
          {children}
        </div>
      ) : (
        <form onSubmit={recover} className="space-y-4">
          {codeSent ? (
            <>
              <p>Registered mobile number <strong>{phone}</strong></p>
              <label className="block">Verification code
                <input className={field} autoComplete="one-time-code" inputMode="numeric" required
                  pattern="[0-9]{6}" maxLength={6} value={code} onChange={e => setCode(e.target.value)} />
              </label>
              <label className="block">Registered legal full name
                <input className={field} autoComplete="name" required maxLength={255}
                  value={name} onChange={e => setName(e.target.value)} />
              </label>
              <label className="block">Birth year{needsYear ? "" : " (optional)"}
                <input className={field} type="number" min={1900} max={new Date().getFullYear()} required={needsYear}
                  value={year} onChange={e => setYear(e.target.value)} />
              </label>
              <div className="flex justify-between gap-3">
                <button type="button" onClick={requestCode} disabled={busy || cooldown > 0} className="text-[#0756B8] disabled:text-slate-500">
                  {cooldown > 0 ? `Resend code in ${cooldown}s` : "Request fresh code"}
                </button>
                <button type="button" onClick={changeNumber} disabled={busy} className="text-[#0756B8]">Change number</button>
              </div>
            </>
          ) : (
            <label className="block">Registered mobile number
              <input type="tel" autoComplete="tel" required minLength={10} maxLength={20}
                className={field} value={phone} onChange={e => setPhone(e.target.value)} />
            </label>
          )}
          <button className={primary} disabled={busy || (codeSent && (!name.trim() || code.length !== 6))}>
            {busy ? "Please wait..." : codeSent ? "Recover Health ID" : "Send Verification Code"}
          </button>
        </form>
      )}
    </div>
  );
}
