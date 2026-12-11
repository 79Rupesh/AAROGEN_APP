import React, { useCallback, useEffect, useState } from "react";
import { Printer, QrCode, Search, UserPlus } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  LabBillingSummary,
  LabInvoiceItem,
  LabPatientRecordItem,
  LabSampleItem,
  LabTestCatalogItem,
} from "@/lib/api/types";
import { useActiveLab } from "./labUtils";

export function ReceptionistDashboardPage({
  section = "desk",
}: {
  section?: "desk" | "intake" | "orders";
}) {
  const { membership, labId } = useActiveLab();
  const [patients, setPatients] = useState<LabPatientRecordItem[]>([]);
  const [catalog, setCatalog] = useState<LabTestCatalogItem[]>([]);
  const [samples, setSamples] = useState<LabSampleItem[]>([]);
  const [invoices, setInvoices] = useState<LabInvoiceItem[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Phone blind-index lookup & QR resolve
  const [phoneQuery, setPhoneQuery] = useState("");
  const [lookupResult, setLookupResult] = useState<string | null>(null);
  const [qrPid, setQrPid] = useState("");
  const [qrResult, setQrResult] = useState<string | null>(null);

  // Patient registration
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [dob, setDob] = useState("");
  const [gender, setGender] = useState("FEMALE");

  // Order & billing
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [payAmount, setPayAmount] = useState("");
  const [payMode, setPayMode] = useState<"CASH" | "CARD" | "UPI" | "BANK">("CASH");

  const loadDesk = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [patRes, catRes, sampRes, billRes] = await Promise.allSettled([
        apiFetch<LabPatientRecordItem[]>(endpoints.patients.labPatients(labId)),
        apiFetch<LabTestCatalogItem[]>(endpoints.laboratories.catalog(labId)),
        apiFetch<{ items?: LabSampleItem[] }>(endpoints.laboratories.samples(labId)),
        apiFetch<LabBillingSummary>(endpoints.laboratories.billing(labId)),
      ]);
      if (patRes.status === "fulfilled") {
        const list = patRes.value ?? [];
        setPatients(list);
        if (!selectedPatientId && list.length > 0) setSelectedPatientId(list[0].id);
      }
      if (catRes.status === "fulfilled") setCatalog(catRes.value ?? []);
      if (sampRes.status === "fulfilled") setSamples(sampRes.value?.items ?? []);
      if (billRes.status === "fulfilled") setInvoices(billRes.value?.invoices ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reception desk.");
    } finally {
      setLoading(false);
    }
  }, [labId, selectedPatientId]);

  useEffect(() => {
    void loadDesk();
  }, [loadDesk]);

  const handlePhoneLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLookupResult(null);
    try {
      const res = await apiFetch<{ found: boolean; ambiguous?: boolean; global_patient_id?: string; detail?: string }>(
        endpoints.patients.lookup,
        { method: "POST", body: JSON.stringify({ phone_number: phoneQuery.trim() }) }
      );
      if (!res.found) {
        setLookupResult("No patient identity matched that mobile number.");
      } else if (res.ambiguous) {
        setLookupResult(res.detail || "Multiple identities share this mobile; scan QR or Health ID.");
      } else {
        setLookupResult(`Matched Global Patient UUID: ${res.global_patient_id}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Phone lookup failed.");
    }
  };

  const handleQrResolve = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setQrResult(null);
    try {
      const res = await apiFetch<{
        valid: boolean;
        permanent_patient_id: string;
        patient_name: string;
        card_status: string;
      }>(endpoints.patients.qrResolve, {
        method: "POST",
        body: JSON.stringify({ pid: qrPid.trim().toUpperCase() }),
      });
      setQrResult(
        `Verified Card: ${res.patient_name} · Health ID ${res.permanent_patient_id} (${res.card_status})`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "QR resolution failed.");
    }
  };

  const handleRegisterPatient = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!labId) return;
    setError(null);
    setStatusMsg(null);
    try {
      const created = await apiFetch<LabPatientRecordItem>(endpoints.patients.labPatients(labId), {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName.trim(),
          phone_number: phone.trim(),
          date_of_birth: dob || undefined,
          gender,
        }),
      });
      setStatusMsg(`Registered patient ${created.full_name || fullName} (ID: ${created.id}).`);
      setFullName("");
      setPhone("");
      setDob("");
      setSelectedPatientId(created.id);
      await loadDesk();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Patient registration failed.");
    }
  };

  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!labId || !selectedPatientId || selectedCodes.length === 0) return;
    setError(null);
    setStatusMsg(null);
    try {
      const order = await apiFetch<{ id: string; order_number?: string }>(
        endpoints.laboratories.orders(labId),
        {
          method: "POST",
          body: JSON.stringify({
            lab_patient_record_id: selectedPatientId,
            test_codes: selectedCodes,
          }),
        }
      );
      setStatusMsg(`Order created (#${order.order_number || order.id}).`);
      setSelectedCodes([]);
      await loadDesk();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create diagnostic order.");
    }
  };

  const handleRecordPayment = async (invoiceId: string) => {
    if (!labId) return;
    const amt = Number(payAmount);
    if (!amt || amt <= 0) {
      setError("Enter a valid positive payment amount.");
      return;
    }
    setError(null);
    setStatusMsg(null);
    try {
      const requestId =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `${Date.now()}-0000-4000-8000-000000000000`;
      await apiFetch(endpoints.laboratories.recordPayment(labId, invoiceId), {
        method: "POST",
        body: JSON.stringify({ request_id: requestId, amount: amt, mode: payMode }),
      });
      setStatusMsg(`Recorded ₹${amt} payment for invoice.`);
      setPayAmount("");
      await loadDesk();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment recording failed.");
    }
  };

  if (loading) return <LoadingState message="Loading Receptionist Front Desk..." />;

  const selectedTotal = catalog
    .filter((c) => selectedCodes.includes(c.code))
    .reduce((acc, c) => acc + (c.price_inr ?? 0), 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-aarogen-navy">
            Receptionist Front Desk{membership?.laboratory_name ? ` · ${membership.laboratory_name}` : ""}
          </h1>
          <p className="text-xs text-aarogen-muted">
            Fast intake, Health ID resolution, backend-priced ordering, and billing
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => window.print()}>
          <Printer className="h-4 w-4" aria-hidden="true" />
          <span>Print Receipt</span>
        </Button>
      </div>

      {error && <ErrorState message={error} onRetry={loadDesk} />}
      {statusMsg && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
          {statusMsg}
        </div>
      )}

      {(section === "desk" || section === "intake") && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Search Patient &amp; Resolve Health ID" subtitle="POST /patients/lookup &amp; POST /patients/qr/resolve">
            <div className="space-y-4">
              <form onSubmit={handlePhoneLookup} className="flex gap-2">
                <input
                  aria-label="Mobile Number Lookup"
                  placeholder="10-digit mobile number"
                  value={phoneQuery}
                  onChange={(e) => setPhoneQuery(e.target.value)}
                  className="flex-1 rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                />
                <Button type="submit" size="sm">
                  <Search className="h-4 w-4" aria-hidden="true" />
                  <span>Lookup</span>
                </Button>
              </form>
              {lookupResult && <p className="text-xs text-aarogen-navy">{lookupResult}</p>}

              <form onSubmit={handleQrResolve} className="flex gap-2">
                <input
                  aria-label="Resolve 14-digit Health ID"
                  placeholder="14-digit Health ID or QR PID"
                  value={qrPid}
                  onChange={(e) => setQrPid(e.target.value)}
                  className="flex-1 rounded-lg border border-aarogen-border px-3 py-2 text-sm font-mono"
                />
                <Button type="submit" size="sm" variant="outline">
                  <QrCode className="h-4 w-4" aria-hidden="true" />
                  <span>Resolve</span>
                </Button>
              </form>
              {qrResult && <p className="text-xs text-emerald-800">{qrResult}</p>}
            </div>
          </Card>

          <Card title="Register New Lab Patient" subtitle="Creates encrypted tenant patient record">
            <form onSubmit={handleRegisterPatient} className="grid gap-3 sm:grid-cols-2">
              <input
                aria-label="Patient Full Name"
                placeholder="Full Name *"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                className="rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
              <input
                aria-label="Patient Phone"
                placeholder="Mobile Number *"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                required
                className="rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
              <input
                aria-label="Date of Birth"
                type="date"
                value={dob}
                onChange={(e) => setDob(e.target.value)}
                className="rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
              <select
                aria-label="Gender"
                value={gender}
                onChange={(e) => setGender(e.target.value)}
                className="rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
              >
                <option value="FEMALE">Female</option>
                <option value="MALE">Male</option>
                <option value="OTHER">Other</option>
              </select>
              <div className="sm:col-span-2">
                <Button type="submit" size="sm">
                  <UserPlus className="h-4 w-4" aria-hidden="true" />
                  <span>Register Patient</span>
                </Button>
              </div>
            </form>
          </Card>
        </div>
      )}

      {(section === "desk" || section === "orders") && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Create Test Order" subtitle="Select patient &amp; backend-priced assays">
            <form onSubmit={handlePlaceOrder} className="space-y-3">
              <select
                aria-label="Select Lab Patient"
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
                className="w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
              >
                <option value="">Choose patient...</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name || p.id.slice(0, 8)}
                    {p.permanent_patient_id ? ` · ${p.permanent_patient_id}` : ""}
                  </option>
                ))}
              </select>

              <ul className="max-h-48 divide-y divide-aarogen-border overflow-auto rounded-lg border border-aarogen-border text-xs">
                {catalog.map((item) => (
                  <li key={item.id} className="flex items-center justify-between px-3 py-2">
                    <label className="flex cursor-pointer items-center gap-2">
                      <input
                        type="checkbox"
                        checked={selectedCodes.includes(item.code)}
                        onChange={() =>
                          setSelectedCodes((prev) =>
                            prev.includes(item.code)
                              ? prev.filter((c) => c !== item.code)
                              : [...prev, item.code]
                          )
                        }
                      />
                      <span>{item.name} ({item.code})</span>
                    </label>
                    <span className="font-semibold">
                      {item.price_inr !== undefined ? `₹${item.price_inr}` : "—"}
                    </span>
                  </li>
                ))}
              </ul>

              <div className="flex items-center justify-between text-xs font-semibold">
                <span>Estimated Backend Total: ₹{selectedTotal}</span>
                <Button type="submit" size="sm" disabled={!selectedPatientId || selectedCodes.length === 0}>
                  Create Test Order
                </Button>
              </div>
            </form>
          </Card>

          <Card title="Invoices &amp; Payments" subtitle="Record payments &amp; check sample barcodes">
            <div className="mb-3 flex flex-wrap gap-2">
              <input
                aria-label="Payment Amount INR"
                type="number"
                min={1}
                placeholder="Payment amount (INR)"
                value={payAmount}
                onChange={(e) => setPayAmount(e.target.value)}
                className="w-44 rounded-lg border border-aarogen-border px-3 py-1.5 text-xs"
              />
              <select
                aria-label="Payment Mode"
                value={payMode}
                onChange={(e) => setPayMode(e.target.value as "CASH" | "CARD" | "UPI" | "BANK")}
                className="rounded-lg border border-aarogen-border bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="CASH">CASH</option>
                <option value="UPI">UPI</option>
                <option value="CARD">CARD</option>
                <option value="BANK">BANK</option>
              </select>
            </div>
            {invoices.length === 0 ? (
              <EmptyState title="No invoices" description="Invoices for diagnostic orders appear here." />
            ) : (
              <ul className="divide-y divide-aarogen-border text-xs">
                {invoices.slice(0, 6).map((inv) => {
                  const totalVal = Number(inv.total ?? inv.total_amount ?? 0);
                  const paidVal = Number(inv.paid ?? inv.paid_amount ?? 0);
                  const displayStatus = inv.cancellation_reason
                    ? "VOIDED"
                    : inv.status || (paidVal >= totalVal && totalVal > 0 ? "PAID" : "UNPAID");
                  return (
                    <li key={inv.id} className="flex items-center justify-between py-2.5">
                      <div>
                        <p className="font-mono font-semibold">
                          {inv.invoice_number || inv.order_number || inv.id.slice(0, 8)}
                        </p>
                        <p className="text-aarogen-muted">
                          Total ₹{totalVal} · Paid ₹{paidVal}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <StatusBadge tone={displayStatus === "PAID" ? "success" : "warning"}>
                          {displayStatus}
                        </StatusBadge>
                        {displayStatus !== "PAID" && displayStatus !== "VOIDED" && (
                          <Button size="sm" variant="outline" onClick={() => void handleRecordPayment(inv.id)}>
                            Pay
                          </Button>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}

            {samples.length > 0 && (
              <div className="mt-4 border-t border-aarogen-border pt-3">
                <p className="mb-2 text-xs font-semibold text-aarogen-navy">Recent Barcodes</p>
                <div className="flex flex-wrap gap-2 text-[11px]">
                  {samples.slice(0, 6).map((s) => (
                    <span key={s.id} className="rounded border border-aarogen-border bg-aarogen-surface-muted px-2 py-1 font-mono">
                      {s.barcode} ({s.status})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
