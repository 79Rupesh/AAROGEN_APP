import React, { useRef, useState } from "react";
import { plausibleEmail } from "@/lib/auth/accountInput";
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
  const pending = useRef(false);

  if (isAuthenticated && user) {
    return <Navigate to={getDefaultRouteForUser(user)} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (pending.current) return;
    setError(null);

    if (!plausibleEmail(email)) {
      setError("Enter a valid email address.");
      return;
    }
    const length = Array.from(fullName.trim()).length;
    if (length < 2 || length > 255) {
      setError("Enter a full name of 2 to 255 characters.");
      return;
    }
    if (Array.from(phone.trim()).length > 32) {
      setError("Enter a phone number of up to 32 characters.");
      return;
    }
    const passwordLength = Array.from(password).length;
    if (passwordLength < 8 || passwordLength > 128) {
      setError("Enter a password of 8 to 128 characters.");
      return;
    }
    pending.current = true;
    setSubmitting(true);
    try {
      const result = await register(email.trim(), password, fullName.trim(), phone.trim(), accountType);
      if (!result.success) {
        setError(result.error || "Registration failed.");
        return;
      }
      navigate(result.user ? getDefaultRouteForUser(result.user) : "/login", { replace: true });
    } catch {
      setError("Registration could not be confirmed. Check your connection and sign in if already registered.");
    } finally {
      pending.current = false;
      setSubmitting(false);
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
