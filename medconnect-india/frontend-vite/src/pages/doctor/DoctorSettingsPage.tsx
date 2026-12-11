import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, Lock, LogOut, RefreshCw, ShieldAlert, Unlock, Upload } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { DoctorOverview } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { computeDoctorKeyPopMac } from "@/lib/crypto/reportCrypto";
import {
  createDoctorVault,
  exportVaultJson,
  importVaultJson,
  isDoctorVaultUnlocked,
  loadDoctorVaultFromStorage,
  lockDoctorVault,
  saveDoctorVaultToStorage,
  selectVaultOwner,
  unlockDoctorVault,
  type EncryptedVaultEnvelope,
} from "@/lib/crypto/keystore";

export function DoctorSettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [overview, setOverview] = useState<DoctorOverview | null>(null);
  const [nmc, setNmc] = useState("");
  const [specialization, setSpecialization] = useState("");
  const [clinicName, setClinicName] = useState("");
  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [storedVault, setStoredVault] = useState<EncryptedVaultEnvelope | null>(null);
  const [unlocked, setUnlocked] = useState<boolean>(() => isDoctorVaultUnlocked());
  const [passphrase, setPassphrase] = useState("");
  const [keyBusy, setKeyBusy] = useState(false);
  const [keyMsg, setKeyMsg] = useState<string | null>(null);
  const [keyErr, setKeyErr] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const ov = await apiFetch<DoctorOverview>(endpoints.doctors.overview);
      setOverview(ov);
      setNmc(ov.nmc_number || "");
      setSpecialization(ov.specialization || "");
      setClinicName(ov.clinic_name || "");
      if (ov.user_id) {
        selectVaultOwner(ov.user_id);
        setStoredVault(loadDoctorVaultFromStorage());
        setUnlocked(isDoctorVaultUnlocked());
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load doctor profile.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setProfileMsg(null);
    setError(null);
    try {
      const res = await apiFetch<{ verification_notice?: string }>(endpoints.doctors.profileEnroll, {
        method: "POST",
        body: JSON.stringify({
          nmc_number: nmc.trim(),
          specialization: specialization.trim(),
          clinic_name: clinicName.trim(),
        }),
      });
      setProfileMsg(
        res.verification_notice ||
          "Profile updated. Verification remains pending until external NMC/HPR review."
      );
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save doctor profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleEnrollOrRotateKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!overview?.user_id && !user?.id) return;
    const actorId = overview?.user_id || user!.id;
    setKeyBusy(true);
    setKeyErr(null);
    setKeyMsg(null);
    try {
      selectVaultOwner(actorId);
      const { envelope, privateKey } = await createDoctorVault(passphrase);
      try {
        const ch = await apiFetch<{
          challenge_id: string;
          server_ephemeral_public_key_b64: string;
          challenge_nonce_b64: string;
        }>(endpoints.doctors.keyChallenge, {
          method: "POST",
          body: JSON.stringify({ public_key_b64: envelope.publicKey }),
        });

        const popMac = computeDoctorKeyPopMac(
          privateKey,
          ch.server_ephemeral_public_key_b64,
          actorId,
          envelope.publicKey,
          ch.challenge_nonce_b64
        );

        await apiFetch(endpoints.doctors.keyEnroll, {
          method: "POST",
          body: JSON.stringify({
            public_key_b64: envelope.publicKey,
            challenge_id: ch.challenge_id,
            pop_mac_b64: popMac,
          }),
        });
      } finally {
        privateKey.fill(0);
      }

      saveDoctorVaultToStorage(envelope);
      setStoredVault(envelope);
      setUnlocked(true);
      setPassphrase("");
      setKeyMsg("Doctor X25519 key enrolled via Proof-of-Possession and stored encrypted locally.");
      await loadOverview();
    } catch (err) {
      setKeyErr(err instanceof Error ? err.message : "Failed to enroll X25519 key.");
    } finally {
      setKeyBusy(false);
    }
  };

  const handleUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storedVault) return;
    setKeyBusy(true);
    setKeyErr(null);
    setKeyMsg(null);
    try {
      const { privateKey } = await unlockDoctorVault(passphrase, storedVault, {
        expectedPublicKey: overview?.encryption_key?.public_key_b64,
        keyStatus: overview?.encryption_key?.status,
      });
      privateKey.fill(0);
      setPassphrase("");
      setUnlocked(true);
      setKeyMsg("Doctor keystore unlocked in volatile memory.");
    } catch (err) {
      setKeyErr(err instanceof Error ? err.message : "Failed to unlock doctor keystore.");
    } finally {
      setKeyBusy(false);
    }
  };

  const handleRevokeBackendKey = async () => {
    setKeyBusy(true);
    setKeyErr(null);
    setKeyMsg(null);
    try {
      await apiFetch(endpoints.doctors.keyRevoke, { method: "POST" });
      lockDoctorVault();
      setUnlocked(false);
      setKeyMsg("Active doctor X25519 key revoked on the backend.");
      await loadOverview();
    } catch (err) {
      setKeyErr(err instanceof Error ? err.message : "Failed to revoke doctor key.");
    } finally {
      setKeyBusy(false);
    }
  };

  const handleExportBackup = () => {
    if (!storedVault) return;
    const blob = new Blob([exportVaultJson(storedVault)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aarogen_doctor_keystore_backup.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleRestoreBackup = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !overview?.user_id) return;
    try {
      const text = await file.text();
      const imported = importVaultJson(text);
      selectVaultOwner(overview.user_id);
      saveDoctorVaultToStorage(imported);
      setStoredVault(imported);
      setUnlocked(false);
      setKeyErr(null);
      setKeyMsg("Encrypted doctor backup imported. Enter your passphrase to unlock.");
    } catch (err) {
      setKeyErr(err instanceof Error ? err.message : "Invalid doctor keystore backup.");
    }
  };

  if (loading) return <LoadingState message="Loading doctor profile and security settings..." />;
  if (error) return <ErrorState message={error} onRetry={loadOverview} />;

  return (
    <div className="space-y-6">
      <Card
        title="Doctor Registration &amp; Clinic Profile"
        subtitle="Updating professional registration resets verification until external NMC/HPR review"
      >
        {profileMsg && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            {profileMsg}
          </div>
        )}
        <div className="mb-4 flex items-center gap-2">
          <StatusBadge tone={overview?.is_doctor_verified ? "success" : "warning"}>
            {overview?.is_doctor_verified ? "Verified Clinician" : "Unverified (Pending NMC/HPR)"}
          </StatusBadge>
        </div>

        <form onSubmit={handleProfileSave} className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="doc-nmc" className="block text-xs font-semibold text-aarogen-navy">
              NMC / HPR Registration Number
            </label>
            <input
              id="doc-nmc"
              type="text"
              value={nmc}
              onChange={(e) => setNmc(e.target.value)}
              required
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="doc-spec" className="block text-xs font-semibold text-aarogen-navy">
              Specialization
            </label>
            <input
              id="doc-spec"
              type="text"
              value={specialization}
              onChange={(e) => setSpecialization(e.target.value)}
              required
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label htmlFor="doc-clinic" className="block text-xs font-semibold text-aarogen-navy">
              Clinic / Hospital Name
            </label>
            <input
              id="doc-clinic"
              type="text"
              value={clinicName}
              onChange={(e) => setClinicName(e.target.value)}
              required
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" isLoading={savingProfile}>
              Save Profile (Triggers Re-Verification)
            </Button>
          </div>
        </form>
      </Card>

      <Card
        title="Doctor X25519 Encryption Key &amp; Proof-of-Possession"
        subtitle="Used to receive re-encrypted patient report capsules without exposing private keys"
      >
        <div className="space-y-4 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone={unlocked ? "success" : storedVault ? "warning" : "neutral"}>
              {unlocked ? "Keystore Unlocked" : storedVault ? "Keystore Locked" : "No Local Keystore"}
            </StatusBadge>
            <StatusBadge tone={overview?.encryption_key?.status === "ACTIVE" ? "info" : "neutral"}>
              {overview?.encryption_key
                ? `Backend Key v${overview.encryption_key.key_version} (${overview.encryption_key.status})`
                : "No Enrolled Backend Key"}
            </StatusBadge>
          </div>

          {keyErr && <ErrorState message={keyErr} />}
          {keyMsg && (
            <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-emerald-900">
              {keyMsg}
            </div>
          )}

          <form
            onSubmit={storedVault && !unlocked ? handleUnlock : handleEnrollOrRotateKey}
            className="space-y-3"
          >
            <div>
              <label htmlFor="doc-keystore-pass" className="block font-semibold text-aarogen-navy">
                {storedVault && !unlocked
                  ? "Doctor Keystore Passphrase (Unlock)"
                  : "Passphrase (Enroll / Rotate X25519 Key, min 8 chars)"}
              </label>
              <input
                id="doc-keystore-pass"
                type="password"
                value={passphrase}
                onChange={(e) => setPassphrase(e.target.value)}
                className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {storedVault && !unlocked ? (
                <Button type="submit" size="sm" isLoading={keyBusy} disabled={!passphrase}>
                  <Unlock className="h-4 w-4" aria-hidden="true" />
                  <span>Unlock Keystore</span>
                </Button>
              ) : (
                <Button type="submit" size="sm" isLoading={keyBusy} disabled={passphrase.length < 8}>
                  <RefreshCw className="h-4 w-4" aria-hidden="true" />
                  <span>{overview?.encryption_key ? "Rotate Key (PoP)" : "Enroll Key (PoP)"}</span>
                </Button>
              )}

              {unlocked && (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    lockDoctorVault();
                    setUnlocked(false);
                    setKeyMsg("Doctor keystore locked.");
                  }}
                >
                  <Lock className="h-4 w-4" aria-hidden="true" />
                  <span>Lock Keystore</span>
                </Button>
              )}

              {storedVault && (
                <Button type="button" size="sm" variant="outline" onClick={handleExportBackup}>
                  <Download className="h-4 w-4" aria-hidden="true" />
                  <span>Export Backup</span>
                </Button>
              )}

              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-aarogen-border bg-white px-3 py-1.5 font-medium hover:bg-aarogen-surface-muted">
                <Upload className="h-4 w-4" aria-hidden="true" />
                <span>Restore Backup</span>
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={handleRestoreBackup}
                  className="sr-only"
                />
              </label>

              {overview?.encryption_key?.status === "ACTIVE" && (
                <Button type="button" size="sm" variant="danger" onClick={handleRevokeBackendKey}>
                  <ShieldAlert className="h-4 w-4" aria-hidden="true" />
                  <span>Revoke Active Key</span>
                </Button>
              )}
            </div>
          </form>
        </div>
      </Card>

      <Card title="Session Security" subtitle="HttpOnly cookie + CSRF session protection">
        <div className="flex flex-wrap items-center justify-between gap-4 text-xs">
          <p className="text-aarogen-muted">
            Active sessions are protected by HttpOnly cookies, CSRF tokens, and a 15-minute
            inactivity guard.
          </p>
          <Button
            variant="danger"
            size="sm"
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
            <span>Sign Out Now</span>
          </Button>
        </div>
      </Card>
    </div>
  );
}
