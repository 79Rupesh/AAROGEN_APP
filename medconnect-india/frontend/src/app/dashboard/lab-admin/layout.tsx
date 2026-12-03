"use client";

import React from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";

export default function LabAdminLayout({ children }: { children: React.ReactNode }) {
  return <ProtectedRoute requiredRole="LAB_ADMIN">{children}</ProtectedRoute>;
}
