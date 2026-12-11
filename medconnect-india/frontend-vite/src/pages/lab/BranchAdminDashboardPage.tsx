import { useCallback, useEffect, useState } from "react";
import { Ban, ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { LabBillingSummary, LabInvoiceItem, LabSampleItem } from "@/lib/api/types";
import { useActiveLab } from "./labUtils";
import { BranchDirectoryCard } from "./BranchDirectoryCard";

export function BranchAdminDashboardPage() {
  const { membership, labId } = useActiveLab();
  const [samples, setSamples] = useState<LabSampleItem[]>([]);
  const [invoices, setInvoices] = useState<LabInvoiceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const [voidTarget, setVoidTarget] = useState<LabInvoiceItem | null>(null);
  const [voidReason, setVoidReason] = useState("");
  const [voidBusy, setVoidBusy] = useState(false);
  const [voidMsg, setVoidMsg] = useState<string | null>(null);
  const [voidErr, setVoidErr] = useState<string | null>(null);

  const loadBranchData = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [sampRes, billRes] = await Promise.allSettled([
        apiFetch<{ items?: LabSampleItem[] }>(endpoints.laboratories.samples(labId)),
        apiFetch<LabBillingSummary>(endpoints.laboratories.billing(labId)),
      ]);
      if (sampRes.status === "fulfilled") setSamples(sampRes.value?.items ?? []);
      if (billRes.status === "fulfilled") setInvoices(billRes.value?.invoices ?? []);
      if (sampRes.status === "rejected" && billRes.status === "rejected") {
        const err = sampRes.reason;
        throw err;
      }
    } catch (err) {
      setError({
        message: err instanceof Error ? err.message : "Failed to load Branch Admin workspace.",
        status: err instanceof ApiError ? err.status : undefined,
      });
    } finally {
      setLoading(false);
    }
  }, [labId]);

  useEffect(() => {
    void loadBranchData();
  }, [loadBranchData]);

  const isUnpaidVoidable = (inv: LabInvoiceItem) => {
    const paidVal = Number(inv.paid ?? inv.paid_amount ?? 0);
    const isVoided = Boolean(inv.cancellation_reason) || inv.status?.toUpperCase() === "VOIDED";
    if (isVoided || paidVal > 0) return false;
    return !inv.status || inv.status.toUpperCase() === "UNPAID";
  };

  const handleConfirmVoid = async () => {
    if (!labId || !voidTarget) return;
    setVoidErr(null);
    setVoidMsg(null);
    if (!isUnpaidVoidable(voidTarget)) {
      setVoidErr("Only UNPAID invoices with paid_amount == 0 may be voided.");
      return;
    }
    if (voidReason.trim().length < 3) {
      setVoidErr("Mandatory void reason (minimum 3 characters) is required.");
      return;
    }

    setVoidBusy(true);
    try {
      await apiFetch(endpoints.laboratories.cancelInvoice(labId, voidTarget.id), {
        method: "POST",
        body: JSON.stringify({ reason: voidReason.trim() }),
      });
      setVoidMsg(`Invoice ${voidTarget.invoice_number || voidTarget.id.slice(0, 8)} voided with audit.`);
      setVoidTarget(null);
      setVoidReason("");
      await loadBranchData();
    } catch (err) {
      setVoidErr(err instanceof Error ? err.message : "Unable to void invoice.");
    } finally {
      setVoidBusy(false);
    }
  };

  if (loading) return <LoadingState message="Loading Branch Admin Workspace..." />;
  if (error) {
    return <ErrorState message={error.message} statusCode={error.status} onRetry={loadBranchData} />;
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-aarogen-border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-aarogen-navy">
              Branch Admin · {membership?.branch_name || "Explicitly Assigned Branch"}
            </h1>
            <p className="mt-1 text-xs text-aarogen-muted">
              Laboratory: {membership?.laboratory_name} · Branch ID:{" "}
              {membership?.branch_id || "Pending BRANCH-002 Cutover"}
            </p>
          </div>
          <StatusBadge tone="info">Branch Admin</StatusBadge>
        </div>
      </section>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
        <strong>Branch Isolation Policy (`BRANCH-002`):</strong> Branch-scoped routing remains
        sandboxed (`router.py`). Branch Admins can void only <strong>UNPAID</strong> invoices (`paid_amount == 0`)
        with a mandatory reason and permanent audit. Paid/partially paid invoices, refunds, and
        settlements are strictly blocked.
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card title="Sample Queue">
          <p className="text-3xl font-bold text-aarogen-blue">{samples.length}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Active samples in queue</p>
        </Card>
        <Card title="Invoices Listed">
          <p className="text-3xl font-bold text-aarogen-navy">{invoices.length}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Billing overview</p>
        </Card>
        <Card title="Unpaid Invoices Eligible for Void">
          <p className="text-3xl font-bold text-aarogen-navy">
            {invoices.filter(isUnpaidVoidable).length}
          </p>
          <p className="mt-1 text-xs text-aarogen-muted">paid == 0 only</p>
        </Card>
      </div>

      <Card title="Branch Billing &amp; Unpaid Invoice Void" subtitle="Mandatory reason &amp; permanent audit required">
        {voidErr && <ErrorState message={voidErr} />}
        {voidMsg && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            {voidMsg}
          </div>
        )}

        {voidTarget && (
          <div className="mb-4 space-y-3 rounded-xl border border-red-200 bg-red-50 p-4 text-xs">
            <p className="flex items-center gap-1.5 font-semibold text-red-900">
              <ShieldAlert className="h-4 w-4" aria-hidden="true" />
              Confirm Void for Unpaid Invoice {voidTarget.invoice_number || voidTarget.id.slice(0, 8)}
            </p>
            <input
              type="text"
              aria-label="Mandatory Void Reason"
              value={voidReason}
              onChange={(e) => setVoidReason(e.target.value)}
              placeholder="Enter mandatory audit reason (min 3 characters)"
              className="w-full rounded-lg border border-red-300 bg-white px-3 py-2 text-xs"
            />
            <div className="flex gap-2">
              <Button size="sm" variant="danger" isLoading={voidBusy} onClick={() => void handleConfirmVoid()}>
                Confirm Unpaid Void
              </Button>
              <Button size="sm" variant="outline" onClick={() => setVoidTarget(null)}>
                Cancel
              </Button>
            </div>
          </div>
        )}

        {invoices.length === 0 ? (
          <EmptyState title="No invoices found" description="Invoices issued in this laboratory appear here." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-aarogen-border text-aarogen-muted">
                <tr>
                  <th className="py-2 pr-4">Invoice</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 pr-4">Total / Paid</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-aarogen-border">
                {invoices.map((inv) => {
                  const canVoid = isUnpaidVoidable(inv);
                  const paidVal = Number(inv.paid ?? inv.paid_amount ?? 0);
                  const totalVal = Number(inv.total ?? inv.total_amount ?? 0);
                  const displayStatus = inv.cancellation_reason
                    ? "VOIDED"
                    : inv.status || (paidVal >= totalVal && totalVal > 0 ? "PAID" : "UNPAID");
                  return (
                    <tr key={inv.id}>
                      <td className="py-2.5 pr-4 font-mono font-semibold">
                        {inv.invoice_number || inv.order_number || inv.id.slice(0, 8)}
                      </td>
                      <td className="py-2.5 pr-4">
                        <StatusBadge tone={canVoid ? "warning" : "success"}>{displayStatus}</StatusBadge>
                      </td>
                      <td className="py-2.5 pr-4">
                        ₹{totalVal} / Paid ₹{paidVal}
                      </td>
                      <td className="py-2.5 text-right">
                        {canVoid ? (
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={() => {
                              setVoidTarget(inv);
                              setVoidReason("");
                              setVoidErr(null);
                            }}
                          >
                            <Ban className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Void Unpaid</span>
                          </Button>
                        ) : (
                          <span className="text-[11px] text-aarogen-muted">Protected (Paid/Settled)</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <BranchDirectoryCard labId={labId} mode="assigned" />
    </div>
  );
}
