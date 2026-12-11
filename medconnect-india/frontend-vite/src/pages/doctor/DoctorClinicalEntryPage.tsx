import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  DoctorAuthorizedPatient,
  DoctorClinicalEntryItem,
} from "@/lib/api/types";

export type ClinicalMode = "consultations" | "notes" | "prescriptions";

interface MedicineDraft {
  name: string;
  strength: string;
  dosage: string;
  frequency: string;
  duration: string;
  instructions: string;
}

const EMPTY_MED: MedicineDraft = {
  name: "",
  strength: "",
  dosage: "",
  frequency: "",
  duration: "",
  instructions: "",
};

export function DoctorClinicalEntryPage({ mode }: { mode: ClinicalMode }) {
  const [patients, setPatients] = useState<DoctorAuthorizedPatient[]>([]);
  const [entries, setEntries] = useState<DoctorClinicalEntryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [consentId, setConsentId] = useState("");
  const [noteType, setNoteType] = useState<"Clinical note" | "Diagnosis">("Clinical note");

  // Consultation fields
  const [complaint, setComplaint] = useState("");
  const [findings, setFindings] = useState("");

  // Clinical note / Diagnosis fields
  const [assessment, setAssessment] = useState("");
  const [advice, setAdvice] = useState("");
  const [diagnosis, setDiagnosis] = useState("");
  const [dxCode, setDxCode] = useState("");
  const [dxNotes, setDxNotes] = useState("");

  // Prescription fields
  const [medicines, setMedicines] = useState<MedicineDraft[]>([{ ...EMPTY_MED }]);
  const [rxAdvice, setRxAdvice] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState<string | null>(null);
  const [submitErr, setSubmitErr] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [patRes, entRes] = await Promise.allSettled([
        apiFetch<DoctorAuthorizedPatient[]>(endpoints.doctors.patients),
        apiFetch<DoctorClinicalEntryItem[]>(endpoints.doctors.clinicalEntries),
      ]);
      if (patRes.status === "rejected") throw patRes.reason;
      const eligible = (patRes.value ?? []).filter(
        (p) => p.clinical_access && p.scope === "FULL_HISTORY"
      );
      setPatients(eligible);
      if (!consentId && eligible.length > 0) {
        setConsentId(eligible[0].consent_id);
      }
      setEntries(entRes.status === "fulfilled" ? (entRes.value ?? []) : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load clinical care workspace.");
    } finally {
      setLoading(false);
    }
  }, [consentId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const buildPayload = (): Record<string, unknown> | null => {
    if (!consentId) {
      setSubmitErr("Select an authorized patient with FULL_HISTORY + clinical care consent.");
      return null;
    }

    if (mode === "consultations") {
      if (!complaint.trim() || !findings.trim()) {
        setSubmitErr("Chief complaint and clinical findings are required.");
        return null;
      }
      return {
        consent_id: consentId,
        details: {
          kind: "Consultation",
          complaint: complaint.trim(),
          findings: findings.trim(),
        },
      };
    }

    if (mode === "notes") {
      if (noteType === "Clinical note") {
        if (!assessment.trim()) {
          setSubmitErr("Clinical assessment is required.");
          return null;
        }
        return {
          consent_id: consentId,
          details: {
            kind: "Clinical note",
            assessment: assessment.trim(),
            advice: advice.trim(),
          },
        };
      }
      if (!diagnosis.trim()) {
        setSubmitErr("Diagnosis description is required.");
        return null;
      }
      return {
        consent_id: consentId,
        details: {
          kind: "Diagnosis",
          diagnosis: diagnosis.trim(),
          code: dxCode.trim(),
          notes: dxNotes.trim(),
        },
      };
    }

    const cleanedMeds = medicines.map((m) => ({
      name: m.name.trim(),
      strength: m.strength.trim(),
      dosage: m.dosage.trim(),
      frequency: m.frequency.trim(),
      duration: m.duration.trim(),
      instructions: m.instructions.trim(),
    }));
    const invalidMed = cleanedMeds.some(
      (m) => !m.name || !m.dosage || !m.frequency || !m.duration
    );
    if (cleanedMeds.length === 0 || invalidMed) {
      setSubmitErr("Every medicine requires name, dosage, frequency, and duration.");
      return null;
    }
    return {
      consent_id: consentId,
      details: {
        kind: "Prescription",
        medicines: cleanedMeds,
        advice: rxAdvice.trim(),
      },
    };
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitErr(null);
    setSubmitMsg(null);

    const payload = buildPayload();
    if (!payload) return;

    setSubmitting(true);
    try {
      const res = await apiFetch<{ id: string }>(endpoints.doctors.clinicalEntries, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setSubmitMsg(`Clinical entry recorded (ID: ${res.id}). Append-only record preserved.`);
      setComplaint("");
      setFindings("");
      setAssessment("");
      setAdvice("");
      setDiagnosis("");
      setDxCode("");
      setDxNotes("");
      setMedicines([{ ...EMPTY_MED }]);
      setRxAdvice("");
      await loadData();
    } catch (err) {
      setSubmitErr(err instanceof Error ? err.message : "Failed to save clinical entry.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState message="Loading clinical encounter tools..." />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;

  const titleMap: Record<ClinicalMode, string> = {
    consultations: "Consultations",
    notes: "Clinical Notes & Diagnosis",
    prescriptions: "E-Prescriptions",
  };

  const visibleEntries = entries.filter((item) => {
    if (mode === "consultations") return item.details.kind === "Consultation";
    if (mode === "notes") {
      return item.details.kind === "Clinical note" || item.details.kind === "Diagnosis";
    }
    return item.details.kind === "Prescription";
  });

  return (
    <div className="space-y-6">
      <Card
        title={titleMap[mode]}
        subtitle="Append-only clinical records requiring verified doctor registration and FULL_HISTORY patient consent"
      >
        <div className="mb-4 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          {mode === "prescriptions"
            ? "Prescriptions are encrypted server-side per consent grant. A separate clinician Ed25519 prescription signing endpoint is not exposed by the backend."
            : "Clinical entries are append-only; draft editing and silent overwrites are disabled to preserve medical history."}
        </div>

        {patients.length === 0 ? (
          <EmptyState
            title="No eligible clinical-care patients"
            description="Requires an ACTIVE FULL_HISTORY consent grant with clinical access enabled."
          />
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {submitErr && <ErrorState message={submitErr} />}
            {submitMsg && (
              <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
                {submitMsg}
              </div>
            )}

            <div>
              <label htmlFor="clinical-consent" className="block text-xs font-semibold text-aarogen-navy">
                Authorized Patient (FULL_HISTORY + Clinical Care)
              </label>
              <select
                id="clinical-consent"
                value={consentId}
                onChange={(e) => setConsentId(e.target.value)}
                className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
              >
                {patients.map((p) => (
                  <option key={p.consent_id} value={p.consent_id}>
                    {p.full_name} · {p.permanent_patient_id} ({p.disclosing_lab_name})
                  </option>
                ))}
              </select>
            </div>

            {mode === "consultations" && (
              <>
                <div>
                  <label htmlFor="consult-complaint" className="block text-xs font-semibold text-aarogen-navy">
                    Chief Complaint
                  </label>
                  <textarea
                    id="consult-complaint"
                    rows={2}
                    value={complaint}
                    onChange={(e) => setComplaint(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="consult-findings" className="block text-xs font-semibold text-aarogen-navy">
                    Clinical Observations &amp; Findings
                  </label>
                  <textarea
                    id="consult-findings"
                    rows={3}
                    value={findings}
                    onChange={(e) => setFindings(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                  />
                </div>
              </>
            )}

            {mode === "notes" && (
              <>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant={noteType === "Clinical note" ? "primary" : "outline"}
                    onClick={() => setNoteType("Clinical note")}
                  >
                    Clinical Note
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant={noteType === "Diagnosis" ? "primary" : "outline"}
                    onClick={() => setNoteType("Diagnosis")}
                  >
                    Diagnosis
                  </Button>
                </div>

                {noteType === "Clinical note" ? (
                  <>
                    <div>
                      <label htmlFor="note-assessment" className="block text-xs font-semibold text-aarogen-navy">
                        Assessment
                      </label>
                      <textarea
                        id="note-assessment"
                        rows={3}
                        value={assessment}
                        onChange={(e) => setAssessment(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label htmlFor="note-advice" className="block text-xs font-semibold text-aarogen-navy">
                        Follow-Up Advice (Optional)
                      </label>
                      <input
                        id="note-advice"
                        type="text"
                        value={advice}
                        onChange={(e) => setAdvice(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                      />
                    </div>
                  </>
                ) : (
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="sm:col-span-2">
                      <label htmlFor="dx-name" className="block text-xs font-semibold text-aarogen-navy">
                        Diagnosis
                      </label>
                      <input
                        id="dx-name"
                        type="text"
                        value={diagnosis}
                        onChange={(e) => setDiagnosis(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label htmlFor="dx-code" className="block text-xs font-semibold text-aarogen-navy">
                        Code (Clinician-Entered, Optional)
                      </label>
                      <input
                        id="dx-code"
                        type="text"
                        value={dxCode}
                        onChange={(e) => setDxCode(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label htmlFor="dx-notes" className="block text-xs font-semibold text-aarogen-navy">
                        Diagnosis Notes (Optional)
                      </label>
                      <input
                        id="dx-notes"
                        type="text"
                        value={dxNotes}
                        onChange={(e) => setDxNotes(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                      />
                    </div>
                  </div>
                )}
              </>
            )}

            {mode === "prescriptions" && (
              <div className="space-y-3">
                {medicines.map((med, idx) => (
                  <div
                    key={idx}
                    className="grid gap-3 rounded-xl border border-aarogen-border bg-aarogen-surface-muted p-3 sm:grid-cols-3"
                  >
                    <input
                      aria-label={`Medicine ${idx + 1} Name`}
                      placeholder="Medicine name *"
                      value={med.name}
                      onChange={(e) =>
                        setMedicines((prev) =>
                          prev.map((m, i) => (i === idx ? { ...m, name: e.target.value } : m))
                        )
                      }
                      className="rounded-lg border border-aarogen-border bg-white px-3 py-1.5 text-xs"
                    />
                    <input
                      aria-label={`Medicine ${idx + 1} Strength`}
                      placeholder="Strength (e.g., 500 mg)"
                      value={med.strength}
                      onChange={(e) =>
                        setMedicines((prev) =>
                          prev.map((m, i) => (i === idx ? { ...m, strength: e.target.value } : m))
                        )
                      }
                      className="rounded-lg border border-aarogen-border bg-white px-3 py-1.5 text-xs"
                    />
                    <input
                      aria-label={`Medicine ${idx + 1} Dosage`}
                      placeholder="Dosage (e.g., 1 tablet) *"
                      value={med.dosage}
                      onChange={(e) =>
                        setMedicines((prev) =>
                          prev.map((m, i) => (i === idx ? { ...m, dosage: e.target.value } : m))
                        )
                      }
                      className="rounded-lg border border-aarogen-border bg-white px-3 py-1.5 text-xs"
                    />
                    <input
                      aria-label={`Medicine ${idx + 1} Frequency`}
                      placeholder="Frequency (e.g., Twice daily) *"
                      value={med.frequency}
                      onChange={(e) =>
                        setMedicines((prev) =>
                          prev.map((m, i) => (i === idx ? { ...m, frequency: e.target.value } : m))
                        )
                      }
                      className="rounded-lg border border-aarogen-border bg-white px-3 py-1.5 text-xs"
                    />
                    <input
                      aria-label={`Medicine ${idx + 1} Duration`}
                      placeholder="Duration (e.g., 5 days) *"
                      value={med.duration}
                      onChange={(e) =>
                        setMedicines((prev) =>
                          prev.map((m, i) => (i === idx ? { ...m, duration: e.target.value } : m))
                        )
                      }
                      className="rounded-lg border border-aarogen-border bg-white px-3 py-1.5 text-xs"
                    />
                    <div className="flex gap-2">
                      <input
                        aria-label={`Medicine ${idx + 1} Instructions`}
                        placeholder="Instructions"
                        value={med.instructions}
                        onChange={(e) =>
                          setMedicines((prev) =>
                            prev.map((m, i) =>
                              i === idx ? { ...m, instructions: e.target.value } : m
                            )
                          )
                        }
                        className="flex-1 rounded-lg border border-aarogen-border bg-white px-3 py-1.5 text-xs"
                      />
                      {medicines.length > 1 && (
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          aria-label={`Remove medicine ${idx + 1}`}
                          onClick={() =>
                            setMedicines((prev) => prev.filter((_, i) => i !== idx))
                          }
                        >
                          <Trash2 className="h-4 w-4 text-red-600" />
                        </Button>
                      )}
                    </div>
                  </div>
                ))}

                <div className="flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setMedicines((prev) => [...prev, { ...EMPTY_MED }])}
                  >
                    <Plus className="h-4 w-4" aria-hidden="true" />
                    <span>Add Medicine</span>
                  </Button>
                </div>

                <div>
                  <label htmlFor="rx-advice" className="block text-xs font-semibold text-aarogen-navy">
                    Prescription Advice (Optional)
                  </label>
                  <input
                    id="rx-advice"
                    type="text"
                    value={rxAdvice}
                    onChange={(e) => setRxAdvice(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                  />
                </div>
              </div>
            )}

            <Button type="submit" isLoading={submitting}>
              Save {titleMap[mode]} Entry
            </Button>
          </form>
        )}
      </Card>

      <Card title={`Recorded ${titleMap[mode]} History`}>
        {visibleEntries.length === 0 ? (
          <EmptyState
            title="No recorded entries"
            description="Saved entries appear here immediately in chronological order."
          />
        ) : (
          <ul className="divide-y divide-aarogen-border text-xs">
            {visibleEntries.map((item) => (
              <li key={item.id} className="space-y-1 py-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-aarogen-navy">
                    {item.patient} · <StatusBadge tone="info">{item.details.kind}</StatusBadge>
                  </span>
                  <span className="text-aarogen-muted">
                    {new Date(item.created_at).toLocaleString()}
                  </span>
                </div>
                {item.details.complaint && <p><strong>Complaint:</strong> {item.details.complaint}</p>}
                {item.details.findings && <p><strong>Findings:</strong> {item.details.findings}</p>}
                {item.details.assessment && <p><strong>Assessment:</strong> {item.details.assessment}</p>}
                {item.details.diagnosis && (
                  <p>
                    <strong>Diagnosis:</strong> {item.details.diagnosis}
                    {item.details.code ? ` (${item.details.code})` : ""}
                  </p>
                )}
                {item.details.medicines && (
                  <p>
                    <strong>Medicines:</strong>{" "}
                    {item.details.medicines
                      .map((m) => `${m.name}${m.strength ? ` ${m.strength}` : ""} · ${m.dosage} · ${m.frequency} (${m.duration})`)
                      .join("; ")}
                  </p>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
