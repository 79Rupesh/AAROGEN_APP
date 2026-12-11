import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, Lock, LogOut, RefreshCw, Unlock, Upload } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { PatientProfile } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import {
  confirmPatientVault,
  createPatientVault,
  exportVaultJson,
  importVaultJson,
  isVaultUnlocked,
  loadVaultFromStorage,
  lockVault,
  saveVaultToStorage,
  selectVaultOwner,
  stagePatientVault,
  unlockPatientVault,
  type EncryptedVaultEnvelope,
} from "@/lib/crypto/keystore";

export function PatientProfilePage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [emergencyContact, setEmergencyContact] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [storedEnvelope, setStoredEnvelope] = useState<EncryptedVaultEnvelope | null>(null);
  const [unlocked, setUnlocked] = useState<boolean>(() => isVaultUnlocked());
  const [passphrase, setPassphrase] = useState("");
  const [keystoreBusy, setKeystoreBusy] = useState(false);
  const [keystoreMsg, setKeystoreMsg] = useState<string | null>(null);
  const [keystoreErr, setKeystoreErr] = useState<string | null>(null);

  useEffect(() => {
    if (user?.id) {
      selectVaultOwner(user.id);
      setStoredEnvelope(loadVaultFromStorage());
      setUnlocked(isVaultUnlocked());
    }
  }, [user?.id]);

  useEffect(() => {
    apiFetch<PatientProfile>(endpoints.patients.profile)
      .then((data) => {
        setProfile(data);
        setPhone(data.phone_number || "");
        setAddress(data.address || "");
        setEmergencyContact(data.emergency_contact || "");
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load patient profile.");
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    setError(null);
    try {
      const updated = await apiFetch<PatientProfile>(endpoints.patients.profile, {
        method: "PUT",
        body: JSON.stringify({
          phone_number: phone.trim() || null,
          address: address.trim() || null,
          emergency_contact: emergencyContact.trim() || null,
        }),
      });
      setProfile(updated);
      setStatusMsg("Contact details updated successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const handleUnlockKeystore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storedEnvelope) return;
    setKeystoreBusy(true);
    setKeystoreErr(null);
    setKeystoreMsg(null);
    try {
      const { privateKey } = await unlockPatientVault(passphrase, storedEnvelope, {
        expectedPublicKey: user?.patient_public_key || undefined,
      });
      privateKey.fill(0);
      setPassphrase("");
      setUnlocked(true);
      setKeystoreMsg("Browser keystore unlocked in volatile memory for this session.");
    } catch (err) {
      setKeystoreErr(err instanceof Error ? err.message : "Unable to unlock keystore.");
    } finally {
      setKeystoreBusy(false);
    }
  };

  const handleCreateOrRotateKeystore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user?.id) return;
    setKeystoreBusy(true);
    setKeystoreErr(null);
    setKeystoreMsg(null);
    try {
      selectVaultOwner(user.id);
      const { envelope, privateKey } = await createPatientVault(passphrase);
      privateKey.fill(0);
      stagePatientVault(user.id, envelope);
      await apiFetch(endpoints.patients.publicKey, {
        method: "PUT",
        body: JSON.stringify({ public_key: envelope.publicKey }),
      });
      confirmPatientVault(user.id, envelope.publicKey);
      saveVaultToStorage(envelope);
      setStoredEnvelope(envelope);
      setUnlocked(true);
      setPassphrase("");
      setKeystoreMsg(
        "New X25519 keypair generated, public key registered with backend, and encrypted envelope saved locally. Download an encrypted JSON backup below — the server never stores your private key or backup."
      );
    } catch (err) {
      setKeystoreErr(
        err instanceof Error ? err.message : "Failed to initialize or rotate X25519 keypair."
      );
    } finally {
      setKeystoreBusy(false);
    }
  };

  const handleLockKeystore = () => {
    lockVault();
    setUnlocked(false);
    setKeystoreErr(null);
    setKeystoreMsg("Keystore locked; in-memory X25519 private key cleared.");
  };

  const handleExportBackup = () => {
    if (!storedEnvelope) return;
    const blob = new Blob([exportVaultJson(storedEnvelope)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aarogen_keystore_backup_${user?.global_patient_id || "patient"}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleRestoreBackup = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !user?.id) return;
    setKeystoreBusy(true);
    setKeystoreErr(null);
    setKeystoreMsg(null);
    try {
      const text = await file.text();
      const imported = importVaultJson(text);
      selectVaultOwner(user.id);
      saveVaultToStorage(imported);
      setStoredEnvelope(imported);
      setUnlocked(false);
      setKeystoreMsg("Encrypted keystore backup imported. Enter your passphrase to unlock it.");
    } catch (err) {
      setKeystoreErr(err instanceof Error ? err.message : "Invalid keystore backup file.");
    } finally {
      setKeystoreBusy(false);
    }
  };

  if (loading) return <LoadingState message="Loading profile and security settings..." />;

  return (
    <div className="space-y-6">
      <Card
        title="Verified Identity"
        subtitle="Core identity fields require the approved identity verification workflow to modify"
      >
        <dl className="grid gap-4 sm:grid-cols-2 text-sm">
          <div>
            <dt className="text-xs text-aarogen-muted">Full Name</dt>
            <dd className="mt-0.5 font-semibold text-aarogen-navy">
              {profile?.full_name || user?.full_name}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-aarogen-muted">Permanent 14-Digit Health ID</dt>
            <dd className="mt-0.5 font-mono font-semibold text-aarogen-blue">
              {profile?.global_patient_id || user?.global_patient_id || "Pending"}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-aarogen-muted">Registered Email</dt>
            <dd className="mt-0.5 text-aarogen-ink">{profile?.email || user?.email}</dd>
          </div>
          <div>
            <dt className="text-xs text-aarogen-muted">Blood Group</dt>
            <dd className="mt-0.5 text-aarogen-ink">{profile?.blood_group || "Not recorded"}</dd>
          </div>
        </dl>
      </Card>

      <Card title="Contact Details" subtitle="Update your reachable phone, address, and emergency contact">
        {error && <ErrorState message={error} />}
        {statusMsg && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            {statusMsg}
          </div>
        )}
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="profile-phone" className="block text-xs font-semibold text-aarogen-navy">
                Phone Number
              </label>
              <input
                id="profile-phone"
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="profile-emergency" className="block text-xs font-semibold text-aarogen-navy">
                Emergency Contact
              </label>
              <input
                id="profile-emergency"
                type="text"
                value={emergencyContact}
                onChange={(e) => setEmergencyContact(e.target.value)}
                className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label htmlFor="profile-address" className="block text-xs font-semibold text-aarogen-navy">
              Residential Address
            </label>
            <input
              id="profile-address"
              type="text"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>
          <Button type="submit" isLoading={saving}>
            Save Contact Details
          </Button>
        </form>
      </Card>

      <Card
        title="Encryption Keystore &amp; Recovery"
        subtitle="Zero-knowledge X25519 browser keystore (PBKDF2-HMAC-SHA256 + AES-256-GCM; private keys never leave your browser)"
      >
        <div className="space-y-4 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone={unlocked ? "success" : storedEnvelope ? "warning" : "neutral"}>
              {unlocked ? "Unlocked in Session Memory" : storedEnvelope ? "Locked (Encrypted Envelope Stored)" : "No Local Keystore"}
            </StatusBadge>
            <StatusBadge tone={user?.patient_public_key ? "info" : "neutral"}>
              {user?.patient_public_key ? "Backend Public Key Registered" : "No Backend Public Key"}
            </StatusBadge>
          </div>

          {keystoreErr && <ErrorState message={keystoreErr} />}
          {keystoreMsg && (
            <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-emerald-900">
              {keystoreMsg}
            </div>
          )}

          <div className="rounded-lg border border-sky-200 bg-sky-50 p-3 text-sky-900">
            <strong>Recovery Notice:</strong> Recovering your 14-digit Health ID via mobile OTP restores your identity only — it cannot recover or reset private encryption keys. Always export an encrypted JSON backup below.
          </div>

          <form
            onSubmit={storedEnvelope && !unlocked ? handleUnlockKeystore : handleCreateOrRotateKeystore}
            className="space-y-3"
          >
            <div>
              <label htmlFor="keystore-passphrase" className="block font-semibold text-aarogen-navy">
                {storedEnvelope && !unlocked
                  ? "Keystore Passphrase (Unlock)"
                  : storedEnvelope
                    ? "New Passphrase (Rotate X25519 Keypair)"
                    : "Create Keystore Passphrase (min 8 characters)"}
              </label>
              <input
                id="keystore-passphrase"
                type="password"
                value={passphrase}
                onChange={(e) => setPassphrase(e.target.value)}
                placeholder="Enter at least 8 characters"
                className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {storedEnvelope && !unlocked ? (
                <Button type="submit" size="sm" isLoading={keystoreBusy} disabled={!passphrase}>
                  <Unlock className="h-4 w-4" aria-hidden="true" />
                  <span>Unlock Keystore</span>
                </Button>
              ) : (
                <Button type="submit" size="sm" isLoading={keystoreBusy} disabled={passphrase.length < 8}>
                  <RefreshCw className="h-4 w-4" aria-hidden="true" />
                  <span>{storedEnvelope ? "Rotate X25519 Keypair" : "Create & Register Keypair"}</span>
                </Button>
              )}

              {unlocked && (
                <Button type="button" variant="outline" size="sm" onClick={handleLockKeystore}>
                  <Lock className="h-4 w-4" aria-hidden="true" />
                  <span>Lock Keystore</span>
                </Button>
              )}

              {storedEnvelope && (
                <Button type="button" variant="outline" size="sm" onClick={handleExportBackup}>
                  <Download className="h-4 w-4" aria-hidden="true" />
                  <span>Export Encrypted Backup (.json)</span>
                </Button>
              )}

              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-aarogen-border bg-white px-3 py-1.5 font-medium text-aarogen-ink hover:bg-aarogen-surface-muted">
                <Upload className="h-4 w-4" aria-hidden="true" />
                <span>Restore Encrypted Backup</span>
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={handleRestoreBackup}
                  className="sr-only"
                />
              </label>
            </div>
          </form>
        </div>
      </Card>

      <Card title="Account Security &amp; Session" subtitle="HttpOnly cookie + CSRF session protection">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1 text-xs">
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-aarogen-green" aria-hidden="true" />
              <span className="font-semibold text-aarogen-navy">Active Authenticated Session</span>
              <StatusBadge tone="success">15-min inactivity guard</StatusBadge>
            </div>
            <p className="text-aarogen-muted">
              Tokens are stored strictly in HttpOnly cookies and never persisted in browser localStorage.
            </p>
          </div>
          <Button variant="danger" size="sm" onClick={() => void handleLogout()}>
            <LogOut className="h-4 w-4" aria-hidden="true" />
            <span>Sign Out Now</span>
          </Button>
        </div>
      </Card>
    </div>
  );
}
