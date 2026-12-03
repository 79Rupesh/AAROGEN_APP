"use client";

import React, { useEffect, useState } from "react";
import QRCode from "qrcode";
import { Check, Copy, Download, Printer, QrCode, ShieldCheck } from "lucide-react";

export interface DigitalPatientCardProps {
  permanentPatientId: string;
  fullName: string;
  cardStatus?: string;
  cardIssuedAt?: string;
  qrPayload?: Record<string, unknown>;
  onClose?: () => void;
}

export function DigitalPatientCard({
  permanentPatientId,
  fullName,
  cardStatus = "ACTIVE",
  cardIssuedAt,
  qrPayload,
  onClose,
}: DigitalPatientCardProps) {
  const [qrDataUrl, setQrDataUrl] = useState<string>("");
  const [copied, setCopied] = useState<boolean>(false);

  useEffect(() => {
    async function generateQr() {
      try {
        const payloadString = JSON.stringify(
          qrPayload || {
            v: 1,
            type: "AAROGEN_PATIENT_CARD",
            pid: permanentPatientId,
            issuer: "AAROGEN Digital Health Network",
          }
        );
        const url = await QRCode.toDataURL(payloadString, {
          width: 256,
          margin: 1,
          color: {
            dark: "#0f172a",
            light: "#ffffff",
          },
          errorCorrectionLevel: "M",
        });
        setQrDataUrl(url);
      } catch (err) {
        console.error("Failed to render QR Code:", err);
      }
    }
    if (permanentPatientId) {
      generateQr();
    }
  }, [permanentPatientId, fullName, qrPayload]);

  const copyPatientId = async () => {
    try {
      await navigator.clipboard.writeText(permanentPatientId);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadQr = () => {
    if (!qrDataUrl) return;
    const a = document.createElement("a");
    a.href = qrDataUrl;
    a.download = `AAROGEN_Card_QR_${permanentPatientId}.png`;
    a.click();
  };

  const formattedDate = cardIssuedAt
    ? new Date(cardIssuedAt).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
      })
    : new Date().toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
      });

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-xl overflow-hidden max-w-xl mx-auto">
      {/* Card Header (Deep Medical Blue to Medical Teal) */}
      <div className="bg-gradient-to-r from-[#123D50] to-[#087E8B] p-6 text-white relative">
        <div className="flex justify-between items-start">
          <div>
            <div className="flex items-center space-x-2">
              <span className="w-7 h-7 rounded-lg bg-white/20 flex items-center justify-center font-bold text-white text-base">
                +
              </span>
              <span className="text-xl font-bold tracking-tight">
                AARO<span className="font-light text-sky-200">GEN</span>
              </span>
            </div>
            <p className="text-xs text-sky-100 mt-1 uppercase tracking-wider font-medium">
              National Digital Health Identity Card
            </p>
          </div>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-100 border border-emerald-400/30">
            <ShieldCheck className="w-3.5 h-3.5 mr-1" />
            {cardStatus}
          </span>
        </div>
      </div>

      {/* Card Body */}
      <div className="p-6 space-y-6">
        {/* Main Details & QR Split */}
        <div className="flex flex-col sm:flex-row items-center sm:items-start justify-between gap-6">
          <div className="space-y-4 flex-1 text-center sm:text-left">
            <div>
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Patient Name
              </p>
              <h2 className="text-xl font-bold text-slate-900 mt-0.5">{fullName}</h2>
            </div>

            <div>
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Permanent Patient ID
              </p>
              <div className="mt-1 flex items-center justify-center sm:justify-start space-x-2">
                <code className="px-3 py-1.5 bg-slate-100 border border-slate-300 rounded-lg text-slate-900 font-mono text-xs sm:text-sm font-bold tracking-wide select-all">
                  {permanentPatientId}
                </code>
                <button
                  onClick={copyPatientId}
                  title="Copy Patient ID"
                  className="p-1.5 text-slate-500 hover:text-sky-600 hover:bg-sky-50 rounded-md transition-colors"
                >
                  {copied ? (
                    <Check className="w-4 h-4 text-emerald-600" />
                  ) : (
                    <Copy className="w-4 h-4" />
                  )}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4 pt-1 text-left">
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                  Issued Date
                </p>
                <p className="text-xs font-medium text-slate-700 mt-0.5">{formattedDate}</p>
              </div>
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                  Network Coverage
                </p>
                <p className="text-xs font-medium text-slate-700 mt-0.5">All Partner Labs</p>
              </div>
            </div>
          </div>

          {/* QR Code Container */}
          <div className="flex flex-col items-center">
            <div className="p-2.5 bg-white border-2 border-slate-200 rounded-xl shadow-sm">
              {qrDataUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={qrDataUrl}
                  alt={`QR for ${permanentPatientId}`}
                  className="w-32 h-32 sm:w-36 sm:h-36"
                />
              ) : (
                <div className="w-32 h-32 flex items-center justify-center bg-slate-50 text-slate-400">
                  <QrCode className="w-10 h-10 animate-pulse" />
                </div>
              )}
            </div>
            <span className="text-[10px] text-slate-500 mt-1.5 flex items-center">
              <QrCode className="w-3 h-3 mr-1 text-sky-600" />
              Scan for Clinical Intake
            </span>
          </div>
        </div>

        {/* Security & Consent Notice */}
        <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900 leading-relaxed">
          <span className="font-semibold">Privacy Protection:</span> This card verifies your global
          patient identity across participating laboratories. It does <strong>not</strong> embed
          medical diagnoses or grant unauthenticated access to diagnostic reports. Clinicians must
          request explicit consent.
        </div>

        {/* Card Actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <div className="flex items-center space-x-2">
            <button
              onClick={handleDownloadQr}
              className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
            >
              <Download className="w-3.5 h-3.5 mr-1 text-slate-500" />
              Save QR
            </button>
            <button
              onClick={handlePrint}
              className="inline-flex items-center px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
            >
              <Printer className="w-3.5 h-3.5 mr-1 text-slate-500" />
              Print Card
            </button>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="px-4 py-1.5 text-xs font-semibold text-white bg-slate-800 hover:bg-slate-900 rounded-lg transition-colors"
            >
              Close
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
