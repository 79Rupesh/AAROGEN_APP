import React, { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "@/lib/auth/AuthContext";
import { getDefaultRouteForUser } from "@/lib/auth/navigation";
import type { AccountType } from "@/lib/api/types";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

export function RegisterPage() {
  const { register, isAuthenticated, user } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [accountType, setAccountType] = useState<AccountType>("PATIENT");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated && user) {
    return <Navigate to={getDefaultRouteForUser(user)} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!fullName.trim() || !email.trim() || password.length < 8) {
      setError("Please provide your full name, a valid email, and a password of at least 8 characters.");
      return;
    }

    setSubmitting(true);
    const result = await register(email, password, fullName, phone, accountType);
    setSubmitting(false);

    if (!result.success) {
      setError(result.error || "Registration failed.");
      return;
    }

    if (result.user) {
      navigate(getDefaultRouteForUser(result.user), { replace: true });
    } else {
      navigate("/login", { replace: true });
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-aarogen-bg px-4 py-10">
      <div className="mb-6">
        <BrandLogo to="/" />
      </div>

      <Card
        title="Create AAROGEN Account"
        subtitle="Register as a Patient, Doctor, or Laboratory Staff member"
        className="w-full max-w-md"
      >
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && (
            <div
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800"
            >
              {error}
            </div>
          )}

          <div>
            <label htmlFor="reg-type" className="block text-xs font-semibold text-aarogen-navy">
              Account Type
            </label>
            <select
              id="reg-type"
              value={accountType}
              onChange={(e) => setAccountType(e.target.value as AccountType)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
            >
              <option value="PATIENT">Patient</option>
              <option value="DOCTOR">Doctor</option>
              <option value="STAFF">Laboratory Staff</option>
            </select>
          </div>

          <div>
            <label htmlFor="reg-name" className="block text-xs font-semibold text-aarogen-navy">
              Full Name
            </label>
            <input
              id="reg-name"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-email" className="block text-xs font-semibold text-aarogen-navy">
              Email Address
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-phone" className="block text-xs font-semibold text-aarogen-navy">
              Mobile Number (Optional)
            </label>
            <input
              id="reg-phone"
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-password" className="block text-xs font-semibold text-aarogen-navy">
              Password (min 8 characters)
            </label>
            <input
              id="reg-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm text-aarogen-ink focus:border-aarogen-blue focus:outline-none"
            />
          </div>

          <Button type="submit" isLoading={submitting} className="w-full">
            Create Account
          </Button>

          <p className="text-center text-xs text-aarogen-muted">
            Already registered?{" "}
            <Link to="/login" className="font-semibold text-aarogen-blue hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </Card>
    </div>
  );
}
