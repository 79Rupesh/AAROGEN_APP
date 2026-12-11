import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  ApiError,
  apiFetch,
  clearCsrfCookie,
  hasSessionCookie,
  setLoggingOutState,
  setSessionExpiredHandler,
} from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { AccountType, User } from "@/lib/api/types";
import { adoptLegacyVaults, lockDoctorVault, lockVault, selectVaultOwner } from "@/lib/crypto/keystore";

export interface AuthActionResult {
  success: boolean;
  error?: string;
  user?: User;
}

export interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  authError: string | null;
  clearAuthError: () => void;
  retrySession: () => Promise<User | null>;
  login: (email: string, password: string, activeLabId?: string) => Promise<AuthActionResult>;
  register: (
    email: string,
    password: string,
    fullName: string,
    phone?: string,
    accountType?: AccountType
  ) => Promise<AuthActionResult>;
  logout: () => Promise<void>;
  hasRole: (role: string, labId?: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const INACTIVITY_TIMEOUT_MS = 15 * 60 * 1000;

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [authError, setAuthError] = useState<string | null>(null);

  const clearAuthError = useCallback(() => setAuthError(null), []);

  const fetchCurrentUser = useCallback(async (force = false): Promise<User | null> => {
    if (!force && !hasSessionCookie()) {
      setUser(null);
      setIsLoading(false);
      return null;
    }

    try {
      const me = await apiFetch<User>(endpoints.auth.me);
      selectVaultOwner(me.id);
      adoptLegacyVaults(me.id, me.patient_public_key);
      setUser(me);
      setAuthError(null);
      return me;
    } catch (err) {
      if (err instanceof ApiError && err.isAuthError) {
        clearCsrfCookie();
        selectVaultOwner(null);
        setUser(null);
      } else {
        setAuthError(err instanceof Error ? err.message : "Unable to verify session.");
      }
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => {
      clearCsrfCookie();
      setUser(null);
      setAuthError("Your session has expired. Please sign in again.");
    });
    void fetchCurrentUser();
    return () => setSessionExpiredHandler(null);
  }, [fetchCurrentUser]);

  const logout = useCallback(async () => {
    setLoggingOutState(true);
    try {
      await apiFetch(endpoints.auth.logout, { method: "POST", skipRefresh: true });
    } catch {
      // Clear local session state even if server logout fails
    } finally {
      clearCsrfCookie();
      lockVault();
      lockDoctorVault();
      selectVaultOwner(null);
      setUser(null);
      setAuthError(null);
      setLoggingOutState(false);
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    let timerId: number | undefined;
    const resetTimer = () => {
      if (timerId !== undefined) window.clearTimeout(timerId);
      timerId = window.setTimeout(() => {
        void logout();
      }, INACTIVITY_TIMEOUT_MS);
    };
    const events: Array<keyof WindowEventMap> = ["mousedown", "keydown", "scroll", "touchstart"];
    events.forEach((ev) => window.addEventListener(ev, resetTimer, { passive: true }));
    resetTimer();
    return () => {
      if (timerId !== undefined) window.clearTimeout(timerId);
      events.forEach((ev) => window.removeEventListener(ev, resetTimer));
    };
  }, [user, logout]);

  const login = useCallback(
    async (email: string, password: string, activeLabId?: string): Promise<AuthActionResult> => {
      setLoggingOutState(false);
      setAuthError(null);
      try {
        await apiFetch(endpoints.auth.login, {
          method: "POST",
          body: JSON.stringify({
            email: email.trim(),
            password,
            ...(activeLabId ? { active_laboratory_id: activeLabId } : {}),
          }),
        });
        const me = await fetchCurrentUser(true);
        if (!me) {
          return { success: false, error: "Signed in, but could not load user profile." };
        }
        return { success: true, user: me };
      } catch (err) {
        const message = err instanceof Error ? err.message : "Sign-in failed.";
        return { success: false, error: message };
      }
    },
    [fetchCurrentUser]
  );

  const register = useCallback(
    async (
      email: string,
      password: string,
      fullName: string,
      phone?: string,
      accountType: AccountType = "PATIENT"
    ): Promise<AuthActionResult> => {
      setLoggingOutState(false);
      setAuthError(null);
      try {
        await apiFetch(endpoints.auth.register, {
          method: "POST",
          body: JSON.stringify({
            email: email.trim(),
            password,
            full_name: fullName.trim(),
            phone_number: phone?.trim() || undefined,
            account_type: accountType,
          }),
        });
        const me = await fetchCurrentUser(true);
        return me
          ? { success: true, user: me }
          : { success: true };
      } catch (err) {
        const message = err instanceof Error ? err.message : "Registration failed.";
        return { success: false, error: message };
      }
    },
    [fetchCurrentUser]
  );

  const hasRole = useCallback(
    (role: string, labId?: string) => {
      if (!user) return false;
      if (user.is_platform_admin) return true;
      return user.memberships.some(
        (m) => m.is_active && m.role === role && (!labId || m.laboratory_id === labId)
      );
    },
    [user]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        authError,
        clearAuthError,
        retrySession: () => fetchCurrentUser(true),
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

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
