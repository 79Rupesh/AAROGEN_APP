"use client";
import { useCallback, useEffect, useState } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { AdminModuleHeader } from "@/features/platform-admin/components/AdminModuleHeader";

type Doctor = { id: string; full_name: string; doctor_nmc_number: string; doctor_clinic_name: string; updated_at: string; is_doctor_verified: boolean };
export default function Verification() {
  const [rows, setRows] = useState<Doctor[]>([]);
  const [message, setMessage] = useState("Loading credentials…");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try {
      const res = await apiFetch("/doctors/verification-queue");
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      const items = await res.json(); setRows(items); setMessage(items.length ? "" : "No credentials submitted.");
    } catch (err) { setMessage(err instanceof Error ? err.message : "Unable to load credentials."); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  async function decide(e: React.FormEvent<HTMLFormElement>, doc: Doctor) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    try {
      const res = await apiFetch(`/doctors/${doc.id}/verification`, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nmc_number: doc.doctor_nmc_number, reviewed_at_version: doc.updated_at, verified: !doc.is_doctor_verified, reference: form.get("reference") }) });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      await load(); setMessage("Credential decision recorded.");
    } catch (err) { setMessage(err instanceof Error ? err.message : "Unable to record decision."); }
    finally { setBusy(false); }
  }
  return <div className="space-y-5">
    <AdminModuleHeader title="Doctor verification" currentPage="Doctor verification" subtitle="Check the doctor’s identity and registration with the issuing authority before recording your decision." />
    {message && <p role="status">{message}</p>}
    <button onClick={load} className="text-sm text-teal-800 underline">Refresh submissions</button>
    {rows.map(doc => <form key={doc.id + doc.updated_at} onSubmit={e => decide(e, doc)} className="space-y-3 rounded-xl border bg-white p-5">
      <h2 className="font-semibold">{doc.full_name}</h2>
      <p className="text-sm">{doc.doctor_nmc_number} · {doc.doctor_clinic_name} · {doc.is_doctor_verified ? "Verified" : "Pending verification"}</p>
      <label className="block text-sm">Registry check reference<input name="reference" required minLength={5} maxLength={255} className="ml-2 rounded-lg border p-2" /></label>
      <button disabled={busy} className="rounded-lg bg-teal-700 px-4 py-2 text-white">{doc.is_doctor_verified ? "Revoke verification" : "Confirm verified credentials"}</button>
    </form>)}
  </div>;
}
