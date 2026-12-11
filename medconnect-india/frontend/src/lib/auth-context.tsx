"use client";

import { adoptLegacyVaults, selectVaultOwner, lockDoctorVault, lockVault } from "@/lib/keystore";
import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import {
  ApiError,
  apiFetch,
  clearCsrfCookie,
  getApiErrorMessage,
  hasSessionCookie,
  setAuthSessionCallbacks,
  setLoggingOutState,
} from "@/lib/api";

export interface LaboratoryMembership {
  laboratory_id: string;
  laboratory_name: string;
  laboratory_code: string;
  role: string;
  is_active: boolean;
}

export type AccountType = "PATIENT" | "DOCTOR" | "STAFF";

export interface User {
  account_type?: AccountType;
  demo_reports_enabled?: boolean;
  patient_public_key?: string | null;
  doctor_public_key?: string | null;
  id: string;
  email: string;
  full_name: string;
  phone_number?: string;
  is_active: boolean;
  is_platform_admin: boolean;
  is_doctor?: boolean;
  is_doctor_verified?: boolean;
  global_patient_id?: string | null;
  memberships: LaboratoryMembership[];
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  authError: string | null;
  clearAuthError: () => void;
  retrySession: () => Promise<User | null>;
  login: (email: string, password: string, activeLabId?: string) => Promise<{ success: boolean; error?: string; user?: User }>;
  register: (email: string, password: string, fullName: string, phone?: string, accountType?: AccountType) => Promise<{ success: boolean; error?: string; user?: User }>;
  logout: () => Promise<void>;
  hasRole: (role: string, labId?: string) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const INACTIVITY_TIMEOUT_MS = 15 * 60 * 1000; // 15-minute inactivity auto-logout for shared/public computers

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  const clearSession = useCallback(() => {
    selectVaultOwner(null); setUser(null);
  }, []);

  const clearAuthError = useCallback(() => {
    setAuthError(null);
  }, []);

  const fetchUserProfile = useCallback(async (force = false): Promise<User | null> => {
    // Avoid firing unauthenticated /auth/me -> 401 -> /auth/refresh -> 401 on public pages
    if (!force && !hasSessionCookie()) {
      clearSession();
      setAuthError(null);
      setIsLoading(false);
      return null;
    }

    setIsLoading(true);
    try {
      const res = await apiFetch("/auth/me");
      if (res.ok) {
        const userData: User = await res.json();
        selectVaultOwner(userData.id);
        adoptLegacyVaults(userData.id, userData.patient_public_key, userData.doctor_public_key);
        setUser(userData);
        setAuthError(null);
        return userData;
      }
      if (res.status === 401) {
        clearCsrfCookie();
        clearSession();
        setAuthError(null);
        return null;
      }
      if (res.status === 403) {
        clearSession();
        setAuthError(await getApiErrorMessage(res, "Access denied or account deactivated."));
        return null;
      }
      setAuthError(await getApiErrorMessage(res, "The server is temporarily unavailable. Please try again."));
      return null;
    } catch (err: unknown) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Unable to connect to the server. Please check your connection and try again.";
      setAuthError(msg);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, [clearSession]);

  // Register session expiration callback & hydrate session from HttpOnly cookie on mount
  useEffect(() => {
    setAuthSessionCallbacks({
      onSessionExpired: () => {
        clearSession();
        setAuthError("Your session has expired. Please log in again.");
      },
    });
    fetchUserProfile();
    return () => {
      setAuthSessionCallbacks({});
    };
  }, [fetchUserProfile, clearSession]);

  const logout = useCallback(async () => {
    lockVault();
    lockDoctorVault();
    try {
      // An expired access cookie may still have a valid refresh session.
      const profile = await apiFetch("/auth/me");
      if (profile.status !== 401) {
        setLoggingOutState(true);
        const res = await apiFetch("/auth/logout", { method: "POST" });
        if (!res.ok) throw new Error(await getApiErrorMessage(res));
      }
      clearCsrfCookie();
      clearSession();
      setAuthError(null);
    } catch {
      setLoggingOutState(false);
      setAuthError("Sign-out could not be confirmed. Reconnect and retry sign-out.");
      clearSession();
    }
  }, [clearSession]);

  // Enforce inactivity expiry for shared/public devices
  useEffect(() => {
    if (!user) return;
    let timer: ReturnType<typeof setTimeout>;
    const resetTimer = () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        logout();
      }, INACTIVITY_TIMEOUT_MS);
    };
    const events = ["mousedown", "keydown", "scroll", "touchstart"];
    events.forEach((ev) => window.addEventListener(ev, resetTimer, { passive: true }));
    resetTimer();
    return () => {
      clearTimeout(timer);
      events.forEach((ev) => window.removeEventListener(ev, resetTimer));
    };
  }, [user, logout]);

  async function login(email: string, password: string, activeLabId?: string) {
    setLoggingOutState(false);
    setAuthError(null);
    try {
      const res = await apiFetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/vnd.aarogen.cookie-session+json" },
        credentials: "include",
        body: JSON.stringify({
          email: email.trim(),
          password,
          active_laboratory_id: activeLabId || undefined,
        }),
      });
      if (!res.ok) {
        return { success: false, error: await getApiErrorMessage(res, "Invalid email or password.") };
      }
      const profile = await fetchUserProfile(true);
      if (!profile) return { success: false, error: "Signed in, but session profile could not be loaded." };
      return { success: true, user: profile };
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Unable to connect to the server.";
      return { success: false, error: msg };
    }
  }

  async function register(email: string, password: string, fullName: string, phone?: string, accountType?: AccountType) {
    try {
      const res = await apiFetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          account_type: accountType,
          phone_number: phone || undefined,
        }),
      });
      if (!res.ok) {
        return { success: false, error: await getApiErrorMessage(res, "Registration could not be completed.") };
      }
      return await login(email, password);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Network error during registration";
      return { success: false, error: msg };
    }
  }

  function hasRole(role: string, labId?: string): boolean {
    if (!user) return false;
    if (user.is_platform_admin && role === "PLATFORM_ADMIN") return true;
    if (!labId) {
      return user.memberships.some((m) => m.role === role && m.is_active);
    }
    return user.memberships.some((m) => m.laboratory_id === labId && m.role === role && m.is_active);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        authError,
        clearAuthError,
        retrySession: fetchUserProfile,
        login,
        register,
        logout,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
