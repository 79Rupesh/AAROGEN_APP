import { useCallback, useEffect, useRef, useState } from "react";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";

interface PatientBill {
  id: string;
  tenant_id: string;
  order_number: string;
  laboratory_name: string;
  total: string;
  paid: string;
  due: string;
  cancellation_reason?: string | null;
  created_at: string;
}

interface PaymentOrderItem {
  id: string;
  tenant_id: string;
  invoice_id: string;
  order_number: string;
  laboratory_name: string;
  amount: string;
  status: string;
  provider_order_ref: string;
  provider_tx_ref?: string | null;
}

interface RefundItem {
  id: string;
  invoice_id: string;
  payment_order_id: string;
  order_number: string;
  amount: string;
  reason: string;
  status: string;
  decision_note?: string | null;
}

interface VerifiedReceipt {
  receipt_ref: string;
  invoice_id: string;
  laboratory_name: string;
  currency: string;
  total: string;
  original_total?: string;
  confirmed_paid: string;
  confirmed_refunded?: string;
  net_paid?: string;
  outstanding_due?: string;
  status: string;
}

export function PatientBillingPage() {
  const [bills, setBills] = useState<PatientBill[]>([]);
  const [orders, setOrders] = useState<PaymentOrderItem[]>([]);
  const [refunds, setRefunds] = useState<RefundItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<VerifiedReceipt | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<"CAPTURED" | "PENDING" | "FAILED">("CAPTURED");
  const [refundTarget, setRefundTarget] = useState<PaymentOrderItem | null>(null);
  const [refundAmount, setRefundAmount] = useState("");
  const [refundReason, setRefundReason] = useState("");
  const loadEpochRef = useRef(0);
  const active = useRef(false);
  const locked = useRef(false);
  const attempts = useRef(new Map<string,string>());
  const attempt = (intent: string) => {
    const key = attempts.current.get(intent) ?? crypto.randomUUID();
    attempts.current.set(intent, key);
    return key;
  };

  const loadAll = useCallback(async () => {
    const epoch = ++loadEpochRef.current;
    setLoading(true);
    setError(null);
    try {
      const [billsData, ordersData, refundsData] = await Promise.all([
        apiFetch<PatientBill[]>(endpoints.patients.bills),
        apiFetch<PaymentOrderItem[]>(endpoints.finance.myPaymentOrders),
        apiFetch<RefundItem[]>(endpoints.finance.myRefunds),
      ]);
      if (epoch !== loadEpochRef.current) return;
      setBills(Array.isArray(billsData) ? billsData : []);
      setOrders(Array.isArray(ordersData) ? ordersData : []);
      setRefunds(Array.isArray(refundsData) ? refundsData : []);
    } catch (err) {
      if (epoch !== loadEpochRef.current) return;
      setError(err instanceof Error ? err.message : "Failed to load patient invoices.");
    } finally {
      if (epoch === loadEpochRef.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    active.current = true;
    void loadAll();
    return () => {
      active.current = false;
      ++loadEpochRef.current;
    };
  }, [loadAll]);

  const handleSyntheticCheckout = async (bill: PatientBill) => {
    if (locked.current) return;
    locked.current = true;
    setBusyId(bill.id);
    setError(null);
    setNotice(null);
    try {
      let pendingOrder = orders.find(
        (po) => po.invoice_id === bill.id && (po.status === "PENDING" || po.status === "CREATED" || po.status === "AUTHORIZED")
      );
      if (!pendingOrder) {
        const latestOrders = await apiFetch<PaymentOrderItem[]>(endpoints.finance.myPaymentOrders);
        pendingOrder = (Array.isArray(latestOrders) ? latestOrders : []).find(
          (po) => po.invoice_id === bill.id && (po.status === "PENDING" || po.status === "CREATED" || po.status === "AUTHORIZED")
        );
      }
      if (!active.current) return;
      const orderId = pendingOrder
        ? pendingOrder.id
        : (
            await apiFetch<{ id: string; status: string }>(
              endpoints.finance.createPaymentOrder(bill.id),
              {
                method: "POST",
                body: JSON.stringify({
                  idempotency_key: attempt(bill.id),
                  laboratory_id: bill.tenant_id,
                }),
              }
            )
          ).id;
      if (!active.current) return;
      const verified = await apiFetch<{ status: string }>(
        `${endpoints.finance.verifyPaymentOrder(orderId)}?laboratory_id=${encodeURIComponent(bill.tenant_id)}`,
        {
          method: "POST",
          body: JSON.stringify({ simulated_outcome: outcome }),
        }
      );
      if (!active.current) return;
      attempts.current.delete(bill.id);
      setNotice(`TEST ONLY synthetic payment ${verified.status} for order ${bill.order_number}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Synthetic checkout failed.");
    } finally {
      locked.current = false;
      setBusyId(null);
    }
  };

  const handleRecoverOrder = async (po: PaymentOrderItem, nextOutcome: "CAPTURED" | "FAILED") => {
    if (locked.current) return;
    locked.current = true;
    setBusyId(po.id);
    setError(null);
    setNotice(null);
    try {
      if (!active.current) return;
      const verified = await apiFetch<{ status: string }>(
        `${endpoints.finance.verifyPaymentOrder(po.id)}?laboratory_id=${encodeURIComponent(po.tenant_id)}`,
        {
          method: "POST",
          body: JSON.stringify({ simulated_outcome: nextOutcome }),
        }
      );
      if (!active.current) return;
      attempts.current.delete(po.invoice_id);
      setNotice(`TEST ONLY payment order ${po.order_number} updated to ${verified.status}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update payment order.");
    } finally {
      locked.current = false;
      setBusyId(null);
    }
  };

  const handleViewReceipt = async (bill: PatientBill) => {
    if (locked.current) return;
    locked.current = true;
    setBusyId(bill.id);
    setError(null);
    try {
      const data = await apiFetch<VerifiedReceipt>(
        `${endpoints.finance.receipt(bill.id)}?laboratory_id=${encodeURIComponent(bill.tenant_id)}`
      );
      setReceipt(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verified receipt unavailable.");
    } finally {
      locked.current = false;
      setBusyId(null);
    }
  };

  const handleSubmitRefund = async (ev: React.FormEvent) => {
    ev.preventDefault();
    if (!refundTarget) return;
    if (locked.current) return;
    locked.current = true;
    setBusyId(refundTarget.id);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<{ id: string; status: string }>(
        `${endpoints.finance.requestPatientRefund(refundTarget.invoice_id)}?laboratory_id=${encodeURIComponent(refundTarget.tenant_id)}`,
        {
          method: "POST",
          body: JSON.stringify({
            idempotency_key: attempt(`refund-${refundTarget.id}`),
            payment_order_id: refundTarget.id,
            amount: refundAmount,
            reason: refundReason,
          }),
        }
      );
      if (!active.current) return;
      attempts.current.delete(`refund-${refundTarget.id}`);
      setNotice(`Refund request submitted (${res.status}).`);
      setRefundTarget(null);
      setRefundAmount("");
      setRefundReason("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Refund request failed.");
    } finally {
      locked.current = false;
      setBusyId(null);
    }
  };

  if (loading) return <LoadingState message="Loading patient invoices..." />;

  return (
    <div className="space-y-6">
      <Card
        title="Invoices & TEST ONLY Checkout"
        subtitle="Server-authoritative INR billing. Never collects card numbers, CVV, or UPI PINs."
      >
        <div className="mb-3 flex items-center gap-2 text-xs text-slate-700">
          <label htmlFor="sim-outcome">Simulated outcome:</label>
          <select
            id="sim-outcome"
            value={outcome}
            onChange={(e) => setOutcome(e.target.value as "CAPTURED" | "PENDING" | "FAILED")}
            className="rounded border border-slate-300 px-2 py-1"
          >
            <option value="CAPTURED">CAPTURED</option>
            <option value="PENDING">PENDING</option>
            <option value="FAILED">FAILED</option>
          </select>
        </div>
        {error && <ErrorState message={error} onRetry={() => void loadAll()} />}
        {notice && (
          <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
            {notice}
          </div>
        )}
        {bills.length === 0 ? (
          <EmptyState title="No Invoices" description="No laboratory invoices have been issued yet." />
        ) : (
          <div className="space-y-3">
            {bills.map((bill) => {
              const dueNum = Number(bill.due || 0);
              const paidNum = Number(bill.paid || 0);
              return (
                <div
                  key={bill.id}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4"
                >
                  <div>
                    <div className="text-sm font-semibold text-[#102B4E]">
                      {bill.laboratory_name} · Order {bill.order_number}
                    </div>
                    <div className="text-xs text-slate-600">
                      Total: ₹{bill.total} · Paid: ₹{bill.paid} · Due: ₹{bill.due}
                      {bill.cancellation_reason ? ` · Voided: ${bill.cancellation_reason}` : ""}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {dueNum > 0 && !bill.cancellation_reason && (
                      <button
                        type="button"
                        disabled={busyId === bill.id}
                        onClick={() => void handleSyntheticCheckout(bill)}
                        className="rounded-lg bg-[#0756B8] px-3 py-2 text-xs font-semibold text-white hover:bg-[#064596] disabled:opacity-50"
                      >
                        {busyId === bill.id ? "Processing..." : `TEST ONLY Pay ₹${bill.due}`}
                      </button>
                    )}
                    {paidNum > 0 && (
                      <button
                        type="button"
                        disabled={busyId === bill.id}
                        onClick={() => void handleViewReceipt(bill)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-[#102B4E] hover:bg-slate-50"
                      >
                        View Receipt
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>

      {receipt && (
        <Card title="Verified Receipt" subtitle={receipt.laboratory_name}>
          <div className="grid gap-2 text-sm text-slate-700 sm:grid-cols-3">
            <div>Reference: <strong>{receipt.receipt_ref}</strong></div>
            <div>Status: <strong>{receipt.status}</strong></div>
            <div>Original Total: <strong>₹{receipt.original_total ?? receipt.total}</strong></div>
            <div>Confirmed Paid: <strong>₹{receipt.confirmed_paid}</strong></div>
            <div>Confirmed Refunded: <strong>₹{receipt.confirmed_refunded ?? "0.00"}</strong></div>
            <div>Net Paid: <strong>₹{receipt.net_paid ?? receipt.confirmed_paid}</strong></div>
          </div>
        </Card>
      )}

      {orders.length > 0 && (
        <Card title="Payment History & Pending Recovery" subtitle="Server-authoritative payment orders">
          <div className="space-y-2 text-xs">
            {orders.map((po) => (
              <div key={po.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3">
                <div>
                  <strong>{po.order_number}</strong> · ₹{po.amount} · <span className="font-semibold">{po.status}</span> · {po.provider_order_ref}
                </div>
                <div className="flex gap-2">
                  {["CREATED", "PENDING", "AUTHORIZED"].includes(po.status) && (
                    <>
                      <button
                        type="button"
                        disabled={busyId === po.id}
                        onClick={() => void handleRecoverOrder(po, "CAPTURED")}
                        className="rounded bg-[#45B936] px-2.5 py-1 font-semibold text-white"
                      >
                        Confirm Payment
                      </button>
                      <button
                        type="button"
                        disabled={busyId === po.id}
                        onClick={() => void handleRecoverOrder(po, "FAILED")}
                        className="rounded border border-slate-300 px-2.5 py-1 font-semibold text-slate-700"
                      >
                        Mark Failed
                      </button>
                    </>
                  )}
                  {["CAPTURED", "PARTIALLY_REFUNDED"].includes(po.status) && (
                    <button
                      type="button"
                      onClick={() => {
                        setRefundTarget(po);
                        setRefundAmount(po.amount);
                      }}
                      className="rounded border border-[#0756B8] px-2.5 py-1 font-semibold text-[#0756B8]"
                    >
                      Request Refund
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {refundTarget && (
        <Card title={`Request Refund (${refundTarget.order_number})`} subtitle="Subject to laboratory review & approval">
          <form onSubmit={(e) => void handleSubmitRefund(e)} className="grid gap-3 sm:grid-cols-3 text-xs">
            <input
              required
              value={refundAmount}
              onChange={(e) => setRefundAmount(e.target.value)}
              placeholder="Amount (INR)"
              className="rounded border border-slate-300 px-2 py-1.5"
            />
            <input
              required
              minLength={5}
              value={refundReason}
              onChange={(e) => setRefundReason(e.target.value)}
              placeholder="Reason for refund"
              className="rounded border border-slate-300 px-2 py-1.5"
            />
            <div className="flex gap-2">
              <button type="submit" disabled={busyId === refundTarget.id} className="rounded bg-[#0756B8] px-3 py-1.5 font-semibold text-white">
                Submit Refund
              </button>
              <button type="button" onClick={() => setRefundTarget(null)} className="rounded border border-slate-300 px-3 py-1.5">
                Cancel
              </button>
            </div>
          </form>
        </Card>
      )}

      {refunds.length > 0 && (
        <Card title="Refund History" subtitle="Live refund status">
          <div className="space-y-2 text-xs">
            {refunds.map((rf) => (
              <div key={rf.id} className="rounded-lg border border-slate-200 p-3">
                <strong>{rf.order_number}</strong> · ₹{rf.amount} · <span className="font-semibold">{rf.status}</span> · {rf.reason}
                {rf.decision_note ? ` · Note: ${rf.decision_note}` : ""}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
