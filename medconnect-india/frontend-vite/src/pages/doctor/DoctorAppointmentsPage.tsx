import React, { useCallback, useEffect, useState } from "react";
import { Calendar, Clock } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";

interface AvailabilitySlot {
  id: string;
  organization_name: string;
  slot_start: string;
  slot_end: string;
  timezone_name: string;
  status: string;
}

interface DoctorAppointmentItem {
  id: string;
  slot_id: string;
  patient_name: string;
  organization_name: string;
  slot_start: string;
  slot_end: string;
  timezone_name: string;
  status: string;
  reason?: string | null;
}

export function DoctorAppointmentsPage() {
  const [slots, setSlots] = useState<AvailabilitySlot[]>([]);
  const [appointments, setAppointments] = useState<DoctorAppointmentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [slotStart, setSlotStart] = useState("");
  const [durationMins, setDurationMins] = useState("30");
  const [timezoneName, setTimezoneName] = useState("Asia/Kolkata");
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sRes, aRes] = await Promise.all([
        apiFetch<AvailabilitySlot[]>(endpoints.doctors.availability),
        apiFetch<DoctorAppointmentItem[]>(endpoints.doctors.appointments),
      ]);
      setSlots(sRes ?? []);
      setAppointments(aRes ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load doctor schedule.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handlePublish = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!slotStart) return;
    setSaving(true);
    setError(null);
    try {
      const start = new Date(slotStart);
      const mins = Math.max(5, Math.min(240, Number(durationMins) || 30));
      const end = new Date(start.getTime() + mins * 60_000);
      await apiFetch(endpoints.doctors.availability, {
        method: "POST",
        body: JSON.stringify({
          slot_start: start.toISOString(),
          slot_end: end.toISOString(),
          timezone_name: timezoneName,
        }),
      });
      setSlotStart("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to publish slot.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading doctor availability and appointments..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <Card className="p-5">
        <div className="flex items-center gap-2 mb-4">
          <Calendar className="h-5 w-5 text-[#0756B8]" />
          <h2 className="text-lg font-semibold text-[#102B4E]">Publish Availability Slot</h2>
        </div>
        <form onSubmit={handlePublish} className="grid gap-3 md:grid-cols-4">
          <input
            type="datetime-local"
            aria-label="Slot start"
            className="rounded-lg border px-3 py-2 text-sm"
            value={slotStart}
            onChange={(e) => setSlotStart(e.target.value)}
            required
          />
          <input
            type="number"
            aria-label="Duration minutes"
            className="rounded-lg border px-3 py-2 text-sm"
            value={durationMins}
            min={5}
            max={240}
            onChange={(e) => setDurationMins(e.target.value)}
          />
          <input
            type="text"
            aria-label="Timezone"
            className="rounded-lg border px-3 py-2 text-sm"
            value={timezoneName}
            onChange={(e) => setTimezoneName(e.target.value)}
          />
          <Button type="submit" disabled={saving}>
            {saving ? "Publishing..." : "Publish Slot"}
          </Button>
        </form>
      </Card>

      <Card className="p-5">
        <div className="flex items-center gap-2 mb-4">
          <Clock className="h-5 w-5 text-[#0756B8]" />
          <h2 className="text-lg font-semibold text-[#102B4E]">Booked Appointments</h2>
        </div>
        {appointments.length === 0 ? (
          <EmptyState title="No booked appointments" description="Confirmed patient bookings will appear here." />
        ) : (
          <div className="space-y-3">
            {appointments.map((appt) => (
              <div key={appt.id} className="flex items-center justify-between rounded-lg border p-3">
                <div>
                  <p className="font-medium text-[#102B4E]">{appt.patient_name}</p>
                  <p className="text-xs text-slate-500">
                    {new Date(appt.slot_start).toLocaleString()} · {appt.organization_name}
                  </p>
                </div>
                <StatusBadge tone="info">{appt.status}</StatusBadge>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card className="p-5">
        <h3 className="text-base font-semibold text-[#102B4E] mb-3">Published Slots ({slots.length})</h3>
        {slots.length === 0 ? (
          <EmptyState title="No slots published" description="Publish an availability window above." />
        ) : (
          <div className="grid gap-2 md:grid-cols-2">
            {slots.map((slot) => (
              <div key={slot.id} className="flex items-center justify-between rounded-lg border p-3 text-sm">
                <span>
                  {new Date(slot.slot_start).toLocaleString()} ({slot.timezone_name})
                </span>
                <StatusBadge tone="success">{slot.status}</StatusBadge>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
