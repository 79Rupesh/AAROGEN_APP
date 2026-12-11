"use client";

import React, { useEffect, useState } from "react";
import { computeDoctorKeyPopMac, uint8ArrayToBase64 } from "@/lib/crypto";
import {
  createDoctorVault,
  EncryptedVaultEnvelope,
  getActiveDoctorPrivateKey,
  loadDoctorVaultFromStorage,
  lockDoctorVault,
  stageDoctorVault,
  confirmDoctorVault,
  unlockDoctorVault,
} from "@/lib/keystore";
import { doctorService } from "../services/doctor.service";
import { StatusBadge } from "@/components/ui";
import { Ban, KeyRound, Lock, RotateCw, ShieldCheck, Unlock } from "lucide-react";
import type { DoctorOverview } from "../types/doctor.types";

export function DoctorVaultPanel({
  overview,
  onChanged,
}: {
  overview: DoctorOverview | null;
  onChanged?: () => void;
}) {
  const [doctorVault, setDoctorVault] = useState<EncryptedVaultEnvelope | null>(null);
  const [vaultUnlocked, setVaultUnlocked] = useState(false);
  const [passphrase, setPassphrase] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    const saved = loadDoctorVaultFromStorage();
    if (saved) {
      setDoctorVault(saved);
      setVaultUnlocked(getActiveDoctorPrivateKey() !== null);
    }
  }, []);

  async function handleCreateOrRotate(e: React.FormEvent) {
    e.preventDefault();
    if (!overview) return;
    if (passphrase.length < 8) {
      setMsg({ type: "error", text: "Passphrase must be at least 8 characters long." });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      const { envelope, privateKey, publicKey } = await createDoctorVault(passphrase);
      stageDoctorVault(overview.user_id, envelope);

      const pubB64 = uint8ArrayToBase64(publicKey);
      const ch = await doctorService.createKeyChallenge(pubB64);
      const popMacB64 = await computeDoctorKeyPopMac(
        privateKey,
        ch.server_ephemeral_public_key_b64,
        overview.user_id,
        pubB64,
        ch.challenge_nonce_b64
      );
      const enrolled = await doctorService.enrollEncryptionKey({
        public_key_b64: pubB64,
        challenge_id: ch.challenge_id,
        pop_mac_b64: popMacB64,
      });
      confirmDoctorVault(overview.user_id, pubB64);
      setDoctorVault(envelope);
      setVaultUnlocked(true);

      setPassphrase("");
      setMsg({
        type: "success",
        text: `X25519 key v${enrolled.key_version} enrolled with Proof-of-Possession (${enrolled.key_fingerprint}).`,
      });
      onChanged?.();
    } catch (err: unknown) {
      lockDoctorVault();
      setVaultUnlocked(false);
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Key enrollment failed." });
    } finally {
      setBusy(false);
    }
  }

  async function handleUnlock(e: React.FormEvent) {
    e.preventDefault();
    if (!doctorVault) return;
    setMsg(null);
    try {
      await unlockDoctorVault(passphrase, doctorVault);
      setVaultUnlocked(true);
      setPassphrase("");
      setMsg({ type: "success", text: "Doctor cryptographic vault unlocked in active browser memory." });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Incorrect vault passphrase." });
    }
  }

  function handleLock() {
    lockDoctorVault();
    setVaultUnlocked(false);
    setMsg({ type: "success", text: "Doctor vault locked. Private key purged from browser memory." });
  }

  async function handleRevoke() {
    setBusy(true);
    setMsg(null);
    try {
      const data = await doctorService.revokeEncryptionKey();
      handleLock();
      setMsg({ type: "success", text: data.message });
      onChanged?.();
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Key revocation failed." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
            <KeyRound className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-bold text-[#123D50]">Doctor X25519 Encryption Key &amp; Vault</h3>
              <StatusBadge
                label={vaultUnlocked ? "Vault Unlocked" : doctorVault ? "Vault Locked" : "Not Initialized"}
                tone={vaultUnlocked ? "success" : doctorVault ? "warning" : "neutral"}
              />
              {overview?.encryption_key && (
                <StatusBadge
                  label={`Key v${overview.encryption_key.key_version} (${overview.encryption_key.status})`}
                  tone="info"
                />
              )}
            </div>
            <p className="text-xs text-[#647782] mt-1">
              Required to decrypt patient-shared PDFs using Proof-of-Possession X25519 key capsules. Private key never leaves browser memory unencrypted.
            </p>
            {overview?.encryption_key && (
              <p className="text-[11px] font-mono text-[#123D50] mt-1">
                Fingerprint: {overview.encryption_key.key_fingerprint}
              </p>
            )}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {vaultUnlocked && (
            <button
              type="button"
              onClick={handleLock}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[#F3F8FA] hover:bg-slate-200/70 border border-slate-200 text-xs font-semibold text-[#123D50]"
            >
              <Lock className="w-3.5 h-3.5" />
              Lock Vault
            </button>
          )}
          {overview?.encryption_key && (
            <button
              type="button"
              onClick={handleRevoke}
              disabled={busy}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 border border-rose-200 text-xs font-semibold text-rose-800 disabled:opacity-50"
            >
              <Ban className="w-3.5 h-3.5" />
              Revoke Active Key
            </button>
          )}
        </div>
      </div>

      {msg && (
        <div
          className={`p-3 rounded-xl text-xs border ${
            msg.type === "success"
              ? "bg-emerald-50 border-emerald-200 text-emerald-900"
              : "bg-rose-50 border-rose-200 text-rose-900"
          }`}
        >
          {msg.text}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {doctorVault && !vaultUnlocked && (
          <form onSubmit={handleUnlock} className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2.5">
            <div className="text-xs font-bold text-[#123D50] flex items-center gap-1.5">
              <Unlock className="w-3.5 h-3.5 text-[#087E8B]" />
              Unlock Existing Vault
            </div>
            <div className="flex gap-2">
              <input
                type="password"
                required
                value={passphrase}
                onChange={(e) => setPassphrase(e.target.value)}
                placeholder="Enter vault passphrase"
                className="flex-1 px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs text-[#172B36]"
              />
              <button
                type="submit"
                className="px-3.5 py-2 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
              >
                Unlock
              </button>
            </div>
          </form>
        )}

        <form onSubmit={handleCreateOrRotate} className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2.5">
          <div className="text-xs font-bold text-[#123D50] flex items-center gap-1.5">
            <RotateCw className="w-3.5 h-3.5 text-[#087E8B]" />
            {overview?.encryption_key ? "Rotate X25519 Key (PoP)" : "Enroll New X25519 Key (PoP)"}
          </div>
          <div className="flex gap-2">
            <input
              type="password"
              required
              minLength={8}
              value={passphrase}
              onChange={(e) => setPassphrase(e.target.value)}
              placeholder="New vault passphrase (min 8 chars)"
              className="flex-1 px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs text-[#172B36]"
            />
            <button
              type="submit"
              disabled={busy || !overview?.is_doctor}
              className="inline-flex items-center gap-1 px-3.5 py-2 rounded-lg bg-[#123D50] hover:bg-[#0D2F3F] disabled:opacity-50 text-white text-xs font-semibold"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              {busy ? "Enrolling..." : overview?.encryption_key ? "Rotate" : "Enroll"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
