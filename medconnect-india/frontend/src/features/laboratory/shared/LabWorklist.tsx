"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { LabModuleHeader } from "./LabModuleHeader";

type Row = { order_id: string; order_number: string; barcode: string; result_id: string; parameter_name: string; clinical_value: string; unit?: string; status: string };
export function LabWorklist({ pathologist = false }: { pathologist?: boolean }) {
  const { user } = useAuth();
  const role = pathologist ? "PATHOLOGIST" : "TECHNICIAN";
  const lab = user?.memberships.find(m => m.is_active && m.role === role);
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [rows, setRows] = useState<Row[]>([]);
  const [more, setMore] = useState(false);
  const [status, setStatus] = useState("");
  useEffect(() => {
    if (!lab) return;
    let current = true; setStatus("Loading worklist…");
    (async () => {
      const res = await apiFetch(`/laboratories/${lab.laboratory_id}/worklist?page=${page}`);
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      const data = await res.json();
      if (current) { setMore(data.has_more); setRows(data.items); setStatus(data.items.length ? "" : "No outstanding results."); }
    })().catch((err: Error) => { if (current) setStatus(err.message); });
    return () => { current = false; };
  }, [lab, page, revision]);
  const base = pathologist ? "/dashboard/pathologist" : "/dashboard/technician";
  return <div className="space-y-4">
    <LabModuleHeader roleTitle={pathologist ? "Pathologist" : "Technician"} baseHref={base} title="Laboratory worklist"
      subtitle="Open diagnostic orders and their current results." currentPage="Worklist" labName={lab?.laboratory_name} />
    <button onClick={() => setRevision(v => v + 1)} className="text-sm text-teal-800 underline">Refresh worklist</button>
    {status ? <p role="status">{status}</p> : rows.map(row => <article key={row.result_id} className="rounded-xl border bg-white p-4">
      <h2 className="font-semibold">{row.parameter_name} · {row.order_number}</h2>
      <p className="my-2 text-sm">{row.barcode} · {row.clinical_value} {row.unit} · {row.status.replaceAll("_", " ")}</p>
      {!pathologist && <Link className="mr-4 underline text-teal-800" href={"/dashboard/technician/entry?order="+row.order_id}>Open report entry</Link>}
      {pathologist ? <Link className="text-teal-800 underline" href={row.status === "TECH_REVIEWED" ? `${base}/result-review?result=${row.result_id}` : `${base}/digital-signature?order=${row.order_id}`}>
        {row.status === "TECH_REVIEWED" ? "Verify result" : "Release report"}</Link>
        : <Link className="text-teal-800 underline" href={`${base}/result-entry?barcode=${encodeURIComponent(row.barcode)}&result=${row.result_id}`}>Open result entry</Link>}
    </article>)}
    <div className="flex gap-4"><button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
      <span>Page {page}</span><button disabled={!more} onClick={() => setPage(page + 1)}>Next</button></div>
  </div>;
}
