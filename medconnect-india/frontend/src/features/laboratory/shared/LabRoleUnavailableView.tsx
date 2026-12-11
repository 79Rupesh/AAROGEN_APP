"use client";

import React from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { LabModuleHeader } from "./LabModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";

export function LabRoleUnavailableView({
  roleTitle,
  baseHref,
  title,
  subtitle,
  currentPage,
  bannerTitle,
  detail,
  requirement,
}: {
  roleTitle: string;
  baseHref: string;
  title: string;
  subtitle: string;
  currentPage: string;
  bannerTitle: string;
  detail: string;
  requirement: string;
}) {
  const { activeLab } = useLaboratoryData({});
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title={title}
        subtitle={subtitle}
        currentPage={currentPage}
        labName={activeLab?.laboratory_name}
      />
      <UnavailableBanner title={bannerTitle} detail={detail} requirement={requirement} />
      <EmptyState
        title={`${title} Awaiting Backend Integration`}
        description="AAROGEN does not fabricate records, payments, or operational metrics. Once the backend API above is connected, live tenant data will appear here."
      />
    </div>
  );
}
