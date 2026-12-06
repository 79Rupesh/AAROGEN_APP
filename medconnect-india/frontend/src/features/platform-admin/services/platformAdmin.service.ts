import { apiFetch, endpoints } from "@/lib/api";
import type { AdminLaboratory, SystemHealthStatus } from "../types/platformAdmin.types";

export const platformAdminService = {
  async getLaboratories(): Promise<AdminLaboratory[]> {
    const res = await apiFetch(endpoints.laboratories.list);
    if (!res.ok) return [];
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  },

  async createLaboratory(payload: {
    owner_email?: string;
    name: string;
    code: string;
    license_number: string;
    city?: string;
    state?: string;
  }): Promise<AdminLaboratory> {
    const res = await apiFetch(endpoints.laboratories.list, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to register laboratory organization.");
    return data;
  },

  async getSystemHealth(): Promise<SystemHealthStatus> {
    const res = await apiFetch(endpoints.health);
    if (!res.ok) throw new Error("Health endpoint returned non-200 status.");
    return res.json();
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
