export interface DoctorEncryptionKeyInfo {
  id: string;
  public_key_b64: string;
  key_fingerprint: string;
  key_version: number;
  status: string;
}

export interface DoctorOverview {
  user_id: string;
  full_name: string;
  email: string;
  is_doctor: boolean;
  is_doctor_verified: boolean;
  nmc_number?: string | null;
  specialization?: string | null;
  clinic_name?: string | null;
  encryption_key?: DoctorEncryptionKeyInfo | null;
  counts: {
    authorized_patients: number;
    active_consents: number;
    pending_requests: number;
    total_requests: number;
    shared_reports: number;
  };
}

export interface DoctorLabOption {
  id: string;
  name: string;
  code: string;
}

export interface DoctorConsentRequestItem {
  id: string;
  permanent_patient_id: string;
  patient_name: string;
  disclosing_lab_name: string;
  scope: string;
  purpose?: string | null;
  status: string;
  expires_at: string;
  created_at: string;
}

export interface DoctorAuthorizedPatientItem {
  clinical_access: boolean;
  laboratory_id: string;
  global_patient_id: string;
  permanent_patient_id: string;
  full_name: string;
  disclosing_lab_name: string;
  consent_id: string;
  scope: string;
  expires_at: string;
}

export interface DoctorSharedReportItem {
  report_id: string;
  order_id: string;
  report_number: string;
  order_number: string;
  patient_name: string;
  permanent_patient_id?: string | null;
  laboratory_name: string;
  signed_at: string;
  content_sha256: string;
  consent_id: string;
  consent_expires_at: string;
}

export interface DoctorNotificationItem {
  id: string;
  event_type: string;
  created_at: string;
  details: Record<string, unknown>;
}

export interface DoctorVerifiedEnvelope {
  report_number: string;
  test_title: string;
  laboratory_name: string;
  content_sha256: string;
  signature_valid: boolean;
  hash_verified: boolean;
  has_re_encrypted_capsule: boolean;
  decryption_allowed: boolean;
  decryption_blocked_reason?: string | null;
  pdf_blob_url?: string | null;
  reported_at: string;
}

export interface LabCatalogTestItem {
  id: string;
  test_code?: string;
  test_name?: string;
  name?: string;
  category?: string;
  sample_type?: string;
  turnaround_hours?: number;
}
