import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState } from "@/components/ui/States";
import type { ConsentRecord } from "@/lib/api/types";

interface ConsentControlsProps {
  consents: ConsentRecord[];
  busyId?: string | null;
  onApprove?: (id: string) => void;
  onReject?: (id: string) => void;
  onRevoke?: (id: string) => void;
}

// eslint-disable-next-line react-refresh/only-export-components
export function getEffectiveConsentStatus(c: ConsentRecord): string {
  const raw = (c.status || "").toUpperCase();
  if ((raw === "ACTIVE" || raw === "APPROVED") && c.expires_at) {
    const exp = new Date(c.expires_at).getTime();
    if (!Number.isNaN(exp) && exp <= Date.now()) {
      return "EXPIRED";
    }
  }
  return raw;
}

export function ConsentControls({
  consents,
  busyId,
  onApprove,
  onReject,
  onRevoke,
}: ConsentControlsProps) {
  if (consents.length === 0) {
    return (
      <EmptyState
        title="No consent requests"
        description="When a doctor or healthcare provider requests access to your records, you can approve, reject, or revoke access here."
      />
    );
  }

  return (
    <div className="space-y-3">
      {consents.map((c) => {
        const status = getEffectiveConsentStatus(c);
        const isActive = status === "ACTIVE" || status === "APPROVED";
        const tone = isActive
          ? "success"
          : status === "PENDING"
            ? "warning"
            : status === "REVOKED" || status === "REJECTED"
              ? "danger"
              : "neutral";

        const providerLabel =
          c.requesting_doctor_name ||
          c.doctor_name ||
          c.requesting_lab_name ||
          c.disclosing_lab_name ||
          c.laboratory_name ||
          c.doctor_email ||
          "Healthcare Provider";

        const createdDate = c.created_at || c.requested_at;

        return (
          <div
            key={c.id}
            className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-aarogen-border bg-white p-4 shadow-sm"
          >
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-semibold text-aarogen-navy">{providerLabel}</span>
                <StatusBadge tone={tone}>{status}</StatusBadge>
              </div>
              <p className="mt-1 text-xs text-aarogen-muted">
                Scope: {c.scope}
                {c.purpose ? ` · Purpose: ${c.purpose}` : ""}
                {createdDate ? ` · Created ${new Date(createdDate).toLocaleString()}` : ""}
                {c.expires_at ? ` · Expires ${new Date(c.expires_at).toLocaleDateString()}` : ""}
              </p>
            </div>

            <div className="flex items-center gap-2">
              {status === "PENDING" && onApprove && (
                <Button size="sm" isLoading={busyId === c.id} onClick={() => onApprove(c.id)}>
                  Approve
                </Button>
              )}
              {status === "PENDING" && onReject && (
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={busyId === c.id}
                  onClick={() => onReject(c.id)}
                >
                  Reject
                </Button>
              )}
              {isActive && onRevoke && (
                <Button
                  variant="danger"
                  size="sm"
                  isLoading={busyId === c.id}
                  onClick={() => onRevoke(c.id)}
                >
                  Revoke Access
                </Button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
