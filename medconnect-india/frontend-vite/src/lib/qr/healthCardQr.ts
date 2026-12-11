import type { PatientCardQrPayload } from "@/lib/api/types";

const ALLOWED_QR_TYPES = new Set([
  "MEDCONNECT_PATIENT_CARD",
  "AAROGEN_PATIENT_CARD",
]);

const FORBIDDEN_QR_KEYS = new Set([
  "token",
  "access_token",
  "refresh_token",
  "private_key",
  "password",
  "secret",
  "medical_records",
  "records",
  "phone_number",
  "email",
  "date_of_birth",
  "dob",
]);

export type QrValidationResult =
  | { valid: true; payload: PatientCardQrPayload; serialized: string }
  | { valid: false; reason: string };

/**
 * Validates backend-issued Digital Health Card QR payloads.
 * Rejects missing, malformed, mismatched, or over-privileged payloads.
 * Never fabricates a fallback QR payload.
 */
export function validateQrPayload(
  rawPayload: unknown,
  expectedPid?: string | null
): QrValidationResult {
  if (rawPayload === null || rawPayload === undefined || rawPayload === "") {
    return { valid: false, reason: "QR payload has not been issued by the backend yet." };
  }

  let parsed: Record<string, unknown>;
  if (typeof rawPayload === "string") {
    try {
      const obj = JSON.parse(rawPayload) as unknown;
      if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
        return { valid: false, reason: "Invalid QR payload: expected a JSON object." };
      }
      parsed = obj as Record<string, unknown>;
    } catch {
      return { valid: false, reason: "Invalid QR payload: malformed JSON." };
    }
  } else if (typeof rawPayload === "object" && !Array.isArray(rawPayload)) {
    parsed = rawPayload as Record<string, unknown>;
  } else {
    return { valid: false, reason: "Invalid QR payload structure." };
  }

  for (const key of Object.keys(parsed)) {
    if (FORBIDDEN_QR_KEYS.has(key.toLowerCase())) {
      return {
        valid: false,
        reason: `Unsafe QR payload rejected: contains forbidden field "${key}".`,
      };
    }
  }

  if (parsed.v !== 1) {
    return { valid: false, reason: "Unsupported QR payload version." };
  }

  if (typeof parsed.type !== "string" || !ALLOWED_QR_TYPES.has(parsed.type)) {
    return { valid: false, reason: "Invalid QR payload type." };
  }

  const pid = typeof parsed.pid === "string" ? parsed.pid.trim().toUpperCase() : "";
  if (!pid || !/^(\d{14}|MC-[A-Z0-9-]{4,})$/.test(pid)) {
    return { valid: false, reason: "Invalid QR payload patient identifier." };
  }

  if (expectedPid && pid !== expectedPid.trim().toUpperCase()) {
    return {
      valid: false,
      reason: "QR payload patient identifier does not match the displayed Health ID.",
    };
  }

  const issuer = typeof parsed.issuer === "string" ? parsed.issuer.trim() : "";
  if (!issuer) {
    return { valid: false, reason: "QR payload missing issuer." };
  }

  const normalized: PatientCardQrPayload = {
    v: 1,
    type: parsed.type,
    pid,
    issuer,
  };

  return {
    valid: true,
    payload: normalized,
    serialized: JSON.stringify(normalized),
  };
}
