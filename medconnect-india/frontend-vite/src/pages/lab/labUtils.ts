import { useAuth } from "@/lib/auth/AuthContext";
import { getActiveLabMembership } from "@/lib/auth/navigation";

export function useActiveLab() {
  const { user } = useAuth();
  const membership = getActiveLabMembership(user);
  return {
    user,
    membership,
    labId: membership?.laboratory_id ?? "",
    role: membership?.role ?? "",
  };
}

/**
 * Small-cell privacy suppression for aggregate patient-derived dashboards:
 * suppresses non-zero counts below 5 patients to prevent indirect identification.
 */
export function formatSmallCellCount(count: number | undefined | null): string {
  if (count === undefined || count === null) return "—";
  if (count > 0 && count < 5) return "<5 (Suppressed)";
  return String(count);
}

export function todayIsoDate(): string {
  return new Date().toISOString().slice(0, 10);
}
