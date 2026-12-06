"use client";
import { useState } from "react";
import Link from "next/link";
import { apiFetch, endpoints, getApiErrorMessage } from "@/lib/api";
import { PasswordField } from "@/components/ui";

export default function ResetPassword() {
  const [confirm, setConfirm] = useState(false);
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [complete, setComplete] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setMessage(""); setBusy(true);
    try {
      const res = await apiFetch(confirm ? endpoints.auth.passwordResetConfirm : endpoints.auth.passwordResetRequest, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(confirm ? { token: code.trim(), new_password: password } : { email: email.trim() }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      if (confirm) { setComplete(true); setPassword(""); setCode(""); } else setConfirm(true);
      setMessage((await res.json()).message);
    } catch (err) { setMessage(err instanceof Error ? err.message : "Unable to reset password."); }
    finally { setBusy(false); }
  }
  return <section className="mx-auto my-10 max-w-md space-y-5 rounded-2xl border bg-white p-7 shadow-sm">
    <h1 className="text-2xl font-semibold text-slate-900">Reset your password</h1>
    {message && <p role="status" className="rounded-xl bg-slate-100 p-3 text-sm">{message}</p>}
    {!complete && <form className="space-y-4" onSubmit={submit}>
      {confirm ? <>
        <label className="block text-sm">Code from your email<input required autoComplete="one-time-code" value={code} onChange={e => setCode(e.target.value)} className="mt-1 w-full rounded-lg border p-2" /></label>
        <PasswordField id="new-password" label="New password" value={password} onChange={setPassword} minLength={8} autoComplete="new-password" />
      </> : <label className="block text-sm">Registered email<input required type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-1 w-full rounded-lg border p-2" /></label>}
      <button disabled={busy} className="w-full rounded-xl bg-teal-700 px-4 py-3 text-white">{busy ? "Please wait…" : confirm ? "Save new password" : "Email reset code"}</button>
      <button type="button" onClick={() => { setMessage(""); setConfirm(!confirm); }} className="text-sm text-teal-800">{confirm ? "Request another code" : "I already have a code"}</button>
    </form>}
    <Link className="block text-sm underline" href="/login">Back to sign in</Link>
  </section>;
}
