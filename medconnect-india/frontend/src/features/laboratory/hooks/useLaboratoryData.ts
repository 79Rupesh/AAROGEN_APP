"use client";

import { useCallback, useEffect, useState } from "react";
import { usePathname } from "next/navigation";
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
  const section = usePathname().split("/")[2]?.replace("-", "_").toUpperCase();
  const activeLab = user?.memberships.find((m) => m.is_active && m.role === section)
    ?? user?.memberships.find((m) => m.is_active);
  const administrative = activeLab?.role === "LAB_ADMIN";
  const canViewQc = administrative || activeLab?.role === "PATHOLOGIST";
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
        administrative ? laboratoryService.getReagents(labId) : [],
        administrative ? laboratoryService.getResources(labId) : [],
        canViewQc ? laboratoryService.getQcLots(labId) : [],
        administrative ? laboratoryService.getMembers(labId) : [],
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
  }, [labId, administrative, canViewQc]);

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
