"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { laboratoryService } from "../services/laboratory.service";
import type {
  LabCatalogRow,
  LabMemberRow,
  LabPatientRow,
  LabQcLotRow,
  LabReagentRow,
  LabResourceRow,
} from "../types/laboratory.types";

export function useLaboratoryData() {
  const { user } = useAuth();
  const activeLab = user?.memberships?.find((m) => m.is_active);
  const labId = activeLab?.laboratory_id;

  const [patients, setPatients] = useState<LabPatientRow[]>([]);
  const [catalog, setCatalog] = useState<LabCatalogRow[]>([]);
  const [reagents, setReagents] = useState<LabReagentRow[]>([]);
  const [resources, setResources] = useState<LabResourceRow[]>([]);
  const [qcLots, setQcLots] = useState<LabQcLotRow[]>([]);
  const [members, setMembers] = useState<LabMemberRow[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!labId) {
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const [p, c, r, res, q, m] = await Promise.all([
        laboratoryService.getPatients(labId),
        laboratoryService.getCatalog(labId),
        laboratoryService.getReagents(labId),
        laboratoryService.getResources(labId),
        laboratoryService.getQcLots(labId),
        laboratoryService.getMembers(labId),
      ]);
      setPatients(p);
      setCatalog(c);
      setReagents(r);
      setResources(res);
      setQcLots(q);
      setMembers(m);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load laboratory data.");
    } finally {
      setIsLoading(false);
    }
  }, [labId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return {
    user,
    activeLab,
    labId,
    patients,
    catalog,
    reagents,
    resources,
    qcLots,
    members,
    isLoading,
    error,
    refresh,
  };
}
