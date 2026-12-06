import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { endpoints } from "@/lib/api/endpoints";
import type {
  LabCatalogRow,
  LabMemberRow,
  LabPatientRow,
  LabQcLotRow,
  LabReagentRow,
  LabResourceRow,
} from "../types/laboratory.types";

export interface LaboratoryMetrics {
  patientsCount: number | null;
  catalogCount: number | null;
  reagentsCount: number | null;
  resourcesCount: number | null;
  qcLotsCount: number | null;
}

async function count(response: Response): Promise<number | null> {
  if (!response.ok) return null;
  const data: unknown = await response.json();
  return Array.isArray(data) ? data.length : null;
}

async function parseError(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string" && data.detail.trim()) return data.detail;
  } catch {
    // ignore
  }
  return fallback;
}

/** Loads only live tenant-scoped counts; unavailable APIs remain null, never mocked. */
export async function getLaboratoryMetrics(laboratoryId: string): Promise<LaboratoryMetrics> {
  const [patients, catalog, reagents, resources, qcLots] = await Promise.all([
    apiFetch(endpoints.laboratories.patients(laboratoryId)),
    apiFetch(endpoints.laboratories.catalog(laboratoryId)),
    apiFetch(endpoints.laboratories.reagents(laboratoryId)),
    apiFetch(endpoints.laboratories.resources(laboratoryId)),
    apiFetch(endpoints.laboratories.qcLots(laboratoryId)),
  ]);

  const [patientsCount, catalogCount, reagentsCount, resourcesCount, qcLotsCount] = await Promise.all([
    count(patients),
    count(catalog),
    count(reagents),
    count(resources),
    count(qcLots),
  ]);
  return { patientsCount, catalogCount, reagentsCount, resourcesCount, qcLotsCount };
}

export const laboratoryService = {
  async getPatients(labId: string): Promise<LabPatientRow[]> {
    const res = await apiFetch(endpoints.laboratories.patients(labId));
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
    const d = await res.json();
    return Array.isArray(d) ? d : [];
  },

  async registerPatient(
    labId: string,
    payload: { dob?: string; birth_year?: number; full_name: string; phone_number: string; permanent_patient_id?: string; blood_group?: string; gender: string }
  ): Promise<{ lab_mrn?: string; permanent_patient_id?: string }> {
    const res = await apiFetch(endpoints.laboratories.patients(labId), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "Patient registration failed.");
    return d;
  },

  async lookupPatient(phone: string): Promise<Record<string, unknown>> {
    const res = await apiFetch(endpoints.laboratories.patientLookup, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone_number: phone }),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "Patient lookup failed.");
    return d;
  },

  async getCatalog(labId: string): Promise<LabCatalogRow[]> {
    const res = await apiFetch(endpoints.laboratories.catalog(labId));
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
    const d = await res.json();
    return Array.isArray(d) ? d : [];
  },

  async addCatalogTest(
    labId: string,
    payload: { reference_ranges?: Record<string, unknown>; code: string; name: string; department: string; specimen_type: string; price: number }
  ): Promise<LabCatalogRow> {
    const res = await apiFetch(endpoints.laboratories.catalog(labId), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "Failed to add test to catalog.");
    return d;
  },

  async createOrder(
    labId: string,
    payload: { lab_patient_record_id: string; test_codes: string[] }
  ): Promise<{ id: string; order_number: string; samples: { barcode: string }[] }> {
    const res = await apiFetch(endpoints.laboratories.orders(labId), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "Order creation failed.");
    return d;
  },

  async collectSample(labId: string, barcode: string): Promise<{ message?: string; status?: string }> {
    const res = await apiFetch(endpoints.laboratories.collectSample(labId, barcode.trim()), {
      method: "POST",
    });
    const d = await res.json();
    if (!res.ok) throw new Error(d.detail || "Sample collection recording failed.");
    return d;
  },

  async ingestResult(
    labId: string,
    payload: { barcode: string; parameter_code: string; parameter_name: string; raw_value: string; remark?: string; numeric_value?: number; unit?: string }
  ): Promise<Record<string, unknown>> {
    const res = await apiFetch(endpoints.laboratories.ingestResult(labId), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await res.json();
    if (!res.ok) throw new Error(typeof d.detail === "string" ? d.detail : "Check the sample and parameter values.");
    return d;
  },

  async receiveSample(labId: string, barcode: string) {
    const res = await apiFetch(`/laboratories/${labId}/samples/${encodeURIComponent(barcode.trim())}/receive`, { method: "POST" });
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
  },

  async reviewResult(labId: string, resultId: string) {
    const res = await apiFetch(endpoints.laboratories.reviewResult(labId), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ result_ids: [resultId] }),
    });
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
  },

  async verifyResult(labId: string, resultId: string) {
    const res = await apiFetch(endpoints.laboratories.verifyResult(labId), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ result_ids: [resultId] }),
    });
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
  },

  async getReagents(labId: string): Promise<LabReagentRow[]> {
    const res = await apiFetch(endpoints.laboratories.reagents(labId));
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
    const d = await res.json();
    return Array.isArray(d) ? d : [];
  },

  async getResources(labId: string): Promise<LabResourceRow[]> {
    const res = await apiFetch(endpoints.laboratories.resources(labId));
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
    const d = await res.json();
    return Array.isArray(d) ? d : [];
  },

  async getQcLots(labId: string): Promise<LabQcLotRow[]> {
    const res = await apiFetch(endpoints.laboratories.qcLots(labId));
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
    const d = await res.json();
    return Array.isArray(d) ? d : [];
  },

  async addMember(labId: string, email: string, role: string) {
    const res = await apiFetch(endpoints.laboratories.members(labId), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, role }),
    });
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
  },

  async getMembers(labId: string): Promise<LabMemberRow[]> {
    const res = await apiFetch(endpoints.laboratories.members(labId));
    if (!res.ok) throw new Error(await getApiErrorMessage(res));
    const d = await res.json();
    return Array.isArray(d) ? d : [];
  },
};
