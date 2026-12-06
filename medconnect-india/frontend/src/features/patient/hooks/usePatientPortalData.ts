"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { patientService } from "../services/patient.service";
import type {
  ConsentAuditItem,
  PatientCardData,
  PatientConsentItem,
  PatientReportItem,
} from "../types/patient.types";

export function usePatientPortalData() {
  const { user, retrySession } = useAuth();
  const [card, setCard] = useState<PatientCardData | null>(null);
  const [reports, setReports] = useState<PatientReportItem[]>([]);
  const [consents, setConsents] = useState<PatientConsentItem[]>([]);
  const [history, setHistory] = useState<ConsentAuditItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!user) {
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const [cardRes, reportsRes, consentsRes, historyRes] = await Promise.allSettled([
        patientService.getCard(),
        patientService.getReports(),
        patientService.getConsents(),
        patientService.getConsentHistory(),
      ]);

      if (cardRes.status === "fulfilled") {
        setCard(cardRes.value);
        if (!user.global_patient_id) await retrySession();
      }
      if (reportsRes.status === "fulfilled") setReports(reportsRes.value);
      if (consentsRes.status === "fulfilled") setConsents(consentsRes.value);
      if (historyRes.status === "fulfilled") setHistory(historyRes.value);

      const allFailed =
        cardRes.status === "rejected" &&
        reportsRes.status === "rejected" &&
        consentsRes.status === "rejected" &&
        historyRes.status === "rejected";

      if (allFailed) {
        setError("Unable to reach AAROGEN backend services. Please check your connection and try again.");
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load patient portal data.");
    } finally {
      setIsLoading(false);
    }
  }, [user, retrySession]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return {
    user,
    card,
    reports,
    consents,
    history,
    isLoading,
    error,
    refresh,
  };
}
