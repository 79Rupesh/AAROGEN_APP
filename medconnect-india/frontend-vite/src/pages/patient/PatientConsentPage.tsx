import { useCallback, useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { ConsentControls } from "@/components/phr/ConsentControls";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { ConsentAccessEvent, ConsentRecord } from "@/lib/api/types";

export function PatientConsentPage() {
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadConsents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<ConsentRecord[]>(endpoints.consent.me);
      setConsents(data ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load consent permissions.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadConsents();
  }, [loadConsents]);

  const handleAction = async (id: string, action: "approve" | "reject" | "revoke") => {
    setBusyId(id);
    setError(null);
    try {
      const path =
        action === "approve"
          ? endpoints.consent.approve(id)
          : action === "reject"
            ? endpoints.consent.reject(id)
            : endpoints.consent.revoke(id);
      await apiFetch(path, { method: "POST" });
      await loadConsents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Consent action failed.");
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <LoadingState message="Loading consent permissions..." />;
  if (error) return <ErrorState message={error} onRetry={loadConsents} />;

  return (
    <Card
      title="Consent Management"
      subtitle="Review, approve, reject, or revoke doctor and laboratory access to your medical records"
    >
      <ConsentControls
        consents={consents}
        busyId={busyId}
        onApprove={(id) => void handleAction(id, "approve")}
        onReject={(id) => void handleAction(id, "reject")}
        onRevoke={(id) => void handleAction(id, "revoke")}
      />
    </Card>
  );
}

export function PatientAccessHistoryPage() {
  const [events, setEvents] = useState<ConsentAccessEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<ConsentAccessEvent[]>(endpoints.consent.history)
      .then((res) => setEvents(res ?? []))
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load access history."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Loading record access history..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <Card title="Record Access Audit History" subtitle="Every consent grant, view, and revocation event">
      {events.length === 0 ? (
        <EmptyState
          title="No access events recorded"
          description="Consent grants, doctor views, and revocations will be logged here."
        />
      ) : (
        <ul className="divide-y divide-aarogen-border text-xs">
          {events.map((ev) => (
            <li key={ev.id} className="flex flex-wrap justify-between gap-2 py-3">
              <div>
                <span className="font-semibold text-aarogen-navy">
                  {ev.event_type || ev.action || "ACCESS_EVENT"}
                </span>
                {ev.actor_name && <span className="text-aarogen-muted"> · {ev.actor_name}</span>}
              </div>
              <span className="text-aarogen-muted">
                {new Date(ev.created_at || ev.occurred_at || "").toLocaleString()}
              </span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
