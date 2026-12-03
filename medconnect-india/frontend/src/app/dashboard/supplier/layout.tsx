"use client";

import React from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";

export default function SupplierPortalLayout({ children }: { children: React.ReactNode }) {
  return <ProtectedRoute>{children}</ProtectedRoute>;
}
