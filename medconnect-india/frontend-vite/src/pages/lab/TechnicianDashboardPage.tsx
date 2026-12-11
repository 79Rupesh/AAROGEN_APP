import React, { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { LabQcLotItem, LabSampleItem, LabWorklistItem } from "@/lib/api/types";
import { useActiveLab } from "./labUtils";

export function TechnicianDashboardPage({
  section = "workbench",
}: {
  section?: "workbench" | "collection" | "worklist" | "qc";
}) {
  const { membership, labId } = useActiveLab();
  const [samples, setSamples] = useState<LabSampleItem[]>([]);
  const [worklist, setWorklist] = useState<LabWorklistItem[]>([]);
  const [qcLots, setQcLots] = useState<LabQcLotItem[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  // QC run entry
  const [selectedLotId, setSelectedLotId] = useState("");
  const [qcValue, setQcValue] = useState("");

  const loadTechData = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [sampRes, workRes, qcRes] = await Promise.allSettled([
        apiFetch<{ items?: LabSampleItem[] }>(endpoints.laboratories.samples(labId)),
        apiFetch<{ items?: LabWorklistItem[] }>(endpoints.laboratories.worklist(labId)),
        apiFetch<LabQcLotItem[]>(endpoints.laboratories.qcLots(labId)),
      ]);
      if (sampRes.status === "fulfilled") setSamples(sampRes.value?.items ?? []);
      if (workRes.status === "fulfilled") setWorklist(workRes.value?.items ?? []);
      if (qcRes.status === "fulfilled") {
        const lots = qcRes.value ?? [];
        setQcLots(lots);
        if (!selectedLotId && lots.length > 0) setSelectedLotId(lots[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load technician workbench.");
    } finally {
      setLoading(false);
    }
  }, [labId, selectedLotId]);

  useEffect(() => {
    void loadTechData();
  }, [loadTechData]);

  const handleSampleAction = async (barcode: string, action: "collect" | "receive" | "reject") => {
    if (!labId) return;
    setError(null);
    setMsg(null);
    try {
      if (action === "collect") {
        await apiFetch(endpoints.laboratories.collectSample(labId, barcode), { method: "POST" });
      } else if (action === "receive") {
        await apiFetch(endpoints.laboratories.receiveSample(labId, barcode), { method: "POST" });
      } else {
        await apiFetch(endpoints.laboratories.rejectSample(labId, barcode), {
          method: "POST",
          body: JSON.stringify({ reason: "Hemolyzed or insufficient specimen" }),
        });
      }
      setMsg(`Sample ${barcode} updated (${action}).`);
      await loadTechData();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} sample ${barcode}.`);
    }
  };

  const handleTechReview = async (resultId: string) => {
    if (!labId) return;
    setError(null);
    setMsg(null);
    try {
      await apiFetch(endpoints.laboratories.reviewResult(labId), {
        method: "POST",
        body: JSON.stringify({ result_ids: [resultId] }),
      });
      setMsg("Result submitted to Pathologist for clinical verification.");
      await loadTechData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit bench review.");
    }
  };

  const handleQcRun = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!labId || !selectedLotId || !qcValue) return;
    setError(null);
    setMsg(null);
    try {
      await apiFetch(endpoints.laboratories.qcRuns(labId), {
        method: "POST",
        body: JSON.stringify({ qc_lot_id: selectedLotId, observed_value: Number(qcValue) }),
      });
      setQcValue("");
      setMsg("QC Westgard run recorded.");
      await loadTechData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record QC run.");
    }
  };

  if (loading) return <LoadingState message="Loading Technician Workbench..." />;

  const filteredSamples = samples.filter(
    (s) =>
      s.barcode.toLowerCase().includes(search.toLowerCase()) ||
      s.order_number.toLowerCase().includes(search.toLowerCase())
  );

  const pendingCount = samples.filter((s) => s.status === "PENDING").length;
  const receivedCount = samples.filter((s) => s.status === "RECEIVED").length;
  const rejectedCount = samples.filter((s) => s.status === "REJECTED").length;
  const awaitingPathologist = worklist.filter((w) => w.status === "TECH_REVIEWED").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-aarogen-navy">Technician Bench Workbench</h1>
          {membership?.laboratory_name && (
            <p className="text-xs font-semibold text-aarogen-navy">{membership.laboratory_name}</p>
          )}
          <p className="text-xs text-aarogen-muted">
            Sample collection, receiving, bench review, and Westgard Quality Control
          </p>
        </div>
        <StatusBadge tone="info">Final Report Signing Restricted to Pathologists</StatusBadge>
      </div>

      {error && <ErrorState message={error} onRetry={loadTechData} />}
      {msg && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
          {msg}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card title="Pending Samples">
          <p className="text-3xl font-bold text-aarogen-navy">{pendingCount}</p>
        </Card>
        <Card title="Received / Processing">
          <p className="text-3xl font-bold text-aarogen-blue">{receivedCount}</p>
        </Card>
        <Card title="Rejected Samples">
          <p className="text-3xl font-bold text-red-700">{rejectedCount}</p>
        </Card>
        <Card title="Awaiting Pathologist">
          <p className="text-3xl font-bold text-aarogen-green">{awaitingPathologist}</p>
        </Card>
      </div>

      {(section === "workbench" || section === "collection") && (
        <Card
          title="Sample Worklist &amp; Barcode Search"
          actions={
            <input
              type="search"
              aria-label="Search barcode or order"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search barcode / order..."
              className="rounded-lg border border-aarogen-border px-3 py-1.5 text-xs"
            />
          }
        >
          {filteredSamples.length === 0 ? (
            <EmptyState title="No matching samples" description="Samples queued for collection or receipt appear here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-aarogen-border text-aarogen-muted">
                  <tr>
                    <th className="py-2 pr-4">Barcode</th>
                    <th className="py-2 pr-4">Order</th>
                    <th className="py-2 pr-4">Specimen</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 text-right">Bench Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-aarogen-border">
                  {filteredSamples.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2.5 pr-4 font-mono font-semibold">{s.barcode}</td>
                      <td className="py-2.5 pr-4">{s.order_number}</td>
                      <td className="py-2.5 pr-4">{s.specimen_type}</td>
                      <td className="py-2.5 pr-4"><StatusBadge tone="info">{s.status}</StatusBadge></td>
                      <td className="py-2.5 text-right space-x-1.5">
                        {s.status === "PENDING" && (
                          <Button size="sm" variant="outline" onClick={() => void handleSampleAction(s.barcode, "collect")}>
                            Collect
                          </Button>
                        )}
                        {s.status !== "RECEIVED" && s.status !== "REJECTED" && (
                          <Button size="sm" variant="outline" onClick={() => void handleSampleAction(s.barcode, "receive")}>
                            Receive
                          </Button>
                        )}
                        {s.status !== "REJECTED" && (
                          <Button size="sm" variant="danger" onClick={() => void handleSampleAction(s.barcode, "reject")}>
                            Reject
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {(section === "workbench" || section === "worklist") && (
        <Card title="Bench Result Review" subtitle="Submit reviewed results to Pathologist; digital signing is disabled for technicians">
          {worklist.length === 0 ? (
            <EmptyState title="No bench results pending" description="Ingested analyzer or manual results appear here." />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {worklist.map((w) => (
                <li key={w.result_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <div>
                    <p className="font-semibold text-aarogen-navy">
                      {w.order_number} · {w.parameter_name}: {w.clinical_value} {w.unit || ""}
                    </p>
                    <p className="font-mono text-aarogen-muted">Barcode: {w.barcode}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge tone="info">{w.status}</StatusBadge>
                    {w.status === "RAW" || w.status === "INGESTED" ? (
                      <Button size="sm" onClick={() => void handleTechReview(w.result_id)}>
                        Submit to Pathologist
                      </Button>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      {(section === "workbench" || section === "qc") && (
        <Card title="Quality Control &amp; Westgard Runs" subtitle="Log daily QC runs for active reagent lots">
          <form onSubmit={handleQcRun} className="flex flex-wrap gap-3">
            <select
              aria-label="QC Lot"
              value={selectedLotId}
              onChange={(e) => setSelectedLotId(e.target.value)}
              className="rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Select QC Lot...</option>
              {qcLots.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.lot_number} · {l.parameter_name || l.test_code || "Assay"}
                </option>
              ))}
            </select>
            <input
              aria-label="Measured QC Value"
              type="number"
              step="any"
              placeholder="Measured Value"
              value={qcValue}
              onChange={(e) => setQcValue(e.target.value)}
              className="w-40 rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
            <Button type="submit" size="sm" disabled={!selectedLotId || !qcValue}>
              Record QC Run
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}
