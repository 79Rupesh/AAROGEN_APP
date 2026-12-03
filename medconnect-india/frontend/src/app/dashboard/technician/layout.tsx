"use client";

import React from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";

export default function TechnicianLayout({ children }: { children: React.ReactNode }) {
  return <ProtectedRoute requiredRole="TECHNICIAN">{children}</ProtectedRoute>;
}
