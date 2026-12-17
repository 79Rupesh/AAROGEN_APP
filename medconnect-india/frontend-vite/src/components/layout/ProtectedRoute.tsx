import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "@/lib/auth/AuthContext";
import { getActiveLabMembership, getDefaultRouteForUser } from "@/lib/auth/navigation";
import { LoadingState, ErrorState } from "@/components/ui/States";

type PortalScope = "patient" | "doctor" | "lab" | "admin";

interface ProtectedRouteProps {
  portal: PortalScope;
  allowedLabRoles?: string[];
  children: React.ReactNode;
}

export function ProtectedRoute({ portal, allowedLabRoles, children }: ProtectedRouteProps) {
  const { user, isLoading, isAuthenticated, authError, retrySession } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="mx-auto max-w-xl p-8">
        <LoadingState message="Verifying authenticated session..." />
      </div>
    );
  }

  if (authError && !isAuthenticated) {
    return (
      <div className="mx-auto max-w-xl p-8">
        <ErrorState
          title="Session Verification Issue"
          message={authError}
          onRetry={() => void retrySession()}
        />
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  const activeLab = getActiveLabMembership(user);
  const isDoctor = Boolean(user.is_doctor || user.account_type === "DOCTOR");
  const isLabStaff = Boolean(activeLab || user.account_type === "STAFF");

  if (portal === "patient") {
    // Platform admins or pure patients can view patient portal; staff/doctors without patient role redirect to their portal
    if ((isLabStaff || isDoctor) && !user.global_patient_id && !user.is_platform_admin) {
      return <Navigate to={getDefaultRouteForUser(user)} replace />;
    }
    return <>{children}</>;
  }

  if (portal === "doctor") {
    if (!isDoctor && !user.is_platform_admin) {
      return <Navigate to={getDefaultRouteForUser(user)} replace />;
    }
    return <>{children}</>;
  }

  if (portal === "lab") {
    if (!isLabStaff && !user.is_platform_admin) {
      return <Navigate to={getDefaultRouteForUser(user)} replace />;
    }
    if (allowedLabRoles && allowedLabRoles.length > 0 && !user.is_platform_admin) {
      const role = activeLab?.role;
      if (!role || !allowedLabRoles.includes(role)) {
        return (
          <div className="mx-auto max-w-xl p-8">
            <ErrorState
              title="Insufficient Laboratory Role"
              statusCode={403}
              message={`Your active laboratory role (${role || "NONE"}) is not authorized for this workbench section.`}
            />
          </div>
        );
      }
    }
    return <>{children}</>;
  }

  if (portal === "admin") {
    if (!user.is_platform_admin) {
      return <Navigate to={getDefaultRouteForUser(user)} replace />;
    }
    return <>{children}</>;
  }

  return <>{children}</>;
}
