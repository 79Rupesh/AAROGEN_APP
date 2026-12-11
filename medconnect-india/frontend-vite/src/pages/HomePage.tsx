import { Link, Navigate } from "react-router-dom";
import { ArrowRight, FileCheck2, ShieldCheck, Stethoscope, TestTube2 } from "lucide-react";
import { useAuth } from "@/lib/auth/AuthContext";
import { getDefaultRouteForUser } from "@/lib/auth/navigation";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

export function HomePage() {
  const { isAuthenticated, user } = useAuth();

  if (isAuthenticated && user) {
    return <Navigate to={getDefaultRouteForUser(user)} replace />;
  }

  return (
    <div className="min-h-screen bg-aarogen-bg text-aarogen-ink">
      <header className="border-b border-aarogen-border bg-aarogen-surface">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <BrandLogo to="/" />
          <div className="flex items-center gap-3">
            <Link to="/login">
              <Button variant="outline" size="sm">
                Sign In
              </Button>
            </Link>
            <Link to="/register">
              <Button size="sm">Create Account</Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-10 px-4 py-12 sm:px-6">
        <section className="rounded-2xl bg-gradient-to-br from-aarogen-deep-navy to-aarogen-blue p-8 text-white shadow-md sm:p-12">
          <p className="text-xs font-semibold uppercase tracking-widest text-aarogen-cyan">
            AAROGEN Healthcare Platform · React + Vite Foundation
          </p>
          <h1 className="mt-3 max-w-2xl text-3xl font-bold tracking-tight sm:text-4xl">
            Unified Longitudinal Health Records &amp; Diagnostic Operations
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-relaxed text-sky-100">
            Securely connect patients, doctors, and diagnostic laboratories around a single
            permanent 14-digit Health ID, explicit patient consent, and verified clinical records.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/login">
              <Button variant="secondary" size="lg">
                <span>Sign In to Portal</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </Link>
            <Link to="/register">
              <Button
                variant="outline"
                size="lg"
                className="border-white/30 bg-white/10 text-white hover:bg-white/20"
              >
                Register Patient / Doctor
              </Button>
            </Link>
          </div>
        </section>

        <section className="grid gap-6 md:grid-cols-3">
          <Card
            title="Patient Portal"
            subtitle="Permanent 14-digit Health ID & PHR"
          >
            <div className="space-y-3 text-xs text-aarogen-muted">
              <ShieldCheck className="h-6 w-6 text-aarogen-blue" aria-hidden="true" />
              <p>
                Access your digital health card, verified lab reports, longitudinal medical
                timeline, and granular doctor consent controls.
              </p>
            </div>
          </Card>

          <Card
            title="Doctor Portal"
            subtitle="Consent-gated clinical access"
          >
            <div className="space-y-3 text-xs text-aarogen-muted">
              <Stethoscope className="h-6 w-6 text-aarogen-cyan" aria-hidden="true" />
              <p>
                Search patients by Health ID, request record access with explicit consent, issue
                prescriptions, and review verified diagnostic reports.
              </p>
            </div>
          </Card>

          <Card
            title="Laboratory Portal"
            subtitle="Role-aware diagnostic workbench"
          >
            <div className="space-y-3 text-xs text-aarogen-muted">
              <TestTube2 className="h-6 w-6 text-aarogen-green" aria-hidden="true" />
              <p>
                Dedicated workflows for Lab Owners, Branch Admins, Receptionists, Technicians,
                Phlebotomists, and Pathologist sign-off.
              </p>
            </div>
          </Card>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-aarogen-border pt-6 text-xs text-aarogen-muted">
          <span className="inline-flex items-center gap-1.5">
            <FileCheck2 className="h-4 w-4 text-aarogen-green" aria-hidden="true" />
            HttpOnly Cookie + CSRF Session Architecture
          </span>
          <span>AAROGEN · WEB-001 React + TypeScript + Vite</span>
        </footer>
      </main>
    </div>
  );
}
