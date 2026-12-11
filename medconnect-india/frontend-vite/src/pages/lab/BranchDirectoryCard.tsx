import { useCallback, useEffect, useState } from "react";
import { Building2, ShieldCheck } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState } from "@/components/ui/States";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { SandboxBranchItem } from "@/lib/api/types";

interface BranchDirectoryCardProps {
  labId: string | null;
  mode: "all" | "assigned";
}

export function BranchDirectoryCard({ labId, mode }: BranchDirectoryCardProps) {
  const [branches, setBranches] = useState<SandboxBranchItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [unavailable, setUnavailable] = useState<string | null>(null);

  const loadBranches = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setUnavailable(null);
    try {
      const url =
        mode === "assigned"
          ? endpoints.branchSandbox.assignedBranches(labId)
          : endpoints.branchSandbox.branches(labId);
      const res = await apiFetch<{ branches?: SandboxBranchItem[] }>(url);
      setBranches(res?.branches ?? []);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 404 || err.status === 501 || err.status === 403)) {
        setUnavailable(
          err.status === 403
            ? "Branch governance access requires explicit branch assignment and fresh step-up verification."
            : "Branch management sandbox routes are isolated and not mounted in the active production API."
        );
      } else {
        setUnavailable(err instanceof Error ? err.message : "Branch directory unavailable.");
      }
      setBranches([]);
    } finally {
      setLoading(false);
    }
  }, [labId, mode]);

  useEffect(() => {
    void loadBranches();
  }, [loadBranches]);

  return (
    <Card
      title={mode === "assigned" ? "Assigned Branches (BRANCH-003)" : "Laboratory Branches (BRANCH-003)"}
      subtitle={
        mode === "assigned"
          ? "Explicitly assigned branches derived from server-side memberships"
          : "Site-verified branch directory and activation status"
      }
    >
      {loading ? (
        <p className="text-xs text-aarogen-muted">Checking branch governance directory...</p>
      ) : unavailable ? (
        <div className="flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{unavailable}</span>
        </div>
      ) : branches.length === 0 ? (
        <EmptyState
          title="No branches found"
          description={
            mode === "assigned"
              ? "No active branch assignments were returned for this account."
              : "No branches registered in this laboratory."
          }
        />
      ) : (
        <ul className="divide-y divide-aarogen-border text-xs">
          {branches.map((b) => (
            <li key={b.branch_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
              <div className="flex items-center gap-2">
                <Building2 className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
                <div>
                  <p className="font-semibold text-aarogen-navy">
                    {b.display_name} ({b.code})
                  </p>
                  <p className="text-aarogen-muted">
                    Rev {b.revision} · {b.site_verified ? "Site Verified" : "Site Unverified"}
                  </p>
                </div>
              </div>
              <StatusBadge tone={b.status === "ACTIVE" ? "success" : "neutral"}>
                {b.status}
              </StatusBadge>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
