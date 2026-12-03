"use client";

import React from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";

export function Navbar() {
  const { user, logout } = useAuth();

  return (
    <nav className="bg-white border-b border-slate-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          {/* Brand */}
          <div className="flex items-center space-x-3">
            <Link href="/" className="flex items-center space-x-2">
              <span className="h-8 w-8 rounded-lg bg-brand-600 flex items-center justify-center text-white font-bold text-lg shadow-sm">
                +
              </span>
              <span className="font-bold text-xl text-slate-900 tracking-tight">
                AARO<span className="text-brand-600 font-medium">GEN</span>
              </span>
            </Link>
            <span className="hidden sm:inline-block px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wider bg-slate-100 text-slate-700 rounded-full border border-slate-200">
              National Health Network
            </span>
          </div>

          {/* Role-Aware Nav Links */}
          <div className="hidden md:flex items-center space-x-6 text-sm font-medium">
            <Link href="/" className="text-slate-600 hover:text-slate-900 transition-colors">
              Directory
            </Link>
            {user?.is_platform_admin && (
              <Link href="/platform" className="text-brand-700 hover:text-brand-900 transition-colors">
                Platform Ops
              </Link>
            )}
            {user?.memberships && user.memberships.length > 0 && (
              <Link href="/lab" className="text-slate-600 hover:text-slate-900 transition-colors">
                Laboratory Workspace
              </Link>
            )}
            <Link href="/patient" className="text-slate-600 hover:text-slate-900 transition-colors">
              Patient Portal
            </Link>
          </div>

          {/* Auth State / Profile */}
          <div className="flex items-center space-x-4">
            {user ? (
              <div className="flex items-center space-x-3">
                <div className="text-right">
                  <div className="text-sm font-semibold text-slate-900">{user.full_name}</div>
                  <div className="text-xs text-slate-500">
                    {user.is_platform_admin
                      ? "Platform Administrator"
                      : user.memberships[0]?.role || "Authenticated User"}
                  </div>
                </div>
                <button
                  onClick={() => logout()}
                  className="px-3 py-1.5 text-xs font-medium text-slate-700 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 rounded-md transition-colors"
                >
                  Logout
                </button>
              </div>
            ) : (
              <div className="flex items-center space-x-2">
                <Link
                  href="/login"
                  className="px-4 py-2 text-sm font-medium text-slate-700 hover:text-slate-900 hover:bg-slate-50 rounded-lg transition-colors"
                >
                  Login
                </Link>
                <Link
                  href="/register"
                  className="px-4 py-2 text-sm font-medium text-white bg-brand-600 hover:bg-brand-700 rounded-lg shadow-sm transition-colors"
                >
                  Register
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
