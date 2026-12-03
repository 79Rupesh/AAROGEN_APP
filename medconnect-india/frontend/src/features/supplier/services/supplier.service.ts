import { apiFetch, endpoints } from "@/lib/api";
import type { ConnectedLaboratory } from "../types/supplier.types";

export const supplierService = {
  async getConnectedLaboratories(): Promise<ConnectedLaboratory[]> {
    const res = await apiFetch(endpoints.laboratories.list);
    if (!res.ok) return [];
    const data = await res.json();
    return Array.isArray(data) ? data.filter((l: ConnectedLaboratory) => l.is_active) : [];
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
