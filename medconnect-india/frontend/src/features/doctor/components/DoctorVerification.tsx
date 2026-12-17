"use client";

import { useEffect, useState, type ReactNode } from "react";
import { apiFetch } from "@/lib/api";

async function verificationRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await apiFetch(path, options);
  if (!response.ok) throw new Error("Verification unavailable");
  return response.json();
}

type Setup = { secret: string; recovery_codes: string[] };
type Level = { enabled: boolean; verified: boolean; expires_at: string | null };

export function DoctorVerification({children}: {children: ReactNode}) {
  const [level, setLevel] = useState<Level>();
  const [setup, setSetup] = useState<Setup>();
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let active = true;
    let timer: number | undefined;
    const check = () => {
      setLevel(undefined);
      setSetup(undefined);
      setRevision(value => value + 1);
    };
    window.addEventListener("aarogen-step-up", check);
    verificationRequest<Level>("/auth/mfa/status").then(value => {
      if (!active) return;
      setLevel(value);
      if (value.verified && value.expires_at) {
        timer = window.setTimeout(check, Math.max(1000, Date.parse(value.expires_at) - Date.now()));
      }
    }).catch(() => { if (active) setFailed(true); });
    return () => { active = false; clearTimeout(timer); window.removeEventListener("aarogen-step-up", check); };
  }, [revision]);
  if (level?.verified) return <>{children}</>;
  const enroll = level && !level.enabled && !setup;
  return <section className="mx-auto max-w-md space-y-4 rounded-xl bg-white p-6">
    <h1 className="text-xl font-semibold">Verify your doctor session</h1>
    {failed && <p role="alert">Verification unavailable or declined. Check your details and try again.</p>}
    {!level ? failed ? <button onClick={() => location.reload()}>Retry</button> : <p>Checking your session…</p> :
    <form className="space-y-4" onSubmit={async event => {
      event.preventDefault();
      if (busy) return;
      const form = event.currentTarget;
      const value = String(new FormData(form).get("proof") ?? "");
      form.reset();
      setBusy(true); setFailed(false);
      try {
        const path = enroll ? "enroll" : setup ? "activate" : "verify";
        const result = await verificationRequest<Setup>("/auth/mfa/" + path, {
          method: "POST", body: JSON.stringify(enroll ? {password: value} : {code: value.trim()}),
        });
        if (enroll) setSetup(result);
        else { setSetup(undefined); setLevel(undefined); setRevision(v => v + 1); }
      } catch { setFailed(true); } finally { setBusy(false); }
    }}>
      {setup && <div className="break-all">Enter this key in your authenticator
        <pre className="whitespace-pre-wrap">{setup.secret}</pre>
        Save your single-use recovery codes privately
        <pre>{setup.recovery_codes.join("\n")}</pre></div>}
      <label>{enroll ? "Account password" : setup ? "Authenticator code" : "Authenticator or recovery code"}
        <input className="block w-full rounded border p-2" required name="proof" type="password" autoComplete="off" />
      </label>
      <button className="rounded bg-blue-700 px-4 py-2 text-white" disabled={busy}>{enroll ? "Set up authenticator" : "Verify"}</button>
    </form>}
  </section>;
}
