import type { KeyCapsule } from "@/lib/crypto";

export interface PatientCardData {
  permanent_patient_id: string;
  full_name: string;
  card_status: string;
  card_issued_at?: string | null;
  qr_payload: Record<string, unknown>;
  disclaimer?: string;
}

export interface PatientReportItem {
  report_id: string;
  order_id?: string;
  tenant_id?: string;
  report_number: string;
  test_title: string;
  laboratory_name: string;
  reported_at: string;
  status: string;
  has_patient_capsule: boolean;
}

export interface EncryptedReportBundle {
  report_id: string;
  report_number: string;
  test_title: string;
  laboratory_name: string;
  reported_at: string;
  ciphertext: string;
  nonce: string;
  key_capsule: KeyCapsule;
  content_sha256?: string | null;
  signature_ed25519?: string | null;
  signer_public_key_hex?: string | null;
  metadata_payload?: string | null;
}

export interface DecryptedViewerState {
  reportId: string;
  reportNumber: string;
  testTitle: string;
  labName: string;
  blobUrl: string;
  signatureVerified: boolean;
  sha256Hash: string;
}

export interface ConsentSharedReportItem {
  report_id: string;
  order_id: string;
  report_number: string;
  order_number: string;
  reported_at: string;
  has_doctor_capsule: boolean;
}

export interface PatientConsentItem {
  id: string;
  global_patient_id: string;
  requesting_tenant_id?: string | null;
  requesting_lab_name?: string | null;
  requesting_doctor_user_id?: string | null;
  requesting_doctor_name?: string | null;
  requesting_doctor_verified: boolean;
  requesting_doctor_clinic?: string | null;
  requesting_doctor_public_key_b64?: string | null;
  requesting_doctor_key_fingerprint?: string | null;
  requesting_doctor_key_version?: number | null;
  requesting_doctor_key_id?: string | null;
  requesting_doctor_key_status?: string | null;
  shared_reports?: ConsentSharedReportItem[];
  disclosing_tenant_id: string;
  disclosing_lab_name: string;
  scope: string;
  order_id?: string | null;
  purpose?: string | null;
  status: "PENDING" | "ACTIVE" | "REJECTED" | "REVOKED" | "EXPIRED";
  expires_at: string;
  revoked_at?: string | null;
  rejected_at?: string | null;
  created_at: string;
}

export interface ConsentAuditItem {
  id: string;
  event_type: string;
  created_at: string;
  details: Record<string, unknown>;
}

export interface LaboratorySummary {
  id: string;
  name: string;
  code: string;
  city?: string | null;
  state?: string | null;
  is_active: boolean;
}

export interface ConsentCreatePayload {
  global_patient_id: string;
  requesting_tenant_id: string;
  scope: "SINGLE_ORDER" | "FULL_HISTORY";
  order_id?: string;
  duration_hours: number;
}

export interface PatientNotificationItem {
  id: string;
  category: "REPORT" | "CONSENT" | "SECURITY" | "ACCOUNT";
  title: string;
  description: string;
  timestamp: string;
  read: boolean;
}
