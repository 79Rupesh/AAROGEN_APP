"use client";

import { useCallback } from "react";
import { useAuth } from "@/lib/auth-context";
import { useScreenData } from "@/lib/use-screen-data";
import { patientService } from "../services/patient.service";

type Resources = Partial<Record<"card" | "reports" | "consents" | "history", boolean>>;

export function usePatientPortalData(resources: Resources) {
  const { card: loadCard, reports: loadReports, consents: loadConsents, history: loadHistory } = resources;
  const { user, retrySession } = useAuth();
  const needsIdentity = !user?.global_patient_id;

  const load = useCallback(async () => {
    // Provision the identity before requesting records tied to a first-time patient's account.
    const firstCard = loadCard && needsIdentity ? await patientService.getCard() : null;
    const [card, reports, consents, history] = await Promise.all([
      firstCard ?? (loadCard ? patientService.getCard() : null),
      loadReports ? patientService.getReports() : [],
      loadConsents ? patientService.getConsents() : [],
      loadHistory ? patientService.getConsentHistory() : [],
    ]);
    if (firstCard) void retrySession();
    return { card, reports, consents, history };
  }, [loadCard, loadReports, loadConsents, loadHistory, needsIdentity, retrySession]);
  const scope = user?.id;
  const { data, ...state } = useScreenData(scope, load);
  return {
    user,
    card: data?.card ?? null,
    reports: data?.reports ?? [],
    consents: data?.consents ?? [],
    history: data?.history ?? [],
    ...state,
  };
}
