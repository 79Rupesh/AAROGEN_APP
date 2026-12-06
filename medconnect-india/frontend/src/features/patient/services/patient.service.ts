import { apiFetch, endpoints } from "@/lib/api";
import type {
  ConsentAuditItem,
  ConsentCreatePayload,
  EncryptedReportBundle,
  LaboratorySummary,
  PatientCardData,
  PatientConsentItem,
  PatientReportItem,
} from "../types/patient.types";

async function parseErrorDetail(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  return fallback;
}

export const patientService = {
  async getCard(): Promise<PatientCardData> {
    const res = await apiFetch(endpoints.patients.card);
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to load AAROGEN Digital Health Card."));
    }
    return res.json();
  },

  async getReports(): Promise<PatientReportItem[]> {
    const res = await apiFetch(endpoints.patients.reports);
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to load medical reports."));
    }
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async getEncryptedReport(reportId: string): Promise<EncryptedReportBundle> {
    const res = await apiFetch(endpoints.patients.encryptedReport(reportId));
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to fetch encrypted report payload."));
    }
    return res.json();
  },

  async registerPublicKey(publicKeyB64: string): Promise<void> {
    const res = await apiFetch(endpoints.patients.publicKey, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ public_key: publicKeyB64 }),
    });
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Failed to register patient X25519 public key."));
    }
  },

  async generateDemoReport(publicKeyB64?: string, testTitle = "Complete Blood Count (CBC) with Differential"): Promise<void> {
    const res = await apiFetch(endpoints.patients.demoGenerateReport, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        patient_x25519_public_b64: publicKeyB64,
        test_title: testTitle,
      }),
    });
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Failed to generate demo report."));
    }
  },

  async getConsents(): Promise<PatientConsentItem[]> {
    const res = await apiFetch(endpoints.consent.me);
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to load consent grants."));
    }
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async getConsentHistory(): Promise<ConsentAuditItem[]> {
    const res = await apiFetch(endpoints.consent.history);
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to load consent audit history."));
    }
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async createConsent(payload: ConsentCreatePayload): Promise<Record<string, unknown>> {
    const res = await apiFetch(endpoints.consent.create, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Failed to create consent grant."));
    }
    return res.json();
  },

  async getLaboratories(): Promise<LaboratorySummary[]> {
    const res = await apiFetch("/patients/sharing-laboratories");
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to load verified laboratories."));
    }
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async requestPasswordReset(email: string): Promise<{ message?: string }> {
    const res = await apiFetch(endpoints.auth.passwordResetRequest, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to initiate password reset."));
    }
    return res.json();
  },

  async confirmPasswordReset(token: string, newPassword: string): Promise<{ message?: string }> {
    const res = await apiFetch(endpoints.auth.passwordResetConfirm, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, new_password: newPassword }),
    });
    if (!res.ok) {
      throw new Error(await parseErrorDetail(res, "Unable to confirm password reset."));
    }
    return res.json();
  },
};
