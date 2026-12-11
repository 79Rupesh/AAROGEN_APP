"use client";

import { X } from "lucide-react";
import { PatientIdRecoveryForm } from "./PatientIdRecoveryForm";

interface PatientIdRecoveryModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function PatientIdRecoveryModal({ isOpen, onClose }: PatientIdRecoveryModalProps) {
  if (!isOpen) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
      <section role="dialog" aria-modal="true" aria-labelledby="recovery-title"
        className="max-h-[90vh] w-full max-w-md overflow-auto rounded-2xl bg-white p-6 shadow-xl">
        <div className="mb-5 flex items-center justify-between gap-3">
          <h2 id="recovery-title" className="text-xl font-bold">Recover Permanent Patient ID</h2>
          <button type="button" aria-label="Close recovery" onClick={onClose}><X className="h-5 w-5" /></button>
        </div>
        <PatientIdRecoveryForm>
          <button type="button" onClick={onClose} className="w-full rounded-lg bg-[#102B4E] px-4 py-2 text-white">Done</button>
        </PatientIdRecoveryForm>
      </section>
    </div>
  );
}
