import React, { useRef, useState } from "react";
import { plausibleEmail } from "@/lib/auth/accountInput";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/lib/auth/AuthContext";
import { getDefaultRouteForUser } from "@/lib/auth/navigation";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

export function LoginPage() {
  const { login, isAuthenticated, user, authError, clearAuthError } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const pending = useRef(false);

  if (isAuthenticated && user) {
    const from = (location.state as { from?: string } | null)?.from;
    return <Navigate to={from || getDefaultRouteForUser(user)} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (pending.current) return;
    setError(null);
    clearAuthError();

    if (!email.trim() || !password) {
      setError("Please enter both your email address and password.");
      return;
    }

    if (!plausibleEmail(email)) {
      setError("Enter a valid email address.");
      return;
    }
    pending.current = true;
    setSubmitting(true);
    try {
      const result = await login(email.trim(), password);
      if (!result.success || !result.user) {
        setError(result.error || "Sign-in failed.");
        return;
      }
      navigate(getDefaultRouteForUser(result.user), { replace: true });
    } catch {
      setError("Unable to confirm sign-in. Check your connection and try again.");
    } finally {
      pending.current = false;
      setSubmitting(false);
    }
  };

  const displayError = error || authError;

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-aarogen-bg px-4 py-10">
      <div className="mb-6">
        <BrandLogo to="/" />
      </div>

      <Card
        title="Sign in to AAROGEN"
        subtitle="Authenticated via HttpOnly session cookies and CSRF protection"
        className="w-full max-w-md"
      >
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {displayError && (
            <div
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800"
            >
              {displayError}
            </div>
          )}

          <div>
            <label htmlFor="login-email" className="block text-xs font-semibold text-aarogen-navy">
              Email Address
            </label>
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
              placeholder="name@example.com"
            />
          </div>

          <div>
            <label htmlFor="login-password" className="block text-xs font-semibold text-aarogen-navy">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
              placeholder="Enter your password"
            />
          </div>

          <Button type="submit" isLoading={submitting} className="w-full">
            Sign In
          </Button>

          <p className="text-center text-xs text-aarogen-muted">
            New to AAROGEN?{" "}
            <Link to="/register" className="font-semibold text-aarogen-blue hover:underline">
              Create an account
            </Link>
          </p>
        </form>
      </Card>
    </div>
  );
}
