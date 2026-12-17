import { useCallback, useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import { useActiveLab } from "./labUtils";

interface LabSummary {
  currency: string;
  invoice_count: number;
  gross_billed: string;
  captured_total: string;
  refunded_total: string;
  net_collections: string;
}

interface LedgerEntry {
  id: string;
  journal_id: string;
  entry_type: string;
  account_code: string;
  debit_minor: number;
  credit_minor: number;
  description: string;
  created_at: string;
}

interface LabInvoiceRow {
  id: string;
  order_number: string;
  total: string;
  paid: string;
  due: string;
  refunded: string;
  refundable_minor: number;
  is_voided: boolean;
  payment_orders: Array<{ id: string; amount: string; status: string; provider_tx_ref?: string | null }>;
}

interface LabRefundRow {
  id: string;
  invoice_id: string;
  order_number: string;
  amount: string;
  reason: string;
  status: string;
  decision_note?: string | null;
}

interface SettlementItemRow {
  id: string;
  batch_ref: string;
  provider_tx_ref: string;
  expected_minor: number;
  settled_minor: number;
  fee_minor: number;
  match_status: string;
  resolution_note?: string | null;
}

interface ReconExceptionRow {
  id: string;
  invoice_id: string;
  expected_minor: number;
  captured_minor: number;
  reason: string;
  status: string;
  resolution_note?: string | null;
}

export function LabFinancePage() {
  const { labId: laboratoryId } = useActiveLab();
  const [summary, setSummary] = useState<LabSummary | null>(null);
  const [ledger, setLedger] = useState<LedgerEntry[]>([]);
  const [invoices, setInvoices] = useState<LabInvoiceRow[]>([]);
  const [refunds, setRefunds] = useState<LabRefundRow[]>([]);
  const [settlementItems, setSettlementItems] = useState<SettlementItemRow[]>([]);
  const [exceptions, setExceptions] = useState<ReconExceptionRow[]>([]);
  const [invoiceSearch, setInvoiceSearch] = useState("");
  const [selectedInvoiceId, setSelectedInvoiceId] = useState("");
  const [selectedOrderId, setSelectedOrderId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [ledgerDenied, setLedgerDenied] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [refundAmount, setRefundAmount] = useState("");
  const [refundReason, setRefundReason] = useState("");
  const [decisionNote, setDecisionNote] = useState("Verified against laboratory records");
  const [batchRef, setBatchRef] = useState("");
  const [txRef, setTxRef] = useState("");
  const [settledAmount, setSettledAmount] = useState("");
  const [resolutionNote, setResolutionNote] = useState("Reconciled with settlement statement");

  const loadFinance = useCallback(async () => {
    if (!laboratoryId) return;
    setLoading(true);
    setError(null);
    setLedgerDenied(false);
    try {
      const sum = await apiFetch<LabSummary>(endpoints.finance.summary(laboratoryId));
      setSummary(sum);
      try {
        const led = await apiFetch<{ entries: LedgerEntry[] }>(
          endpoints.finance.ledger(laboratoryId)
        );
        setLedger(led.entries || []);
      } catch {
        setLedgerDenied(true);
        setLedger([]);
      }
      const [invRes, refRes, setRes, excRes] = await Promise.all([
        apiFetch<{ invoices: LabInvoiceRow[] }>(endpoints.finance.invoices(laboratoryId)).catch(() => ({ invoices: [] })),
        apiFetch<{ refunds: LabRefundRow[] }>(endpoints.finance.refunds(laboratoryId)).catch(() => ({ refunds: [] })),
        apiFetch<{ items: SettlementItemRow[] }>(endpoints.finance.settlements(laboratoryId)).catch(() => ({ items: [] })),
        apiFetch<{ exceptions: ReconExceptionRow[] }>(endpoints.finance.reconciliationExceptions(laboratoryId)).catch(() => ({ exceptions: [] })),
      ]);
      setInvoices(invRes.invoices || []);
      setRefunds(refRes.refunds || []);
      setSettlementItems(setRes.items || []);
      setExceptions(excRes.exceptions || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load laboratory finance.");
    } finally {
      setLoading(false);
    }
  }, [laboratoryId]);

  useEffect(() => {
    void loadFinance();
  }, [loadFinance]);

  if (!laboratoryId) {
    return <EmptyState title="No Laboratory Selected" description="Select an active laboratory." />;
  }
  if (loading) return <LoadingState message="Loading laboratory financial summary..." />;
  if (error) return <ErrorState message={error} onRetry={() => void loadFinance()} />;

  const filteredInvoices = invoices.filter((inv) =>
    !invoiceSearch.trim() || inv.order_number.toLowerCase().includes(invoiceSearch.trim().toLowerCase())
  );
  const selectedInv = invoices.find((i) => i.id === selectedInvoiceId);
  const capturedOrders = (selectedInv?.payment_orders || []).filter((p) =>
    ["CAPTURED", "PARTIALLY_REFUNDED"].includes(p.status)
  );

  return (
    <div className="space-y-6">
      <Card title="Laboratory Financial Summary (TEST ONLY)" subtitle="Server-authoritative INR totals">
        {summary && (
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl bg-[#F5F9FC] p-4">
              <div className="text-xs text-slate-600">Gross Billed</div>
              <div className="text-lg font-bold text-[#102B4E]">₹{summary.gross_billed}</div>
            </div>
            <div className="rounded-xl bg-[#F5F9FC] p-4">
              <div className="text-xs text-slate-600">Captured</div>
              <div className="text-lg font-bold text-[#0756B8]">₹{summary.captured_total}</div>
            </div>
            <div className="rounded-xl bg-[#F5F9FC] p-4">
              <div className="text-xs text-slate-600">Refunded</div>
              <div className="text-lg font-bold text-amber-700">₹{summary.refunded_total}</div>
            </div>
            <div className="rounded-xl bg-[#F5F9FC] p-4">
              <div className="text-xs text-slate-600">Net Collections</div>
              <div className="text-lg font-bold text-[#45B936]">₹{summary.net_collections}</div>
            </div>
          </div>
        )}
      </Card>

      <Card title="Searchable Invoices & Refund Initiation" subtitle="Select an invoice and captured payment order (no manual UUID entry)">
        {actionMsg && <p className="mb-3 rounded bg-emerald-50 p-2 text-xs text-emerald-800">{actionMsg}</p>}
        {actionErr && <p className="mb-3 rounded bg-red-50 p-2 text-xs text-red-800">{actionErr}</p>}
        <input
          value={invoiceSearch}
          onChange={(e) => setInvoiceSearch(e.target.value)}
          placeholder="Search by order number..."
          className="mb-3 w-full max-w-sm rounded border border-slate-300 px-3 py-1.5 text-xs"
        />
        {filteredInvoices.length === 0 ? (
          <EmptyState title="No Invoices" description="No matching invoices found." />
        ) : (
          <div className="space-y-2 text-xs">
            {filteredInvoices.slice(0, 10).map((inv) => (
              <div key={inv.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3">
                <div>
                  <strong>{inv.order_number}</strong> · Total ₹{inv.total} · Paid ₹{inv.paid} · Refunded ₹{inv.refunded} · Refundable ₹{(inv.refundable_minor / 100).toFixed(2)}
                </div>
                {inv.refundable_minor > 0 && (
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedInvoiceId(inv.id);
                      const firstPo = inv.payment_orders.find((p) => ["CAPTURED", "PARTIALLY_REFUNDED"].includes(p.status));
                      setSelectedOrderId(firstPo?.id || "");
                    }}
                    className="rounded border border-[#0756B8] px-2.5 py-1 font-semibold text-[#0756B8]"
                  >
                    Select for Refund
                  </button>
                )}
              </div>
            ))}
          </div>
        )}

        {selectedInv && (
          <form
            className="mt-4 grid gap-2 rounded-xl border border-slate-200 bg-[#F5F9FC] p-3 text-xs sm:grid-cols-4"
            onSubmit={async (ev) => {
              ev.preventDefault();
              setActionMsg(null);
              setActionErr(null);
              try {
                const res = await apiFetch<{ id: string; status: string }>(
                  `${endpoints.finance.requestRefund(selectedInv.id)}?laboratory_id=${encodeURIComponent(laboratoryId)}`,
                  {
                    method: "POST",
                    body: JSON.stringify({
                      idempotency_key: `web-ref-${Date.now()}`,
                      payment_order_id: selectedOrderId,
                      amount: refundAmount,
                      reason: refundReason,
                    }),
                  }
                );
                setActionMsg(`Refund ${res.id} submitted (${res.status}).`);
                setSelectedInvoiceId("");
                setRefundAmount("");
                setRefundReason("");
                await loadFinance();
              } catch (err) {
                setActionErr(err instanceof Error ? err.message : "Refund request failed.");
              }
            }}
          >
            <select
              required
              value={selectedOrderId}
              onChange={(e) => setSelectedOrderId(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1"
            >
              {capturedOrders.map((po) => (
                <option key={po.id} value={po.id}>
                  Order ₹{po.amount} ({po.provider_tx_ref || po.status})
                </option>
              ))}
            </select>
            <input required value={refundAmount} onChange={(e) => setRefundAmount(e.target.value)} placeholder="Refund amount (INR)" className="rounded border border-slate-300 px-2 py-1" />
            <input required minLength={5} value={refundReason} onChange={(e) => setRefundReason(e.target.value)} placeholder="Reason" className="rounded border border-slate-300 px-2 py-1" />
            <button type="submit" className="rounded bg-[#0756B8] px-3 py-1.5 font-semibold text-white">Submit Refund Request</button>
          </form>
        )}
      </Card>

      <Card title="Refund Review & Approval Queues" subtitle="Dual-control segregation of duties & MFA-gated owner approval">
        <div className="mb-3 flex items-center gap-2 text-xs">
          <label htmlFor="lab-decision-note">Decision note:</label>
          <input
            id="lab-decision-note"
            value={decisionNote}
            onChange={(e) => setDecisionNote(e.target.value)}
            className="w-full max-w-md rounded border border-slate-300 px-2 py-1"
          />
        </div>
        {refunds.length === 0 ? (
          <EmptyState title="No Refunds" description="No refund requests recorded." />
        ) : (
          <div className="space-y-2 text-xs">
            {refunds.map((rf) => (
              <div key={rf.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3">
                <div>
                  <strong>{rf.order_number}</strong> · ₹{rf.amount} · <span className="font-semibold">{rf.status}</span> · {rf.reason}
                  {rf.decision_note ? ` · Note: ${rf.decision_note}` : ""}
                </div>
                <div className="flex gap-2">
                  {rf.status === "REQUESTED" && (
                    <>
                      <button
                        type="button"
                        onClick={async () => {
                          setActionErr(null);
                          try {
                            await apiFetch(`${endpoints.finance.reviewRefund(rf.id)}?laboratory_id=${encodeURIComponent(laboratoryId)}`, {
                              method: "POST",
                              body: JSON.stringify({ action: "UNDER_REVIEW", decision_note: decisionNote }),
                            });
                            setActionMsg(`Refund ${rf.order_number} moved to UNDER_REVIEW.`);
                            await loadFinance();
                          } catch (err) {
                            setActionErr(err instanceof Error ? err.message : "Review failed.");
                          }
                        }}
                        className="rounded bg-[#12B8DC] px-2.5 py-1 font-semibold text-white"
                      >
                        Start Review
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          setActionErr(null);
                          try {
                            await apiFetch(`${endpoints.finance.reviewRefund(rf.id)}?laboratory_id=${encodeURIComponent(laboratoryId)}`, {
                              method: "POST",
                              body: JSON.stringify({ action: "REJECTED", decision_note: decisionNote }),
                            });
                            setActionMsg(`Refund ${rf.order_number} REJECTED.`);
                            await loadFinance();
                          } catch (err) {
                            setActionErr(err instanceof Error ? err.message : "Reject failed.");
                          }
                        }}
                        className="rounded border border-red-300 px-2.5 py-1 font-semibold text-red-700"
                      >
                        Reject
                      </button>
                    </>
                  )}
                  {rf.status === "UNDER_REVIEW" && (
                    <button
                      type="button"
                      onClick={async () => {
                        setActionErr(null);
                        try {
                          await apiFetch(`${endpoints.finance.approveRefund(rf.id)}?laboratory_id=${encodeURIComponent(laboratoryId)}`, {
                            method: "POST",
                            body: JSON.stringify({ decision_note: decisionNote }),
                          });
                          setActionMsg(`Refund ${rf.order_number} APPROVED & COMPLETED.`);
                          await loadFinance();
                        } catch (err) {
                          setActionErr(err instanceof Error ? err.message : "Approval failed (requires OWNER/LAB_ADMIN + recent MFA).");
                        }
                      }}
                      className="rounded bg-[#45B936] px-2.5 py-1 font-semibold text-white"
                    >
                      Approve & Complete
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card title="Settlement Reconciliation & Discrepancy Resolution" subtitle="Import synthetic payout batch and resolve discrepancies inline">
        <form
          className="mb-4 grid gap-2 rounded-xl border border-slate-200 p-3 text-xs sm:grid-cols-4"
          onSubmit={async (ev) => {
            ev.preventDefault();
            setActionMsg(null);
            setActionErr(null);
            try {
              const today = new Date().toISOString().slice(0, 10);
              const res = await apiFetch<{ batch_id: string; status: string; discrepancies: number }>(
                endpoints.finance.importSettlement(laboratoryId),
                {
                  method: "POST",
                  body: JSON.stringify({
                    provider: "synthetic",
                    batch_ref: batchRef,
                    settlement_date: today,
                    items: [{ provider_tx_ref: txRef, settled_amount: settledAmount, fee_amount: "0.00" }],
                  }),
                }
              );
              setActionMsg(`Settlement ${batchRef}: ${res.status} (${res.discrepancies} discrepancies).`);
              setBatchRef("");
              setTxRef("");
              setSettledAmount("");
              await loadFinance();
            } catch (err) {
              setActionErr(err instanceof Error ? err.message : "Settlement import failed.");
            }
          }}
        >
          <input required value={batchRef} onChange={(e) => setBatchRef(e.target.value)} placeholder="Batch Ref" className="rounded border border-slate-300 px-2 py-1" />
          <input required value={txRef} onChange={(e) => setTxRef(e.target.value)} placeholder="Provider Tx Ref" className="rounded border border-slate-300 px-2 py-1" />
          <input required value={settledAmount} onChange={(e) => setSettledAmount(e.target.value)} placeholder="Settled Amount" className="rounded border border-slate-300 px-2 py-1" />
          <button type="submit" className="rounded bg-[#102B4E] px-3 py-1.5 font-semibold text-white">Import Synthetic Batch</button>
        </form>

        <div className="mb-2 flex items-center gap-2 text-xs">
          <label htmlFor="res-note">Resolution note:</label>
          <input id="res-note" value={resolutionNote} onChange={(e) => setResolutionNote(e.target.value)} className="w-full max-w-md rounded border border-slate-300 px-2 py-1" />
        </div>
        {settlementItems.length > 0 && (
          <div className="space-y-2 text-xs">
            {settlementItems.map((it) => (
              <div key={it.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3">
                <div>
                  <strong>{it.batch_ref}</strong> · {it.provider_tx_ref} · Expected ₹{(it.expected_minor / 100).toFixed(2)} · Settled ₹{(it.settled_minor / 100).toFixed(2)} · <strong>{it.match_status}</strong>
                </div>
                {["MISSING_INTERNAL", "MISSING_PROVIDER", "AMOUNT_MISMATCH", "UNMATCHED_REFUND"].includes(it.match_status) && (
                  <button
                    type="button"
                    onClick={async () => {
                      setActionErr(null);
                      try {
                        await apiFetch(endpoints.finance.resolveDiscrepancy(laboratoryId, it.id), {
                          method: "POST",
                          body: JSON.stringify({ resolution_note: resolutionNote }),
                        });
                        setActionMsg(`Discrepancy ${it.provider_tx_ref} resolved.`);
                        await loadFinance();
                      } catch (err) {
                        setActionErr(err instanceof Error ? err.message : "Resolution failed.");
                      }
                    }}
                    className="rounded bg-[#45B936] px-2.5 py-1 font-semibold text-white"
                  >
                    Resolve Discrepancy
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
        {exceptions.length > 0 && (
          <div className="mt-4 space-y-2 text-xs">
            <div className="font-semibold text-[#102B4E]">Reconciliation Exceptions</div>
            {exceptions.map((ex) => (
              <div key={ex.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3">
                <div>
                  <strong>{ex.reason}</strong> · Expected ₹{(ex.expected_minor / 100).toFixed(2)} · Captured ₹{(ex.captured_minor / 100).toFixed(2)} · <strong>{ex.status}</strong>
                </div>
                {ex.status === "OPEN" && (
                  <button
                    type="button"
                    onClick={async () => {
                      setActionErr(null);
                      try {
                        await apiFetch(endpoints.finance.resolveReconciliationException(laboratoryId, ex.id), {
                          method: "POST",
                          body: JSON.stringify({ resolution_note: resolutionNote }),
                        });
                        setActionMsg("Reconciliation exception resolved.");
                        await loadFinance();
                      } catch (err) {
                        setActionErr(err instanceof Error ? err.message : "Exception resolution failed.");
                      }
                    }}
                    className="rounded bg-[#0756B8] px-2.5 py-1 font-semibold text-white"
                  >
                    Resolve Exception
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card title="Immutable Double-Entry Ledger" subtitle="Restricted to authorized management roles">
        {ledgerDenied ? (
          <EmptyState
            title="Ledger Restricted"
            description="Your laboratory role is not authorized to view the double-entry ledger."
          />
        ) : ledger.length === 0 ? (
          <EmptyState title="No Ledger Entries" description="No posted financial entries yet." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-600">
                  <th className="py-2 pr-3">Account</th>
                  <th className="py-2 pr-3">Type</th>
                  <th className="py-2 pr-3">Debit (paise)</th>
                  <th className="py-2 pr-3">Credit (paise)</th>
                  <th className="py-2">Description</th>
                </tr>
              </thead>
              <tbody>
                {ledger.map((e) => (
                  <tr key={e.id} className="border-b border-slate-100">
                    <td className="py-2 pr-3 font-mono">{e.account_code}</td>
                    <td className="py-2 pr-3">{e.entry_type}</td>
                    <td className="py-2 pr-3">{e.debit_minor}</td>
                    <td className="py-2 pr-3">{e.credit_minor}</td>
                    <td className="py-2">{e.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
