"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { doctorService } from "../services/doctor.service";
import type {
  DoctorAuthorizedPatientItem,
  DoctorConsentRequestItem,
  DoctorLabOption,
  DoctorNotificationItem,
  DoctorOverview,
  DoctorSharedReportItem,
} from "../types/doctor.types";

export function useDoctorPortalData() {
  const { user } = useAuth();
  const [overview, setOverview] = useState<DoctorOverview | null>(null);
  const [labs, setLabs] = useState<DoctorLabOption[]>([]);
  const [requests, setRequests] = useState<DoctorConsentRequestItem[]>([]);
  const [patients, setPatients] = useState<DoctorAuthorizedPatientItem[]>([]);
  const [reports, setReports] = useState<DoctorSharedReportItem[]>([]);
  const [notifications, setNotifications] = useState<DoctorNotificationItem[]>([]);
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
      const ov = await doctorService.getOverview();
      setOverview(ov);
      if (ov.is_doctor) {
        const [l, r, p, rep, n] = await Promise.all([
          doctorService.getLaboratories(),
          doctorService.getConsentRequests(),
          doctorService.getAuthorizedPatients(),
          doctorService.getSharedReports(),
          doctorService.getNotifications(),
        ]);
        setLabs(l);
        setRequests(r);
        setPatients(p);
        setReports(rep);
        setNotifications(n);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Unable to load Doctor Portal data.");
    } finally {
      setIsLoading(false);
    }
  }, [user]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return {
    user,
    overview,
    labs,
    requests,
    patients,
    reports,
    notifications,
    isLoading,
    error,
    refresh,
  };
}
