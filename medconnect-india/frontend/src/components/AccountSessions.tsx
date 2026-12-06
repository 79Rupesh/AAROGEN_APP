"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";

interface DeviceSession { id: string; user_agent: string | null; created_at: string; current: boolean }
interface SignInEvent { id: string; created_at: string; event_type: string }

export function AccountSessions() {
  const [sessions, setSessions] = useState<DeviceSession[]>([]);
  const [history, setHistory] = useState<SignInEvent[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);

  const refresh = useCallback(async () => {
    setBusy(true);
    setError("");
    try {
      const [devices, events] = await Promise.all([apiFetch("/auth/sessions"), apiFetch("/auth/login-history")]);
      for (const response of [devices, events]) {
        if (!response.ok) throw new Error(await getApiErrorMessage(response));
      }
      setSessions(await devices.json());
      setHistory(await events.json());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load sign-in activity.");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  async function signOutDevice(id: string) {
    setBusy(true);
    try {
      const response = await apiFetch("/auth/sessions/" + id, { method: "DELETE" });
      if (!response.ok) throw new Error(await getApiErrorMessage(response));
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to sign out this device.");
      setBusy(false);
    }
  }

  return <section className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-[#123D50] space-y-4">
    <div className="flex items-center justify-between"><h2 className="font-bold">Signed-in devices</h2>
      <button type="button" disabled={busy} onClick={refresh} className="text-[#087E8B] underline">Refresh</button></div>
    {error && <p role="alert" className="text-rose-700">{error}</p>}
    {busy && <p role="status">Loading session activity…</p>}
    <ul className="divide-y">{sessions.map(device => <li key={device.id} className="py-3 flex flex-wrap items-center justify-between gap-2">
      <div className="min-w-0 flex-1"><strong>{device.current ? "This device" : "Another device"}</strong>
        <p className="break-all text-xs text-slate-600">{device.user_agent || "Unknown browser"}</p>
        <time className="text-xs">{new Date(device.created_at).toLocaleString()}</time></div>
      {!device.current && <button type="button" onClick={() => signOutDevice(device.id)} disabled={busy} className="rounded-lg border px-3 py-2">Sign out device</button>}
    </li>)}</ul>
    <h3 className="font-bold">Recent sign-in activity</h3>
    <ul className="divide-y text-xs">{history.map(event => <li key={event.id} className="flex justify-between gap-3 py-2">
      <span>{event.event_type === "LOGIN_SUCCESS" ? "Successful sign-in" : event.event_type === "LOGIN_LOCKED" ? "Sign-in locked" : "Failed sign-in"}</span>
      <time>{new Date(event.created_at).toLocaleString()}</time></li>)}</ul>
  </section>;
}
