import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { LogOut, Menu, X } from "lucide-react";
import { useAuth } from "@/lib/auth/AuthContext";
import { getRoleLabel, type NavGroup } from "@/lib/auth/navigation";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface PortalShellProps {
  portalTitle: string;
  navGroups: NavGroup[];
  children: React.ReactNode;
}

export function PortalShell({ portalTitle, navGroups, children }: PortalShellProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const close = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!mobileMenuOpen) return;
    const opener = trigger.current;
    close.current?.focus();
    const resize = () => {
      if (window.innerWidth >= 1024) setMobileMenuOpen(false);
    };
    window.addEventListener("resize", resize);
    return () => {
      window.removeEventListener("resize", resize);
      opener?.focus();
    };
  }, [mobileMenuOpen]);

  function menuKey(event: React.KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      setMobileMenuOpen(false);
    }
    if (event.key !== "Tab") return;
    const items = event.currentTarget.querySelectorAll<HTMLElement>("button:not([disabled]),a[href]");
    const first = items[0], last = items[items.length - 1];
    if (document.activeElement === (event.shiftKey ? first : last)) {
      event.preventDefault();
      (event.shiftKey ? last : first)?.focus();
    }
  }

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navContent = (
    <nav aria-label={`${portalTitle} navigation`} className="space-y-6">
      {navGroups.map((group) => (
        <div key={group.title}>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-aarogen-muted">
            {group.title}
          </p>
          <ul className="mt-2 space-y-1">
            {group.items.map((item) => (
              <li key={item.href}>
                <NavLink
                  to={item.href}
                  end={item.href === "/patient" || item.href === "/doctor" || item.href === "/lab"}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-aarogen-blue text-white"
                        : "text-aarogen-ink hover:bg-aarogen-surface-muted"
                    }`
                  }
                >
                  <span>{item.label}</span>
                  {item.badge && (
                    <span className="rounded-full bg-white/20 px-2 py-0.5 text-[10px]">
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen bg-aarogen-bg text-aarogen-ink">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="sticky top-0 z-30 border-b border-aarogen-border bg-aarogen-surface/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              ref={trigger}
              type="button"
              className="rounded-lg p-2 text-aarogen-ink hover:bg-aarogen-surface-muted lg:hidden"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <BrandLogo to="/" />
            <span className="hidden h-5 w-px bg-aarogen-border sm:inline-block" aria-hidden="true" />
            <span className="hidden text-sm font-semibold text-aarogen-navy sm:inline-block">
              {portalTitle}
            </span>
          </div>

          <div className="flex items-center gap-3">
            {user && (
              <div className="hidden items-center gap-2 sm:flex">
                <StatusBadge tone="info">{getRoleLabel(user)}</StatusBadge>
                <span className="text-sm font-medium text-aarogen-ink">{user.full_name}</span>
              </div>
            )}
            <Link
              to="/login"
              className="text-xs font-medium text-aarogen-muted hover:text-aarogen-blue sm:hidden"
            >
              Account
            </Link>
            <Button variant="outline" size="sm" onClick={handleLogout}>
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span>Sign Out</span>
            </Button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-7xl gap-6 px-4 py-6 sm:px-6">
        <aside className="hidden w-64 shrink-0 lg:block">
          <div className="sticky top-22 rounded-xl border border-aarogen-border bg-aarogen-surface p-4 shadow-sm">
            {navContent}
          </div>
        </aside>

        {mobileMenuOpen && (
          <div className="fixed inset-0 z-40 flex lg:hidden" role="dialog" aria-modal="true"
            aria-label={portalTitle + " navigation"} onKeyDown={menuKey}>
            <div
              className="fixed inset-0 bg-aarogen-navy/40"
              onClick={() => setMobileMenuOpen(false)}
              aria-hidden="true"
            />
            <div className="relative z-50 w-72 max-w-[80vw] overflow-y-auto bg-aarogen-surface p-5 shadow-xl">
              <div className="mb-5 flex flex-row-reverse items-center justify-between">
                <button
                  ref={close}
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  aria-label="Close navigation menu"
                  className="rounded-lg p-1.5 text-aarogen-muted hover:bg-aarogen-surface-muted"
                >
                  <X className="h-5 w-5" />
                </button>
                <BrandLogo to="/" />
              </div>
              {navContent}
            </div>
          </div>
        )}

        <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 space-y-6">
          <React.Fragment key={user?.id}>{children}</React.Fragment>
        </main>
      </div>
    </div>
  );
}
