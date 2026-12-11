import { useEffect, useState } from "react";
import QRCode from "qrcode";
import { Download, Printer, QrCode, ShieldAlert, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { PatientCard } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";
import { validateQrPayload } from "@/lib/qr/healthCardQr";

export function PatientHealthCardPage() {
  const { user } = useAuth();
  const [card, setCard] = useState<PatientCard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string | null>(null);
  const [qrError, setQrError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<PatientCard>(endpoints.patients.card)
      .then(setCard)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load Digital Health Card."))
      .finally(() => setLoading(false));
  }, []);

  const healthId = card?.permanent_patient_id || card?.global_patient_id || user?.global_patient_id || "Not issued";

  useEffect(() => {
    let active = true;
    setQrDataUrl(null);
    setQrError(null);

    if (!card) return;
    if (card.qr_payload === null || card.qr_payload === undefined || card.qr_payload === "") {
      return;
    }

    const expectedPid = healthId !== "Not issued" ? healthId : undefined;
    const validation = validateQrPayload(card.qr_payload, expectedPid);
    if (!validation.valid) {
      setQrError(validation.reason);
      return;
    }

    QRCode.toDataURL(validation.serialized, {
      width: 256,
      margin: 1,
      color: { dark: "#0f172a", light: "#ffffff" },
      errorCorrectionLevel: "M",
    })
      .then((url) => {
        if (active) setQrDataUrl(url);
      })
      .catch(() => {
        if (active) setQrError("Unable to render QR image from backend payload.");
      });

    return () => {
      active = false;
    };
  }, [card, healthId]);

  if (loading) return <LoadingState message="Loading Permanent Health ID & Digital Card..." />;
  if (error) return <ErrorState message={error} />;

  const cardStatus = card?.card_status || (healthId !== "Not issued" ? "ACTIVE" : "PENDING");

  const handleDownloadQr = () => {
    if (!qrDataUrl || healthId === "Not issued") return;
    const a = document.createElement("a");
    a.href = qrDataUrl;
    a.download = `AAROGEN_Card_QR_${healthId}.png`;
    a.click();
  };

  return (
    <div className="space-y-6">
      <Card
        title="Permanent 14-Digit Health ID &amp; Digital Card"
        subtitle="Non-secret patient identifier for diagnostic intake and longitudinal record linking"
        actions={
          <div className="flex flex-wrap items-center gap-2 print:hidden">
            {qrDataUrl && (
              <Button variant="outline" size="sm" onClick={handleDownloadQr}>
                <Download className="h-4 w-4" aria-hidden="true" />
                <span>Download QR</span>
              </Button>
            )}
            <Button variant="outline" size="sm" onClick={() => window.print()}>
              <Printer className="h-4 w-4" aria-hidden="true" />
              <span>Print Card</span>
            </Button>
          </div>
        }
      >
        <div className="grid gap-6 md:grid-cols-[1fr_auto]">
          <div className="rounded-2xl bg-gradient-to-br from-aarogen-deep-navy to-aarogen-blue p-6 text-white shadow-md print:shadow-none">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold uppercase tracking-widest text-aarogen-cyan">
                AAROGEN Health Identity
              </span>
              <StatusBadge tone="success">
                <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                <span>{cardStatus}</span>
              </StatusBadge>
            </div>

            <p className="mt-4 text-xs text-sky-200">Permanent 14-Digit Health ID</p>
            <p className="mt-1 font-mono text-2xl font-bold tracking-wider" data-testid="health-id-value">
              {healthId}
            </p>

            <dl className="mt-6 grid gap-4 sm:grid-cols-2 text-xs">
              <div>
                <dt className="text-sky-200">Patient Name</dt>
                <dd className="mt-0.5 text-sm font-semibold">{card?.full_name || user?.full_name}</dd>
              </div>
              <div>
                <dt className="text-sky-200">Blood Group</dt>
                <dd className="mt-0.5 text-sm font-semibold">{card?.blood_group || "Not recorded"}</dd>
              </div>
              <div>
                <dt className="text-sky-200">Gender / DOB</dt>
                <dd className="mt-0.5">
                  {card?.gender || "—"} {card?.date_of_birth ? `· ${card.date_of_birth}` : ""}
                </dd>
              </div>
              <div>
                <dt className="text-sky-200">Contact</dt>
                <dd className="mt-0.5">{card?.phone_number || user?.phone_number || user?.email}</dd>
              </div>
            </dl>
          </div>

          <div className="flex flex-col items-center justify-center rounded-xl border border-aarogen-border bg-aarogen-surface-muted p-5 text-center md:w-60">
            {qrDataUrl ? (
              <img
                src={qrDataUrl}
                alt={`Scannable Digital Health Card QR code for Health ID ${healthId}`}
                className="h-40 w-40 rounded-lg border border-aarogen-border bg-white p-1"
              />
            ) : (
              <QrCode className="h-20 w-20 text-aarogen-deep-navy" aria-hidden="true" />
            )}

            <p className="mt-3 text-xs font-semibold text-aarogen-navy">Intake QR Reference</p>

            {qrError ? (
              <p
                role="alert"
                className="mt-1 flex items-center justify-center gap-1 text-[11px] font-medium text-red-700"
              >
                <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span>{qrError}</span>
              </p>
            ) : (
              <p className="mt-1 text-[11px] text-aarogen-muted" role="status">
                {qrDataUrl
                  ? "Resolved by authorized staff via /patients/qr/resolve (opaque reference only; no medical records or secrets)."
                  : "QR payload has not been issued by the backend yet."}
              </p>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
}
