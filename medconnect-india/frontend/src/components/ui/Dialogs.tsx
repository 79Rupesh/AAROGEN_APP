"use client";

import React from "react";
import { X, CheckCircle2, AlertCircle } from "lucide-react";

export function ResponsiveModal({
  open,
  title,
  onClose,
  maxWidth = "max-w-lg",
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  maxWidth?: string;
  children: React.ReactNode;
}) {
  if (!open) return null;
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="fixed inset-0 z-50 bg-[#123D50]/50 backdrop-blur-[1px] flex items-center justify-center p-4"
    >
      <div className={`bg-white ${maxWidth} w-full rounded-2xl border border-slate-200 shadow-xl overflow-hidden max-h-[90vh] flex flex-col`}>
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between gap-3">
          <h3 className="text-base font-bold text-[#172B36]">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="p-1.5 rounded-lg text-[#647782] hover:text-[#172B36] hover:bg-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-6 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmationDialog({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  destructive = false,
  busy = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  destructive?: boolean;
  busy?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return (
    <ResponsiveModal open={open} title={title} onClose={onCancel} maxWidth="max-w-md">
      <div className="space-y-5">
        <p className="text-sm text-[#647782] leading-relaxed">{message}</p>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={onCancel}
            className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-[#172B36] hover:bg-slate-50 min-h-[40px]"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={onConfirm}
            className={`px-4 py-2 rounded-xl text-xs font-semibold text-white min-h-[40px] ${
              destructive ? "bg-rose-600 hover:bg-rose-700" : "bg-[#087E8B] hover:bg-[#0B5F70]"
            }`}
          >
            {busy ? "Processing..." : confirmLabel}
          </button>
        </div>
      </div>
    </ResponsiveModal>
  );
}

export function ToastAlert({
  type,
  text,
  onDismiss,
}: {
  type: "success" | "error";
  text: string;
  onDismiss?: () => void;
}) {
  return (
    <div
      role="alert"
      className={`p-4 rounded-xl border text-xs sm:text-sm font-medium flex items-center justify-between gap-3 ${
        type === "success"
          ? "bg-emerald-50 border-emerald-200 text-emerald-900"
          : "bg-rose-50 border-rose-200 text-rose-900"
      }`}
    >
      <div className="flex items-center gap-2.5">
        {type === "success" ? (
          <CheckCircle2 className="w-4 h-4 text-emerald-700 shrink-0" />
        ) : (
          <AlertCircle className="w-4 h-4 text-rose-700 shrink-0" />
        )}
        <span>{text}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss message"
          className="p-1 rounded hover:bg-black/5"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  );
}
