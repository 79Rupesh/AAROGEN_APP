import { AlertTriangle, Inbox, Loader2, ShieldAlert } from "lucide-react";
import { Button } from "./Button";

export function LoadingState({ message = "Loading records..." }: { message?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col items-center justify-center gap-3 rounded-xl border border-aarogen-border bg-aarogen-surface p-10 text-center"
    >
      <Loader2 className="h-7 w-7 animate-spin text-aarogen-blue" aria-hidden="true" />
      <p className="text-sm font-medium text-aarogen-muted">{message}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-aarogen-border bg-aarogen-surface p-8 text-center">
      <Inbox className="h-8 w-8 text-aarogen-muted" aria-hidden="true" />
      <h3 className="text-sm font-semibold text-aarogen-navy">{title}</h3>
      <p className="max-w-md text-xs text-aarogen-muted">{description}</p>
      {actionLabel && onAction && (
        <Button variant="outline" size="sm" onClick={onAction} className="mt-2">
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  statusCode,
  onRetry,
}: {
  title?: string;
  message: string;
  statusCode?: number;
  onRetry?: () => void;
}) {
  const isForbidden = statusCode === 403;
  const Icon = isForbidden ? ShieldAlert : AlertTriangle;

  return (
    <div
      role="alert"
      className="flex flex-col items-start gap-3 rounded-xl border border-red-200 bg-red-50/70 p-5 text-red-900"
    >
      <div className="flex items-center gap-2">
        <Icon className="h-5 w-5 text-red-600" aria-hidden="true" />
        <h3 className="text-sm font-semibold">
          {title}
          {statusCode ? ` (HTTP ${statusCode})` : ""}
        </h3>
      </div>
      <p className="text-xs leading-relaxed text-red-800">{message}</p>
      {onRetry && (
        <Button variant="outline" size="sm" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
