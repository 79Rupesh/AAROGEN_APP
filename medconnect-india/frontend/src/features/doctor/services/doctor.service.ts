import { apiFetch, endpoints } from "@/lib/api";
import type {
  DoctorAuthorizedPatientItem,
  DoctorConsentRequestItem,
  DoctorLabOption,
  DoctorNotificationItem,
  DoctorOverview,
  DoctorSharedReportItem,
  LabCatalogTestItem,
} from "../types/doctor.types";

async function parseError(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // ignore non-json
  }
  return fallback;
}

export const doctorService = {
  async getOverview(): Promise<DoctorOverview> {
    const res = await apiFetch(endpoints.doctors.overview);
    if (!res.ok) throw new Error(await parseError(res, "Unable to load Doctor Portal overview."));
    return res.json();
  },

  async enrollProfile(payload: {
    nmc_number: string;
    specialization: string;
    clinic_name: string;
  }): Promise<{ verification_notice: string }> {
    const res = await apiFetch(endpoints.doctors.profileEnroll, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to update doctor profile.");
    return data;
  },

  async createKeyChallenge(publicKeyB64: string): Promise<{
    challenge_id: string;
    server_ephemeral_public_key_b64: string;
    challenge_nonce_b64: string;
  }> {
    const res = await apiFetch(endpoints.doctors.keyChallenge, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ public_key_b64: publicKeyB64 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to initiate key Proof-of-Possession challenge.");
    return data;
  },

  async enrollEncryptionKey(payload: {
    public_key_b64: string;
    challenge_id: string;
    pop_mac_b64: string;
  }): Promise<{ key_version: number; key_fingerprint: string }> {
    const res = await apiFetch(endpoints.doctors.keyEnroll, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Doctor encryption key enrollment failed.");
    return data;
  },

  async revokeEncryptionKey(): Promise<{ message: string }> {
    const res = await apiFetch(endpoints.doctors.keyRevoke, { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to revoke encryption key.");
    return data;
  },

  async getLaboratories(): Promise<DoctorLabOption[]> {
    const res = await apiFetch(endpoints.doctors.laboratories);
    if (!res.ok) throw new Error(await parseError(res, "Unable to load doctor workspace data."));
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async getLabCatalog(laboratoryId: string): Promise<LabCatalogTestItem[]> {
    const res = await apiFetch(endpoints.laboratories.catalog(laboratoryId));
    if (!res.ok) throw new Error(await parseError(res, "Unable to load doctor workspace data."));
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async getConsentRequests(): Promise<DoctorConsentRequestItem[]> {
    const res = await apiFetch(endpoints.doctors.consentRequests);
    if (!res.ok) throw new Error(await parseError(res, "Unable to load doctor workspace data."));
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async createConsentRequest(payload: {
    permanent_patient_id: string;
    disclosing_laboratory_id: string;
    scope: "FULL_HISTORY" | "SINGLE_ORDER";
    order_id?: string;
    purpose: string;
    duration_hours: number;
  }): Promise<Record<string, unknown>> {
    const res = await apiFetch(endpoints.doctors.consentRequests, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Consent request failed.");
    return data;
  },

  async getAuthorizedPatients(): Promise<DoctorAuthorizedPatientItem[]> {
    const res = await apiFetch(endpoints.doctors.patients);
    if (!res.ok) throw new Error(await parseError(res, "Unable to load doctor workspace data."));
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async getSharedReports(): Promise<DoctorSharedReportItem[]> {
    const res = await apiFetch(endpoints.doctors.reports);
    if (!res.ok) throw new Error(await parseError(res, "Unable to load doctor workspace data."));
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async getEncryptedReport(reportId: string): Promise<Record<string, unknown>> {
    const res = await apiFetch(endpoints.doctors.encryptedReport(reportId));
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Access denied or report unavailable.");
    return data;
  },

  async getNotifications(): Promise<DoctorNotificationItem[]> {
    const res = await apiFetch(endpoints.doctors.notifications);
    if (!res.ok) throw new Error(await parseError(res, "Unable to load doctor workspace data."));
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async requestPasswordReset(email: string): Promise<{ message?: string }> {
    const res = await apiFetch(endpoints.auth.passwordResetRequest, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Unable to initiate password reset.");
    return data;
  },
};
