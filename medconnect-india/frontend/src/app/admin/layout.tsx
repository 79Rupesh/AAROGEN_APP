"use client";

import React from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";

export default function PlatformAdminLayout({ children }: { children: React.ReactNode }) {
  return <ProtectedRoute requiredRole="PLATFORM_ADMIN">{children}</ProtectedRoute>;
}
