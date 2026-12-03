"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { Mail, ShieldAlert } from "lucide-react";

export function PrintingMessagesView() {
  const [messageText, setMessageText] = useState("");
  const [fileError, setFileError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  function handleAttachment(e: React.ChangeEvent<HTMLInputElement>) {
    setFileError(null);
    const file = e.target.files?.[0];
    if (!file) return;
    if (!["application/pdf", "image/png", "image/jpeg"].includes(file.type)) {
      setFileError("Only PDF, PNG, or JPEG job clarification attachments are allowed.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setFileError("Attachment exceeds the 5 MB security limit.");
    }
  }

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (!messageText.trim()) return;
    setNotice(
      "Message validated locally. Sending organization job messages requires POST /api/v1/printing-partners/messages."
    );
  }

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Organization Communication"
        subtitle="Clarify print specifications and dispatch updates with authorized laboratory staff."
        currentPage="Communication"
      />

      <UnavailableBanner
        title="Printing Partner Messaging APIs Pending"
        detail="Conversations are strictly restricted to authorized job participants and prevent cross-organization access."
        requirement="GET / POST /api/v1/printing-partners/messages"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <EmptyState
            title="No Conversations Yet"
            description="Authorized print job discussions will appear here once messaging APIs are connected."
          />
        </section>

        <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <Mail className="w-4 h-4 text-[#087E8B]" />
            Compose Job Clarification
          </div>
          <textarea
            rows={3}
            required
            value={messageText}
            onChange={(e) => setMessageText(e.target.value)}
            placeholder="Write print specification or delivery clarification..."
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <div>
            <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={handleAttachment} className="text-xs" />
            {fileError && (
              <p className="text-xs text-rose-700 mt-1 flex items-center gap-1">
                <ShieldAlert className="w-3.5 h-3.5" /> {fileError}
              </p>
            )}
          </div>
          {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
          >
            Validate Message
          </button>
        </form>
      </div>
    </div>
  );
}
