import { useCallback, useEffect, useMemo, useState } from "react";
import { Search } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { MedicalTimeline } from "@/components/phr/MedicalTimeline";
import { apiFetch, phrSandboxEnabled } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  ClinicalEntry,
  MedicalTimelineItem,
  PatientReportSummary,
  TimelineCategory,
} from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";

const PAGE_SIZE = 6;

interface TimelineEnvelope {
  patient_id: string;
  items: Array<{
    record_id: string;
    date: string;
    category: TimelineCategory;
    title: string;
    verification_status?: MedicalTimelineItem["verification_status"];
  }>;
}

async function loadPhr(subject: string): Promise<MedicalTimelineItem[]> {
  const reply = await apiFetch<TimelineEnvelope | MedicalTimelineItem[]>(
    endpoints.phrSandboxPlanned.timeline(encodeURIComponent(subject))
  );
  if (Array.isArray(reply)) return reply;
  if (reply.patient_id !== subject || !Array.isArray(reply.items)) {
    throw new Error("Unable to confirm the timeline subject.");
  }
  return reply.items.map(item => ({
    id: item.record_id,
    recorded_at: item.date,
    source_type: "PHR",
    source_name: "Personal health record",
    category: item.category,
    title: item.title,
    verification_status: item.verification_status ?? "PENDING",
  }));
}

const CATEGORY_OPTIONS: Array<{ value: TimelineCategory; label: string }> = [
  { value: "ALL", label: "All Categories" },
  { value: "LAB_REPORT", label: "Laboratory Reports" },
  { value: "CONSULTATION", label: "Doctor Consultations" },
  { value: "PRESCRIPTION", label: "Prescriptions" },
  { value: "DIAGNOSIS", label: "Diagnoses" },
  { value: "HOSPITAL_DOCUMENT", label: "Hospital Documents" },
  { value: "IMAGING", label: "Imaging Reports" },
  { value: "VACCINATION", label: "Vaccination Records" },
  { value: "PATIENT_UPLOAD", label: "Patient Uploads" },
];

