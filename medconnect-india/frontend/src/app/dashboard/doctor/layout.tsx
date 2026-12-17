"use client";

import React from "react";
import { DoctorVerification } from "@/features/doctor/components/DoctorVerification";
import { useAuth } from "@/lib/auth-context";
import { ProtectedRoute } from "@/components/ProtectedRoute";

export default function DoctorPortalLayout({ children }: { children: React.ReactNode }) {
  const {user} = useAuth();
  return <ProtectedRoute>{user?.is_doctor
    ? <DoctorVerification key={user.id}>{children}</DoctorVerification>
    : children}</ProtectedRoute>;
}
