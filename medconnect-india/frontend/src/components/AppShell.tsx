"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { getDefaultRouteForUser, getNavigationForUser, getPortalLabel, getRoleLabel, NavItem } from "@/lib/navigation";
import { AppIcon } from "@/lib/icons";
import { UserAvatar } from "@/components/ui";
import { Menu, X, Download, LogOut, CircleHelp } from "lucide-react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

const PUBLIC_ROUTES = new Set(["/", "/about", "/services", "/contact", "/privacy", "/terms", "/faq"]);

function isPublicRoute(pathname: string): boolean {
  return PUBLIC_ROUTES.has(pathname) || pathname.startsWith("/login") || pathname.startsWith("/register") || pathname.startsWith("/patient/recover");
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  const handleInstallClick = async () => {
    if (!installPrompt) return;
    await installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    if (choice.outcome === "accepted") {
      setInstallPrompt(null);
    }
  };

  const navGroups = getNavigationForUser(user, pathname);
  const roleLabel = getRoleLabel(user);
  const portalLabel = getPortalLabel(pathname, user);
  const isPublicPage = isPublicRoute(pathname);

  const mobileBottomItems: NavItem[] = user
    ? [
        { label: "Home", href: "/", iconName: "home" },
        { label: "Patient", href: "/patient", iconName: "idCard" },
        ...(user.memberships?.some((m) => m.is_active)
          ? [{ label: "Lab", href: "/lab", iconName: "flask" as const }]
          : [{ label: "Doctor", href: "/dashboard/doctor", iconName: "stethoscope" as const }]),
        ...(user.is_platform_admin
          ? [{ label: "Admin", href: "/platform", iconName: "building" as const }]
          : [{ label: "Recover", href: "/patient/recover", iconName: "key" as const }]),
      ]
    : [
        { label: "Home", href: "/", iconName: "home" },
        { label: "Services", href: "/services", iconName: "services" },
        { label: "Login", href: "/login", iconName: "userRound" },
        { label: "Get Started", href: "/register", iconName: "userPlus" },
      ];

  const renderNavLinks = (onNavigate?: () => void) => (
    <div className="space-y-5">
      {navGroups.map((group) => (
        <div key={group.title}>
          <div className="px-3 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            {group.title}
          </div>
          <div className="space-y-1">
            {group.items.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={`${group.title}-${item.href}`}
                  href={item.href}
                  onClick={onNavigate}
                  className={`flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-colors min-h-[42px] ${
                    active
                      ? "bg-[#087E8B] text-white shadow-sm"
                      : "text-slate-200 hover:text-white hover:bg-white/10"
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <AppIcon name={item.iconName} size="sidebar" />
                    <span>{item.label}</span>
                  </span>
                  {item.badge && (
                    <span className="px-1.5 py-0.5 text-[10px] font-semibold uppercase rounded bg-white/15 text-[#DDF4EA] border border-white/20">
                      {item.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );

  return (
    <div className="min-h-screen flex flex-col bg-[#F3F8FA] text-[#172B36]">
      {/* Top Navigation Bar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            {!isPublicPage && (
              <button
                type="button"
                aria-label="Toggle navigation menu"
                onClick={() => setMobileMenuOpen((v) => !v)}
                className="lg:hidden p-2 rounded-xl text-[#172B36] hover:bg-[#F3F8FA] min-w-[44px] min-h-[44px] flex items-center justify-center"
              >
                {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
            )}
            <Link href="/" className="flex items-center gap-2.5 shrink-0">
              <span className="h-9 w-9 rounded-xl bg-[#123D50] flex items-center justify-center text-white font-bold text-lg shadow-sm">
                <span className="text-[#DDF4EA]">+</span>
              </span>
              <span className="font-bold text-lg sm:text-xl text-[#123D50] tracking-tight">
                AARO<span className="text-[#087E8B] font-semibold">GEN</span>
              </span>
            </Link>
            {!isPublicPage && (
              <span className="hidden md:inline-block px-2.5 py-0.5 text-xs font-semibold bg-[#DDF4EA] text-[#123D50] rounded-full border border-[#087E8B]/20">
                {portalLabel}
              </span>
            )}
          </div>

          {isPublicPage && (
            <nav aria-label="Primary" className="hidden md:flex items-center gap-6 text-sm font-medium text-[#172B36]/80">
              <Link href="/" className={`hover:text-[#087E8B] ${pathname === "/" ? "text-[#087E8B] font-semibold" : ""}`}>Home</Link>
              <Link href="/about" className={`hover:text-[#087E8B] ${pathname === "/about" ? "text-[#087E8B] font-semibold" : ""}`}>About</Link>
              <Link href="/services" className={`hover:text-[#087E8B] ${pathname === "/services" ? "text-[#087E8B] font-semibold" : ""}`}>Services</Link>
              <Link href="/contact" className={`hover:text-[#087E8B] ${pathname === "/contact" ? "text-[#087E8B] font-semibold" : ""}`}>Contact</Link>
            </nav>
          )}

          <div className="flex items-center gap-2 sm:gap-3">
            {installPrompt && (
              <button
                type="button"
                onClick={handleInstallClick}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-[#123D50] bg-[#DDF4EA] hover:bg-[#cdeee0] border border-[#087E8B]/20 rounded-xl transition-colors min-h-[36px]"
              >
                <Download className="w-3.5 h-3.5 text-[#087E8B]" />
                <span className="hidden sm:inline">Install App</span>
              </button>
            )}

            {user ? (
              <div className="flex items-center gap-2.5">
                {isPublicPage && (
                  <Link
                    href={getDefaultRouteForUser(user)}
                    className="hidden sm:inline-flex items-center px-3.5 py-2 text-xs font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] rounded-xl transition-colors"
                  >
                    Open Portal
                  </Link>
                )}
                <Link
                  href="/faq"
                  title="Help & FAQ"
                  className="p-2 rounded-xl text-[#647782] hover:text-[#123D50] hover:bg-[#F3F8FA]"
                >
                  <CircleHelp className="w-4 h-4" />
                </Link>
                <div className="hidden sm:flex items-center gap-2 pl-1">
                  <UserAvatar name={user.full_name} />
                  <div className="text-left">
                    <div className="text-xs font-bold text-[#172B36] leading-tight">{user.full_name}</div>
                    <div className="text-[11px] text-[#647782]">{roleLabel}</div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => logout()}
                  className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-[#172B36] hover:bg-slate-200/70 bg-[#F3F8FA] border border-slate-200 rounded-xl transition-colors min-h-[40px]"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Logout</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  href="/login"
                  className="px-3.5 py-2 text-xs sm:text-sm font-semibold text-[#172B36] hover:bg-[#F3F8FA] rounded-xl transition-colors"
                >
                  Login
                </Link>
                <Link
                  href="/register"
                  className="px-4 py-2 text-xs sm:text-sm font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] rounded-xl shadow-sm transition-colors"
                >
                  Get Started
                </Link>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Mobile / Tablet Slide-Over Drawer */}
      {mobileMenuOpen && !isPublicPage && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-[#123D50]/40" onClick={() => setMobileMenuOpen(false)} />
          <aside className="relative w-72 max-w-[82vw] bg-[#123D50] h-full border-r border-white/10 p-4 overflow-y-auto z-10 text-white">
            <div className="flex items-center justify-between pb-4 mb-4 border-b border-white/15">
              <span className="font-bold text-white">AAROGEN Menu</span>
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setMobileMenuOpen(false)}
                className="p-2 rounded-lg text-slate-300 hover:bg-white/10"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderNavLinks(() => setMobileMenuOpen(false))}
          </aside>
        </div>
      )}

      {/* Body */}
      {isPublicPage ? (
        <main className="flex-1 w-full pb-20 md:pb-0">{children}</main>
      ) : (
        <div className="flex-1 max-w-7xl w-full mx-auto flex">
          <aside className="hidden lg:flex flex-col justify-between w-64 shrink-0 bg-[#123D50] text-white px-3 py-5 lg:sticky lg:top-16 lg:h-[calc(100vh-4rem)] lg:overflow-y-auto">
            <div>{renderNavLinks()}</div>
            <div className="mt-6 space-y-2.5">
              <div className="p-3.5 rounded-xl bg-white/10 border border-white/15 text-xs">
                <div className="font-bold text-[#DDF4EA]">Session Security Active</div>
                <p className="text-slate-300 text-[11px] mt-0.5">HttpOnly Cookies &bull; CSRF Protected</p>
              </div>
              {user && (
                <button
                  type="button"
                  onClick={() => logout()}
                  className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl bg-white/10 hover:bg-rose-500/20 border border-white/15 text-xs font-semibold text-white transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Logout</span>
                </button>
              )}
            </div>
          </aside>

          <main className="flex-1 min-w-0 px-4 sm:px-6 lg:px-8 py-6 sm:py-8 pb-24 md:pb-8">
            {children}
          </main>
        </div>
      )}

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile bottom navigation"
        className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-slate-200 z-40 grid grid-cols-4 h-16"
      >
        {mobileBottomItems.slice(0, 4).map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={`bottom-${item.href}`}
              href={item.href}
              className={`flex flex-col items-center justify-center space-y-1 text-[11px] font-medium ${
                active ? "text-[#087E8B]" : "text-[#647782] hover:text-[#123D50]"
              }`}
            >
              <AppIcon name={item.iconName} size="sidebar" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