export function PatientTimelinePage() {
  const { user } = useAuth();
  const [items, setItems] = useState<MedicalTimelineItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sandboxNotice, setSandboxNotice] = useState(false);

  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<TimelineCategory>("ALL");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);

  const loadTimeline = useCallback(async () => {
    setLoading(true);
    setError(null);
    setSandboxNotice(false);

    try {
      const [phrRes, reportsRes, historyRes] = await Promise.allSettled([
        phrSandboxEnabled && user?.global_patient_id
          ? loadPhr(user.global_patient_id)
          : Promise.resolve(null),
        apiFetch<PatientReportSummary[]>(endpoints.patients.reports),
        apiFetch<ClinicalEntry[]>(endpoints.patients.medicalHistory),
      ]);

      const merged: MedicalTimelineItem[] = [];

      if (phrRes.status === "fulfilled" && Array.isArray(phrRes.value)) {
        merged.push(...phrRes.value);
      }
      if (phrRes.status === "rejected" || !phrRes.value ||
          reportsRes.status === "rejected" || historyRes.status === "rejected") {
        setSandboxNotice(true);
      }

      if (reportsRes.status === "fulfilled" && Array.isArray(reportsRes.value)) {
        for (const r of reportsRes.value) {
          const rid = r.report_id || r.id || "";
          if (rid && !merged.some((m) => m.id === rid)) {
            merged.push({
              id: rid,
              source_type: "LAB",
              category: "LAB_REPORT",
              source_name: r.laboratory_name || "Diagnostic Laboratory",
              title: r.test_title || r.title || r.test_name || `Lab Report #${rid.slice(0, 8)}`,
              summary: r.lifecycle ? `V${r.version} · ${r.lifecycle}` : r.status,
              recorded_at: r.reported_at || r.signed_at || r.created_at || "",
              verification_status: r.verification_status ?? "PENDING",
            });
          }
        }
      }

      if (historyRes.status === "fulfilled" && Array.isArray(historyRes.value)) {
        for (const c of historyRes.value) {
          if (!merged.some((m) => m.id === c.id)) {
            const meds = c.details?.medications || c.medications;
            merged.push({
              id: c.id,
              source_type: "DOCTOR",
              category: meds?.length ? "PRESCRIPTION" : "CONSULTATION",
              source_name: c.doctor || c.doctor_name || c.provider_name || "Clinician",
              title:
                c.details?.diagnosis ||
                c.diagnosis ||
                c.details?.kind ||
                c.entry_type ||
                "Clinical Consultation",
              summary: c.details?.notes || c.details?.clinical_notes || c.clinical_notes || undefined,
              recorded_at: c.created_at,
              verification_status: c.verification_status ?? "PENDING",
            });
          }
        }
      }

      if (!merged.length && (reportsRes.status === "rejected" || historyRes.status === "rejected" ||
          phrRes.status === "rejected")) {
        setError("Could not load the complete medical timeline. Please retry.");
      }
      const sortTime = (item: MedicalTimelineItem) => Date.parse(item.recorded_at) || 0;
      merged.sort((a, b) => sortTime(b) - sortTime(a));
      setItems(merged);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load medical timeline.");
    } finally {
      setLoading(false);
    }
  }, [user?.global_patient_id]);

  useEffect(() => {
    void loadTimeline();
  }, [loadTimeline]);

  const filtered = useMemo(() => {
    return items.filter((item) => {
      if (category !== "ALL" && item.category !== category) {
        if (!(category === "PATIENT_UPLOAD" && item.source_type === "PATIENT_UPLOAD")) {
          return false;
        }
      }
      if (query.trim()) {
        const q = query.toLowerCase();
        const hay = `${item.title} ${item.source_name} ${item.summary || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      const ts = new Date(item.recorded_at).getTime();
      if ((dateFrom || dateTo) && !Number.isFinite(ts)) return false;
      if (dateFrom && ts < new Date(dateFrom).getTime()) return false;
      if (dateTo && ts > new Date(`${dateTo}T23:59:59`).getTime()) return false;
      return true;
    });
  }, [items, category, query, dateFrom, dateTo]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageItems = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  if (loading) return <LoadingState message="Loading longitudinal medical timeline..." />;
  if (error) return <ErrorState message={error} onRetry={loadTimeline} />;

  return (
    <Card
      title="Longitudinal Medical Timeline"
      subtitle="Chronological history across laboratories, doctors, hospitals, imaging, and patient uploads"
    >
      {sandboxNotice && (
        <div className="mb-4 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          Some sources are unavailable. This timeline may be incomplete.
        </div>
      )}

      <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-aarogen-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder="Search title or provider..."
            aria-label="Search medical timeline"
            className="w-full rounded-lg border border-aarogen-border py-2 pl-9 pr-3 text-xs"
          />
        </div>

        <select
          aria-label="Filter by category"
          value={category}
          onChange={(e) => {
            setCategory(e.target.value as TimelineCategory);
            setPage(1);
          }}
          className="rounded-lg border border-aarogen-border bg-white px-3 py-2 text-xs"
        >
          {CATEGORY_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>

        <input
          type="date"
          aria-label="From date"
          value={dateFrom}
          onChange={(e) => {
            setDateFrom(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-aarogen-border px-3 py-2 text-xs"
        />

        <input
          type="date"
          aria-label="To date"
          value={dateTo}
          onChange={(e) => {
            setDateTo(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-aarogen-border px-3 py-2 text-xs"
        />
      </div>

      <MedicalTimeline items={pageItems} />

      {filtered.length > PAGE_SIZE && (
        <div className="mt-5 flex items-center justify-between border-t border-aarogen-border pt-4 text-xs">
          <span className="text-aarogen-muted">
            Page {safePage} of {totalPages} ({filtered.length} records)
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
