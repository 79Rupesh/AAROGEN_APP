import { CheckCircle2, Clock, FileWarning, ShieldAlert, XCircle } from "lucide-react";
import { StatusBadge, type BadgeTone } from "@/components/ui/StatusBadge";
import type { RecordVerificationStatus } from "@/lib/api/types";

const STATUS_META: Record<
  RecordVerificationStatus,
  { label: string; tone: BadgeTone; Icon: typeof CheckCircle2 }
> = {
  VERIFIED: { label: "Verified", tone: "success", Icon: CheckCircle2 },
  UNVERIFIED: { label: "Unverified (Patient Upload)", tone: "warning", Icon: FileWarning },
  PENDING: { label: "Pending Verification", tone: "info", Icon: Clock },
  REJECTED: { label: "Rejected", tone: "danger", Icon: XCircle },
  AMENDED: { label: "Amended", tone: "warning", Icon: ShieldAlert },
};

export function VerificationStatusBadge({
  status,
}: {
  status?: RecordVerificationStatus | string | null;
}) {
  const normalized = (status?.toUpperCase() || "PENDING") as RecordVerificationStatus;
  const meta = STATUS_META[normalized] ?? STATUS_META.PENDING;
  const Icon = meta.Icon;

  return (
    <StatusBadge tone={meta.tone}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{meta.label}</span>
    </StatusBadge>
  );
}
