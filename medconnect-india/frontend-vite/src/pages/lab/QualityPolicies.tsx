import { useEffect, useState } from "react";
import { ShieldAlert } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { apiFetch } from "@/lib/api/client";
import { message, send } from "@/lib/api/appointments";

interface PolicySpec {
  sop: string;
  version: string;
  levels?: string[];
  frequency_minutes?: number;
  validity_minutes?: number;
  acceptance?: string;
  z_min?: number | null;
  z_max?: number | null;
  warning?: string;
  failure?: string;
  effective?: string;
  review?: string;
}

interface PolicyRow {
  id: string;
  site: string | null;
  serial: string | null;
  code: string | null;
  stage: string;
  spec: PolicySpec;
  author: string;
  approver: string | null;
  activated: string | null;
}

interface BindingRow {
  lab: string;
  site: string;
  serial: string;
}

interface DecisionRow {
  id: string;
  site: string;
  result: string;
  policy: string | null;
  report: string | null;
  at: string;
  outcome: string;
}

export function QualityPolicies({ lab }: { lab: string }) {
  return <QualityWorkspace key={lab} lab={lab} />;
}

function QualityWorkspace({ lab }: { lab: string }) {
  const [scope, setScope] = useState("");
  const [rows, setRows] = useState<PolicyRow[]>([]);
  const [bindings, setBindings] = useState<BindingRow[] | null>(null);
  const [decisions, setDecisions] = useState<DecisionRow[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const qBase = `/lab-booking/labs/${lab}/quality`;
  const base = `${qBase}/policies`;

  function refresh() {
    setRows([]);
    setLoading(true);
    setError("");
    setRevision(value => value + 1);
  }

  useEffect(() => {
    const controller = new AbortController();
    const options = { signal:controller.signal, cache:"no-store" as const };
    const query = scope ? `?site=${encodeURIComponent(scope)}` : "";
    void Promise.allSettled([
        apiFetch<PolicyRow[]>(base + query, options),
        apiFetch<BindingRow[]>(`${qBase}/analyzer-bindings${query}`, options),
        apiFetch<DecisionRow[]>(`${qBase}/decisions${query}`, options),
    ]).then(([polRes,bindRes,decRes]) => {
      if (controller.signal.aborted) return;
      if (polRes.status === "fulfilled" && Array.isArray(polRes.value)) {
        setRows(polRes.value);
      } else {
        setRows([]);
        setError(polRes.status === "rejected" ? message(polRes.reason) : "Policies unavailable.");
      }
      setBindings(bindRes.status === "fulfilled" && Array.isArray(bindRes.value) ? bindRes.value : null);
      setDecisions(decRes.status === "fulfilled" && Array.isArray(decRes.value) ? decRes.value : null);
      setLoading(false);
    });
    return () => controller.abort();
  }, [base, qBase, scope, revision]);

  async function save(path: string, body: unknown) {
    setBusy(true);
    setError("");
    try {
      await send(path, body);
      refresh();
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-950">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div>
          <strong>Configurable QC Policy Management (Sandbox / Pre-SOP Boundary):</strong> No
          default clinical QC thresholds, control levels, or validity windows are pre-populated.
          Synthetic values are for <strong>TEST ONLY</strong> verification. Production activation
          remains blocked until laboratory-approved SOPs are configured and independently reviewed.
        </div>
      </div>

      <Card title="Quality policies" subtitle="Laboratory, branch, analyzer, and test-level QC SOP governance">
        <label className="block text-xs font-medium text-aarogen-navy">
          Branch UUID (empty for lab scope)
          <input
            className="mt-1 block w-full rounded border border-aarogen-border p-2 text-xs"
            value={scope}
            disabled={busy}
            onChange={(e) => { setScope(e.target.value); refresh(); }}
            placeholder="Optional branch UUID"
          />
        </label>

        <form
          className="grid gap-3 py-4 text-xs md:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const val = (key: string) => String(f.get(key) ?? "").trim();
            void save(base, {
              site: scope || null,
              serial: val("serial") || null,
              code: val("code") || null,
              sop: val("sop"),
              version: val("version"),
              levels: val("levels")
                .split(",")
                .map((x) => x.trim())
                .filter(Boolean),
              frequency_minutes: Number(val("frequency")),
              validity_minutes: Number(val("validity")),
              effective: new Date(val("effective")).toISOString(),
              review: new Date(val("review")).toISOString(),
              acceptance: val("acceptance"),
              z_min: val("z_min") ? Number(val("z_min")) : null,
              z_max: val("z_max") ? Number(val("z_max")) : null,
              warning: val("warning"),
              failure: val("failure"),
            });
          }}
        >
          {(
            [
              ["sop", "SOP document reference"],
              ["version", "SOP version"],
              ["serial", "Analyzer serial (requires branch)"],
              ["code", "Test code (optional)"],
              ["levels", "Required control levels (comma separated)"],
              ["frequency", "QC frequency (minutes)", "number"],
              ["validity", "QC validity window (minutes)", "number"],
              ["effective", "Effective date & time", "datetime-local"],
              ["review", "Review date & time", "datetime-local"],
            ] as const
          ).map(([name, label, ...type]) => (
            <label key={name} className="block font-medium text-aarogen-navy">
              {label}
              <input
                className="mt-1 block w-full rounded border border-aarogen-border p-2"
                name={name}
                type={type[0] ?? "text"}
                required={!["serial", "code"].includes(name)}
              />
            </label>
          ))}
          <label className="block font-medium text-aarogen-navy">
            Approved lower Z limit (interval criterion)
            <input className="mt-1 block w-full rounded border border-aarogen-border p-2" type="number" step="any" name="z_min" />
          </label>
          <label className="block font-medium text-aarogen-navy">
            Approved upper Z limit (interval criterion)
            <input className="mt-1 block w-full rounded border border-aarogen-border p-2" type="number" step="any" name="z_max" />
          </label>
          {Object.entries({
            acceptance: ["IN_CONTROL", "IN_CONTROL_AND_APPROVED_INTERVAL"],
            warning: ["HOLD", "ACCEPT_WITH_AUDIT"],
            failure: ["HOLD", "REPEAT_CONTROLS"],
          }).map(([key, options]) => (
            <label key={key} className="block font-medium capitalize text-aarogen-navy">
              {key === "acceptance" ? "Approved acceptance criteria" : `${key} disposition`}
              <select
                className="mt-1 block w-full rounded border border-aarogen-border p-2"
                name={key}
                required
                defaultValue=""
              >
                <option disabled value="">
                  Select disposition
                </option>
                {options.map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>
            </label>
          ))}
          <div className="md:col-span-2">
            <Button type="submit" disabled={busy}>
              Save draft
            </Button>
          </div>
        </form>

        {error && (
          <p role="alert" className="mb-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </p>
        )}

        <div className="divide-y divide-aarogen-border text-xs">
          {rows.map((r) => (
            <div key={r.id} className="space-y-2 py-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <strong className="text-aarogen-navy">
                    {r.spec.sop} · {r.spec.version}
                  </strong>{" "}
                  <span className="text-aarogen-muted">
                    ({r.code || "All Tests"} · {r.serial || "All Analyzers"} · {r.site ? `Branch ${r.site.slice(0, 8)}` : "Lab-wide"})
                  </span>
                </div>
                <StatusBadge
                  tone={
                    r.stage === "ACTIVE"
                      ? "success"
                      : r.stage === "REVOKED"
                        ? "danger"
                        : "neutral"
                  }
                >
                  {r.stage}
                </StatusBadge>
              </div>
              <p className="text-aarogen-muted">
                Levels: {(r.spec.levels ?? []).join(", ") || "—"} · Freq: {r.spec.frequency_minutes ?? "—"}m ·
                Valid: {r.spec.validity_minutes ?? "—"}m · Warning: {r.spec.warning ?? "—"} · Failure:{" "}
                {r.spec.failure ?? "—"}
              </p>
              {r.approver && <p className="text-aarogen-muted">Approval authority: {r.approver}</p>}
              <div className="flex flex-wrap gap-2">
                {(
                  {
                    DRAFT: ["PENDING_APPROVAL"],
                    PENDING_APPROVAL: ["APPROVED", "REVOKED"],
                    APPROVED: ["ACTIVE", "REVOKED"],
                    ACTIVE: ["REVOKED"],
                  } as Record<string, string[]>
                )[r.stage]?.map((s) => (
                  <Button key={s} size="sm" disabled={busy} onClick={() => void save(`${base}/${r.id}/${s}`, {})}>
                    {s.replaceAll("_", " ")}
                  </Button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Branch-bound analyzers" subtitle="Enforces branch-specific analyzer provenance">
          {scope && (
            <form
              className="mb-3 flex gap-2 text-xs"
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                const serial = String(f.get("bind_serial") ?? "").trim();
                if (!serial) return;
                void save(`${qBase}/analyzer-bindings`, { site: scope, serial });
              }}
            >
              <input
                name="bind_serial"
                placeholder="Analyzer serial for selected branch"
                className="flex-1 rounded border border-aarogen-border p-2"
                required
              />
              <Button type="submit" size="sm" disabled={busy}>
                Bind analyzer
              </Button>
            </form>
          )}
          {loading ? <p role="status">Loading bindings…</p> : !bindings ? (
            <p role="status">Analyzer bindings unavailable. Check branch scope and permissions.</p>
          ) : bindings.length === 0 ? (
            <p className="text-xs text-aarogen-muted">No branch analyzer bindings visible for current scope.</p>
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {bindings.map((b) => (
                <li key={`${b.site}-${b.serial}`} className="flex justify-between py-2">
                  <span className="font-mono font-semibold">{b.serial}</span>
                  <span className="text-aarogen-muted">Branch {b.site.slice(0, 8)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="QC evaluation & release decisions" subtitle="Linked policy version and evaluation outcome">
          {loading ? <p role="status">Loading QC decisions…</p> : !decisions ? (
            <p role="status">QC decisions unavailable. Check branch scope and approval authority.</p>
          ) : decisions.length === 0 ? (
            <p className="text-xs text-aarogen-muted">No QC evaluation decisions recorded for current scope.</p>
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {decisions.slice(0, 8).map((d) => (
                <li key={d.id} className="flex items-center justify-between gap-2 py-2">
                  <div>
                    <p className="font-semibold text-aarogen-navy">{d.outcome}</p>
                    <p className="text-aarogen-muted">
                      Policy {d.policy ? d.policy.slice(0, 8) : "None"} · Report{" "}
                      {d.report ? d.report.slice(0, 8) : "Pre-release"}
                    </p>
                  </div>
                  <StatusBadge tone={d.outcome === "ACCEPTED" ? "success" : "warning"}>
                    {d.outcome === "ACCEPTED" ? "ACCEPTED" : "BLOCKED"}
                  </StatusBadge>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
