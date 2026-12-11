"use client";

import { useCallback } from "react";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { useScreenData } from "@/lib/use-screen-data";
import { laboratoryService } from "../services/laboratory.service";

type Resources = Partial<Record<"patients" | "catalog" | "reagents" | "resources" | "qcLots" | "members", boolean>>;

export function useLaboratoryData(resources: Resources) {
  const { patients: loadPatients, catalog: loadCatalog, reagents: loadReagents, resources: loadResources, qcLots: loadQcLots, members: loadMembers } = resources;
  const { user } = useAuth();
  const section = usePathname().split("/")[2]?.replace("-", "_").toUpperCase();
  const activeLab = user?.memberships.find(m => m.is_active && m.role === section)
    ?? user?.memberships.find(m => m.is_active);
  const labId = activeLab?.laboratory_id;
  const administrative = activeLab?.role === "LAB_ADMIN";
  const canViewQc = administrative || activeLab?.role === "PATHOLOGIST";

  const load = useCallback(async () => {
    if (!labId) throw new Error("No active laboratory membership.");
    const [patients, catalog, reagents, resources, qcLots, members] = await Promise.all([
      loadPatients ? laboratoryService.getPatients(labId) : [],
      loadCatalog ? laboratoryService.getCatalog(labId) : [],
      loadReagents && administrative ? laboratoryService.getReagents(labId) : [],
      loadResources && administrative ? laboratoryService.getResources(labId) : [],
      loadQcLots && canViewQc ? laboratoryService.getQcLots(labId) : [],
      loadMembers && administrative ? laboratoryService.getMembers(labId) : [],
    ]);
    return { patients, catalog, reagents, resources, qcLots, members };
  }, [loadPatients, loadCatalog, loadReagents, loadResources, loadQcLots, loadMembers, labId, administrative, canViewQc]);
  const scope = labId && Object.values(resources).some(Boolean) ? user?.id + ":" + labId + ":" + activeLab?.role : undefined;
  const { data, ...state } = useScreenData(scope, load);
  return {
    user,
    activeLab, labId,
    patients: data?.patients ?? [],
    catalog: data?.catalog ?? [],
    reagents: data?.reagents ?? [],
    resources: data?.resources ?? [],
    qcLots: data?.qcLots ?? [],
    members: data?.members ?? [],
    ...state,
  };
}
