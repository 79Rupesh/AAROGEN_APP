"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

interface ProtectedRouteProps {
  children: React.ReactNode;
  requiredRole?: string;
}

export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps) {
  const { user, isLoading, authError, retrySession, hasRole } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !user && !authError) {
      router.push("/login");
    }
  }, [user, isLoading, authError, router]);

  if (isLoading && !user) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center">
        <div className="flex items-center space-x-3 text-slate-500">
          <div className="w-5 h-5 border-2 border-brand-600 border-t-transparent rounded-full animate-spin"></div>
          <span>Verifying credentials...</span>
        </div>
      </div>
    );
  }

  if (!user && authError) {
    return (
      <div className="max-w-xl mx-auto mt-16 p-6 bg-white border border-amber-200 rounded-xl shadow-sm space-y-4">
        <h2 className="text-lg font-bold text-amber-900">Session Verification Issue</h2>
        <p className="text-sm text-slate-600">{authError}</p>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => void retrySession()}
            className="px-4 py-2 text-xs font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] rounded-lg transition-colors"
          >
            Retry Connection
          </button>
          <button
            type="button"
            onClick={() => router.push("/login")}
            className="px-4 py-2 text-xs font-semibold text-[#172B36] bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
          >
            Go to Login
          </button>
        </div>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  if (requiredRole && !hasRole(requiredRole)) {
    return (
      <div className="max-w-xl mx-auto mt-16 p-6 bg-white border border-red-200 rounded-xl shadow-sm">
        <h2 className="text-lg font-bold text-red-600">Access Denied</h2>
        <p className="mt-2 text-sm text-slate-600">
          Your account does not have the required role ({requiredRole}) to access this interface.
        </p>
      </div>
    );
  }

  return <>{children}</>;
}
