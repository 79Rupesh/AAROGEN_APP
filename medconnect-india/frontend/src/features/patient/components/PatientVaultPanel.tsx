"use client";

import React, { useEffect, useState } from "react";
import {
  createPatientVault,
  EncryptedVaultEnvelope,
  exportVaultJson,
  importVaultJson,
  isVaultUnlocked,
  loadVaultFromStorage,
  lockVault,
  saveVaultToStorage,
  sameVaultKey,
  unlockPatientVault,
} from "@/lib/keystore";
import { uint8ArrayToBase64 } from "@/lib/crypto";
import { useAuth } from "@/lib/auth-context";
import { patientService } from "../services/patient.service";
import { StatusBadge } from "@/components/ui";
import { Download, KeyRound, Lock, ShieldCheck, Unlock, Upload } from "lucide-react";

export function PatientVaultPanel({
  onVaultStatusChange,
  compact = false,
}: {
  onVaultStatusChange?: (unlocked: boolean) => void;
  compact?: boolean;
}) {
  const { user } = useAuth();
  const [imported, setImported] = useState<EncryptedVaultEnvelope | null>(null);
  const [vaultEnvelope, setVaultEnvelope] = useState<EncryptedVaultEnvelope | null>(null);
  const [unlocked, setUnlocked] = useState(false);
  const [modalMode, setModalMode] = useState<"NONE" | "CREATE" | "UNLOCK">("NONE");
  const [passphrase, setPassphrase] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const saved = loadVaultFromStorage();
    setVaultEnvelope(saved);
    const isOpen = isVaultUnlocked();
    setUnlocked(isOpen);
  }, []);

  async function handleCreateVault(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!passphrase || passphrase.length < 8) {
      setError("Vault passphrase must be at least 8 characters long.");
      return;
    }
    setBusy(true);
    try {
      const { envelope, publicKey } = await createPatientVault(passphrase);
      saveVaultToStorage(envelope);
      setVaultEnvelope(envelope);
      setUnlocked(true);
      onVaultStatusChange?.(true);
      await patientService.registerPublicKey(uint8ArrayToBase64(publicKey));
      setModalMode("NONE");
      setPassphrase("");
      setMessage("X25519 cryptographic vault created and public key registered.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to initialize patient vault.");
    } finally {
      setBusy(false);
    }
  }

  async function handleUnlockVault(e: React.FormEvent) {
    e.preventDefault();
    const target = imported ?? vaultEnvelope;
    if (!target) return;
    setError(null);
    setBusy(true);
    try {
      await unlockPatientVault(passphrase, target);
      if (imported && user?.patient_public_key && sameVaultKey(target.publicKey, user.patient_public_key) &&
          (!vaultEnvelope || sameVaultKey(target.publicKey, vaultEnvelope.publicKey))) {
        saveVaultToStorage(target);
        setVaultEnvelope(target);
      }
      setImported(null);
      setUnlocked(true);
      onVaultStatusChange?.(true);
      setModalMode("NONE");
      setPassphrase("");
      setMessage("Vault unlocked in active browser memory. Private key is never stored in plaintext.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Incorrect passphrase or corrupted vault envelope.");
    } finally {
      setBusy(false);
    }
  }

  function handleLock() {
    lockVault();
    setUnlocked(false);
    onVaultStatusChange?.(false);
    setMessage("Vault locked. Private key purged from browser memory.");
  }

  function handleExport() {
    if (!vaultEnvelope) return;
    const blob = new Blob([exportVaultJson(vaultEnvelope)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aarogen-vault-backup-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function handleImport(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      try {
        const env = importVaultJson(String(ev.target?.result || ""));
        setImported(env);
        setModalMode("UNLOCK");
        setError(null);
        setMessage("Encrypted vault backup imported. Enter your passphrase to unlock.");
      } catch {
        setError("Invalid encrypted vault backup file.");
      }
    };
    reader.readAsText(file);
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#E1EEF4] text-[#123D50] flex items-center justify-center shrink-0">
            <KeyRound className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-bold text-[#123D50]">Zero-Knowledge Decryption Vault</h3>
              <StatusBadge
                label={unlocked ? "Unlocked in Memory" : vaultEnvelope ? "Locked" : "Not Initialized"}
                tone={unlocked ? "success" : vaultEnvelope ? "warning" : "neutral"}
              />
            </div>
            {!compact && (
              <p className="text-xs text-[#647782] mt-1">
                X25519 private key stays encrypted with PBKDF2-SHA256 + AES-256-GCM. Only the encrypted envelope is persisted.
              </p>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {!vaultEnvelope && !unlocked && user?.patient_public_key ? (
            <span className="text-xs text-slate-700">Restore your encrypted vault backup to open existing reports.</span>
          ) : !vaultEnvelope && !unlocked ? (
            <button
              type="button"
              onClick={() => {
                setModalMode("CREATE");
                setError(null);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] transition-colors"
            >
              <ShieldCheck className="w-4 h-4" />
              Create Vault
            </button>
          ) : unlocked ? (
            <button
              type="button"
              onClick={handleLock}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold text-[#172B36] bg-[#F3F8FA] hover:bg-slate-200/70 border border-slate-200 transition-colors"
            >
              <Lock className="w-4 h-4" />
              Lock Vault
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setModalMode("UNLOCK");
                setImported(null);
                setError(null);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] transition-colors"
            >
              <Unlock className="w-4 h-4" />
              Unlock Vault
            </button>
          )}

          {vaultEnvelope && (
            <button
              type="button"
              onClick={handleExport}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold text-[#123D50] bg-white hover:bg-[#F3F8FA] border border-slate-200 transition-colors"
            >
              <Download className="w-3.5 h-3.5" />
              Backup
            </button>
          )}

          <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold text-[#123D50] bg-white hover:bg-[#F3F8FA] border border-slate-200 cursor-pointer transition-colors">
            <Upload className="w-3.5 h-3.5" />
            Restore
            <input type="file" accept=".json,application/json" onChange={handleImport} className="hidden" />
          </label>
        </div>
      </div>

      {message && (
        <div className="px-3.5 py-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
          {message}
        </div>
      )}
      {error && (
        <div className="px-3.5 py-2.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
          {error}
        </div>
      )}

      {modalMode !== "NONE" && (
        <form
          onSubmit={modalMode === "CREATE" ? handleCreateVault : handleUnlockVault}
          className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-3"
        >
          <div className="text-xs font-bold text-[#123D50]">
            {modalMode === "CREATE"
              ? "Create New X25519 Key Vault (Minimum 8 Characters)"
              : "Unlock Your Encrypted Key Vault"}
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="password"
              required
              minLength={8}
              value={passphrase}
              onChange={(e) => setPassphrase(e.target.value)}
              placeholder="Enter vault passphrase"
              className="flex-1 px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm text-[#172B36] focus:outline-none focus:ring-2 focus:ring-[#087E8B]"
            />
            <button
              type="submit"
              disabled={busy}
              className="px-4 py-2 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
            >
              {busy ? "Processing..." : modalMode === "CREATE" ? "Initialize & Register Key" : "Unlock"}
            </button>
            <button
              type="button"
              onClick={() => {
                setModalMode("NONE");
                setImported(null);
                setPassphrase("");
              }}
              className="px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-[#172B36]"
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
