"use client";

import { useCallback } from "react";
import { useAuth } from "@/lib/auth-context";
import { useScreenData } from "@/lib/use-screen-data";
import { doctorService } from "../services/doctor.service";

type Resources = Partial<Record<"overview" | "labs" | "requests" | "patients" | "reports" | "notifications", boolean>>;

export function useDoctorPortalData(resources: Resources) {
  const { overview: loadOverview, labs: loadLabs, requests: loadRequests, patients: loadPatients, reports: loadReports, notifications: loadNotifications } = resources;
  const { user } = useAuth();
  const enrolled = Boolean(user?.is_doctor);

  const load = useCallback(async () => {
    const [overview, labs, requests, patients, reports, notifications] = await Promise.all([
      loadOverview ? doctorService.getOverview() : null,
      loadLabs && enrolled ? doctorService.getLaboratories() : [],
      loadRequests && enrolled ? doctorService.getConsentRequests() : [],
      loadPatients && enrolled ? doctorService.getAuthorizedPatients() : [],
      loadReports && enrolled ? doctorService.getSharedReports() : [],
      loadNotifications && enrolled ? doctorService.getNotifications() : [],
    ]);
    return { overview, labs, requests, patients, reports, notifications };
  }, [loadOverview, loadLabs, loadRequests, loadPatients, loadReports, loadNotifications, enrolled]);
  const scope = user?.id;
  const { data, ...state } = useScreenData(scope, load);
  return {
    user,
    overview: data?.overview ?? null,
    labs: data?.labs ?? [],
    requests: data?.requests ?? [],
    patients: data?.patients ?? [],
    reports: data?.reports ?? [],
    notifications: data?.notifications ?? [],
    ...state,
  };
}
