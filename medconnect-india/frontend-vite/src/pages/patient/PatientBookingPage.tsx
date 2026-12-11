import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { BookingCatalogItem, LaboratorySummary, PatientTestOrder } from "@/lib/api/types";

export function PatientBookingPage() {
  const [labs, setLabs] = useState<LaboratorySummary[]>([]);
  const [selectedLabId, setSelectedLabId] = useState<string>("");
  const [catalog, setCatalog] = useState<BookingCatalogItem[]>([]);
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [orders, setOrders] = useState<PatientTestOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [bookingMsg, setBookingMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.allSettled([
      apiFetch<LaboratorySummary[]>(endpoints.laboratories.list),
      apiFetch<PatientTestOrder[]>(endpoints.patients.testOrders),
    ])
      .then(([labsRes, ordersRes]) => {
        if (labsRes.status === "fulfilled") setLabs(labsRes.value ?? []);
        if (ordersRes.status === "fulfilled") setOrders(ordersRes.value ?? []);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSelectLab = async (labId: string) => {
    setSelectedLabId(labId);
    setSelectedCodes([]);
    setBookingMsg(null);
    setError(null);
    if (!labId) {
      setCatalog([]);
      return;
    }
    setCatalogLoading(true);
    try {
      const items = await apiFetch<BookingCatalogItem[]>(endpoints.patients.bookingCatalog(labId));
      setCatalog(items ?? []);
    } catch (err) {
      setCatalog([]);
      setError(err instanceof Error ? err.message : "Failed to load laboratory test catalog.");
    } finally {
      setCatalogLoading(false);
    }
  };

  const toggleCode = (code: string) => {
    setSelectedCodes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]
    );
  };

  const handleBook = async () => {
    if (!selectedLabId || selectedCodes.length === 0) return;
    setSubmitting(true);
    setError(null);
    setBookingMsg(null);
    try {
      const requestId =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `${Date.now()}`;
      const res = await apiFetch<{ order_number?: string }>(
        endpoints.patients.bookTests(selectedLabId),
        {
          method: "POST",
          body: JSON.stringify({
            request_id: requestId,
            test_codes: selectedCodes,
          }),
        }
      );
      setBookingMsg(
        `Booking confirmed${res?.order_number ? ` (Order #${res.order_number})` : ""}.`
      );
      setSelectedCodes([]);
      const updatedOrders = await apiFetch<PatientTestOrder[]>(endpoints.patients.testOrders).catch(
        () => orders
      );
      setOrders(updatedOrders ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Booking failed.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState message="Loading diagnostic booking..." />;

  return (
    <div className="space-y-6">
      <Card
        title="Diagnostic Test Booking"
        subtitle="Select an accredited laboratory and tests directly from backend catalog pricing"
      >
        <div className="mb-4 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          Appointment time-slot selection and home-collection scheduling are not yet exposed by the
          backend (`LAB-002` pending); orders booked here enter the laboratory queue immediately.
        </div>
        {error && <ErrorState message={error} />}
        {bookingMsg && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            {bookingMsg}
          </div>
        )}

        <div className="space-y-4">
          <div>
            <label htmlFor="booking-lab" className="block text-xs font-semibold text-aarogen-navy">
              Select Laboratory
            </label>
            <select
              id="booking-lab"
              value={selectedLabId}
              onChange={(e) => void handleSelectLab(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Choose a laboratory...</option>
              {labs.map((lab) => (
                <option key={lab.id} value={lab.id}>
                  {lab.name} ({lab.code})
                  {lab.city ? ` · ${lab.city}` : ""}
                </option>
              ))}
            </select>
          </div>

          {catalogLoading && <LoadingState message="Loading laboratory test catalog..." />}

          {!catalogLoading && selectedLabId && catalog.length === 0 && (
            <EmptyState
              title="No active tests in catalog"
              description="This laboratory has not published active diagnostic tests."
            />
          )}

          {!catalogLoading && catalog.length > 0 && (
            <div className="space-y-3">
              <p className="text-xs font-semibold text-aarogen-navy">Available Tests</p>
              <ul className="divide-y divide-aarogen-border rounded-xl border border-aarogen-border">
                {catalog.map((item) => {
                  const checked = selectedCodes.includes(item.code);
                  return (
                    <li key={item.code} className="flex items-center justify-between gap-3 px-4 py-3 text-xs">
                      <label className="flex cursor-pointer items-center gap-3">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleCode(item.code)}
                          className="h-4 w-4 rounded border-aarogen-border text-aarogen-blue"
                        />
                        <div>
                          <span className="font-semibold text-aarogen-navy">{item.name}</span>
                          <span className="ml-2 font-mono text-[11px] text-aarogen-muted">
                            {item.code}
                          </span>
                        </div>
                      </label>
                      <span className="font-semibold text-aarogen-ink">
                        {typeof item.price === "number" ? `₹${item.price}` : "Price on request"}
                      </span>
                    </li>
                  );
                })}
              </ul>
              <Button
                onClick={() => void handleBook()}
                disabled={selectedCodes.length === 0}
                isLoading={submitting}
              >
                Confirm Test Booking ({selectedCodes.length} selected)
              </Button>
            </div>
          )}
        </div>
      </Card>

      <Card title="My Diagnostic Orders &amp; Booking History">
        {orders.length === 0 ? (
          <EmptyState
            title="No test bookings yet"
            description="Your booked diagnostic orders will appear here."
          />
        ) : (
          <ul className="divide-y divide-aarogen-border text-xs">
            {orders.map((ord) => (
              <li key={ord.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <div>
                  <span className="font-mono font-semibold text-aarogen-navy">
                    {ord.order_number || ord.id.slice(0, 8)}
                  </span>
                  {ord.laboratory_name && (
                    <span className="text-aarogen-muted"> · {ord.laboratory_name}</span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge tone="info">{ord.order_status || ord.status || "ORDERED"}</StatusBadge>
                  <span className="text-aarogen-muted">
                    {new Date(ord.created_at).toLocaleDateString()}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
