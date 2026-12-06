"use client";
import { useEffect, useState } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";

type Entry = { id: string; doctor: string; patient: string; created_at: string; details: Record<string, string | Record<string, string>[]> };
export function ClinicalHistory({ doctor = false, kind, revision = 0 }: { doctor?: boolean; kind?: string; revision?: number }) {
  const [items, setItems] = useState<Entry[]>([]);
  const [message, setMessage] = useState("Loading records…");
  useEffect(() => {
    let current = true;
    setMessage("Loading records…");
    (async () => {
      const res = await apiFetch(doctor ? "/doctors/clinical-entries" : "/patients/me/medical-history");
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      const rows: Entry[] = await res.json();
      if (current) {
        const filtered = rows.filter(row => !kind || row.details.kind === kind);
        setItems(filtered);
        setMessage(filtered.length ? "" : "No entries recorded yet.");
      }
    })().catch((err: Error) => { if (current) setMessage(err.message); });
    return () => { current = false; };
  }, [doctor, kind, revision]);
  return <div className="space-y-3">
    {message ? <p role="status" className="text-sm text-slate-600">{message}</p> : items.map(entry => <article key={entry.id} className="space-y-2 rounded-xl border bg-white p-4">
      <h3 className="font-semibold text-teal-900">{String(entry.details.kind)}</h3>
      <p className="text-xs text-slate-600">{new Date(entry.created_at).toLocaleString("en-IN")} · {doctor ? entry.patient : entry.doctor}</p>
      {Object.entries(entry.details).filter(([field, val]) => field !== "kind" && val).map(([field, val]) => <div key={field} className="text-sm">
        <strong className="capitalize">{field}</strong>
        {typeof val === "string" ? <p className="whitespace-pre-wrap break-words">{val}</p> : <ul className="list-disc pl-5">{val.map((med, i) =>
          <li key={i}>{Object.values(med).filter(Boolean).join(" · ")}</li>)}</ul>}
      </div>)}
    </article>)}
  </div>;
}
