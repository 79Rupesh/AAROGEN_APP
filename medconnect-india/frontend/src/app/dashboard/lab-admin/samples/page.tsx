"use client";

import { useEffect, useState } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { LabModuleHeader } from "@/features/laboratory/shared/LabModuleHeader";

interface Sample { id: string; barcode: string; specimen_type: string; status: string; order_number: string }

export default function LabAdminSamplesPage() {
  const { user } = useAuth();
  const lab = user?.memberships.find(member => member.is_active && member.role === "LAB_ADMIN");
  const [rows, setRows] = useState<Sample[]>([]);
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [more, setMore] = useState(false);
  const [message, setMessage] = useState("");
  useEffect(() => {
    if (!lab) return;
    let mounted = true;
    setMessage("Loading samples…");
    (async () => {
      const response = await apiFetch("/laboratories/" + lab.laboratory_id + "/samples?page=" + page);
      if (!response.ok) throw new Error(await getApiErrorMessage(response));
      const list = await response.json();
      if (mounted) {
        setRows(list.items);
        setMore(list.has_more);
        setMessage(list.items.length ? "" : "No samples recorded.");
      }
    })().catch(error => { if (mounted) setMessage(error instanceof Error ? error.message : "Unable to load samples."); });
    return () => { mounted = false; };
  }, [lab, page, revision]);

  return <div className="space-y-5">
    <LabModuleHeader roleTitle="Lab Admin" baseHref="/dashboard/lab-admin" title="Sample tracking" currentPage="Samples"
      labName={lab?.laboratory_name} subtitle="Track collection and receipt by order and sample barcode." />
    <button type="button" onClick={() => setRevision(n => n + 1)} className="text-sm text-teal-800 underline">Refresh samples</button>
    {message ? <p role="status">{message}</p> : <ul className="divide-y rounded-xl border bg-white px-4">
      {rows.map(sample => <li key={sample.id} className="flex flex-wrap justify-between gap-3 py-3 text-sm">
        <div><strong>{sample.specimen_type}</strong><p>{sample.order_number} · {sample.barcode}</p></div>
        <span>{sample.status.toLowerCase().replaceAll("_", " ")}</span></li>)}</ul>}
    <div className="flex gap-4 text-sm"><button disabled={page === 1} onClick={() => setPage(n => n - 1)}>Previous</button>
      <span>Page {page}</span><button disabled={!more} onClick={() => setPage(n => n + 1)}>Next</button></div>
  </div>;
}
