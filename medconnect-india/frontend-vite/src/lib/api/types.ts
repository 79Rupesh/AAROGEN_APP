export type AccountType = "PATIENT" | "DOCTOR" | "STAFF";

export type LabRole =
  | "LAB_ADMIN"
  | "BRANCH_ADMIN"
  | "RECEPTIONIST"
  | "TECHNICIAN"
  | "PHLEBOTOMIST"
  | "PATHOLOGIST";

export interface LaboratoryMembership {
  laboratory_id: string;
  laboratory_name: string;
  laboratory_code: string;
  branch_id?: string | null;
  branch_name?: string | null;
  role: LabRole | string;
  is_active: boolean;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone_number?: string;
  account_type?: AccountType;
  is_active: boolean;
  is_platform_admin: boolean;
  is_doctor?: boolean;
  is_doctor_verified?: boolean;
  global_patient_id?: string | null;
  patient_public_key?: string | null;
  doctor_public_key?: string | null;
  demo_reports_enabled?: boolean;
  memberships: LaboratoryMembership[];
}

export interface PatientProfile {
  id?: string;
  full_name: string;
  email?: string;
  phone_number?: string | null;
  date_of_birth?: string | null;
  gender?: string | null;
  blood_group?: string | null;
  address?: string | null;
  emergency_contact?: string | null;
  global_patient_id?: string | null;
}

export interface PatientCardQrPayload {
  v: number;
  type: string;
  pid: string;
  issuer: string;
}

export interface PatientCard {
  permanent_patient_id?: string | null;
  global_patient_id?: string | null;
  full_name: string;
  date_of_birth?: string | null;
  gender?: string | null;
  phone_number?: string | null;
  email?: string | null;
  blood_group?: string | null;
  qr_payload?: PatientCardQrPayload | Record<string, unknown> | string | null;
  card_status?: string | null;
  card_issued_at?: string | null;
  issued_at?: string | null;
}

export type RecordVerificationStatus =
  | "VERIFIED"
  | "UNVERIFIED"
  | "PENDING"
  | "REJECTED"
  | "AMENDED";

export type RecordSourceType =
  | "PHR"
  | "LAB"
  | "DOCTOR"
  | "HOSPITAL"
  | "IMAGING"
  | "PATIENT_UPLOAD";

export type TimelineCategory =
  | "ALL"
  | "LAB_REPORT"
  | "CONSULTATION"
  | "PRESCRIPTION"
  | "DIAGNOSIS"
  | "HOSPITAL_DOCUMENT"
  | "IMAGING"
  | "VACCINATION"
  | "PATIENT_UPLOAD";

export interface PatientReportSummary {
  lifecycle?: string;
  version?: number;
  latest_version?: number;
  id?: string;
  report_id?: string;
  report_number?: string;
  title?: string;
  test_name?: string;
  test_title?: string;
  laboratory_id?: string;
  tenant_id?: string;
  laboratory_name?: string;
  branch_name?: string | null;
  order_id?: string;
  order_date?: string | null;
  status?: string;
  verification_status?: RecordVerificationStatus;
  pathologist_name?: string | null;
  signed_at?: string | null;
  reported_at?: string | null;
  created_at?: string;
  has_patient_capsule?: boolean;
  is_encrypted?: boolean;
  is_amended?: boolean;
}

export interface MedicalTimelineItem {
  id: string;
  source_type: RecordSourceType;
  category?: TimelineCategory;
  source_name: string;
  title: string;
  summary?: string;
  recorded_at: string;
  verification_status: RecordVerificationStatus;
  document_count?: number;
  document_id?: string | null;
}

export interface ClinicalEntry {
  id: string;
  entry_type?: string;
  doctor?: string;
  patient?: string;
  doctor_name?: string;
  provider_name?: string;
  diagnosis?: string | null;
  clinical_notes?: string | null;
  medications?: Array<{
    name: string;
    dosage?: string;
    frequency?: string;
    duration?: string;
  }>;
  details?: {
    kind?: string;
    diagnosis?: string | null;
    notes?: string | null;
    clinical_notes?: string | null;
    medications?: Array<{
      name: string;
      dosage?: string;
      frequency?: string;
      duration?: string;
    }>;
  };
  created_at: string;
  verification_status?: RecordVerificationStatus;
  document_id?: string | null;
}

export interface PrescriptionSummary {
  id: string;
  doctor_name: string;
  provider_name?: string;
  diagnosis?: string;
  clinical_notes?: string;
  medications: Array<{
    name: string;
    dosage: string;
    frequency: string;
    duration?: string;
  }>;
  issued_at: string;
  verification_status: RecordVerificationStatus;
  document_id?: string | null;
}

export interface MedicalDocumentSummary {
  id: string;
  file_name: string;
  mime_type: string;
  document_type?: string;
  source_type: RecordSourceType;
  uploaded_at: string;
  verification_status: RecordVerificationStatus;
  size_bytes?: number;
}

export interface DownloadGrantResponse {
  token: string;
  expires_in: number;
}

export interface ConsentRecord {
  id: string;
  doctor_id?: string;
  requesting_doctor_user_id?: string | null;
  doctor_name?: string;
  requesting_doctor_name?: string | null;
  doctor_email?: string;
  laboratory_id?: string;
  laboratory_name?: string;
  disclosing_lab_name?: string;
  requesting_lab_name?: string | null;
  purpose?: string;
  scope: string;
  status: "PENDING" | "ACTIVE" | "APPROVED" | "REJECTED" | "REVOKED" | "EXPIRED" | string;
  requested_at?: string;
  created_at?: string;
  expires_at?: string | null;
  approved_at?: string | null;
  revoked_at?: string | null;
  rejected_at?: string | null;
}

export interface ConsentAccessEvent {
  id: string;
  actor_name?: string;
  actor_role?: string;
  action?: string;
  event_type?: string;
  resource_type?: string;
  occurred_at?: string;
  created_at?: string;
  details?: Record<string, unknown>;
}

export interface PatientTestOrder {
  id: string;
  order_number?: string;
  laboratory_id?: string;
  laboratory_name?: string;
  status?: string;
  order_status?: string;
  sample_status?: string;
  specimen_type?: string;
  created_at: string;
  booked_items?: Array<{ code: string; name?: string; price?: number }>;
  total_amount?: number;
}

export interface PatientBill {
  id: string;
  invoice_number?: string;
  laboratory_name?: string;
  amount?: number;
  status: string;
  created_at: string;
}

export interface BookingCatalogItem {
  code: string;
  name: string;
  price?: number;
  department?: string;
}

export interface DoctorEncryptionKeySummary {
  id: string;
  public_key_b64: string;
  key_fingerprint: string;
  key_version: number;
  status: "ACTIVE" | "ROTATED" | "REVOKED" | string;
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
  encryption_key?: DoctorEncryptionKeySummary | null;
  counts: {
    authorized_patients: number;
    active_consents: number;
    pending_requests: number;
    total_requests: number;
    shared_reports: number;
  };
}

export interface DoctorConsentRequestItem {
  id: string;
  permanent_patient_id: string;
  patient_name: string;
  disclosing_lab_name: string;
  scope: string;
  order_id?: string | null;
  purpose: string;
  status: "PENDING" | "ACTIVE" | "REJECTED" | "REVOKED" | "EXPIRED" | string;
  expires_at: string;
  created_at: string;
}

export interface DoctorAuthorizedPatient {
  global_patient_id: string;
  permanent_patient_id: string;
  full_name: string;
  disclosing_lab_name: string;
  clinical_access: boolean;
  laboratory_id: string;
  consent_id: string;
  scope: string;
  expires_at: string;
}

export interface DoctorReportSummary {
  lifecycle?: string;
  version?: number;
  status?: string;
  latest_version?: number;
  report_id: string;
  order_id: string;
  report_number: string;
  order_number?: string;
  patient_name: string;
  permanent_patient_id?: string | null;
  laboratory_name: string;
  signed_at: string;
  content_sha256: string;
  consent_id: string;
  consent_expires_at: string;
}

export interface LabDashboardSummary {
  catalog: number;
  patients?: number;
  reagents?: number;
  resources?: number;
  qc_lots?: number;
  active_members?: number;
}

export interface LabMember {
  id: string;
  user_id: string;
  full_name?: string;
  email?: string;
  role: LabRole | string;
  is_active: boolean;
  branch_id?: string | null;
  branch_name?: string | null;
}

export interface LabSampleItem {
  id: string;
  barcode: string;
  specimen_type: string;
  status: string;
  rejection_reason?: string | null;
  replaces_sample_id?: string | null;
  order_number: string;
}

export interface LabWorklistItem {
  order_id: string;
  order_number: string;
  barcode: string;
  result_id: string;
  parameter_name: string;
  clinical_value: string;
  unit?: string | null;
  status: string;
}

export interface LabInvoiceItem {
  id: string;
  invoice_number?: string;
  order_id: string;
  order_number?: string;
  lab_mrn?: string;
  subtotal?: number;
  discount?: number;
  tax?: number;
  total?: number;
  paid?: number;
  due?: number;
  total_amount?: number;
  paid_amount?: number;
  cancellation_reason?: string | null;
  status?: string;
  created_at?: string;
}

export interface LabBillingSummary {
  invoices?: LabInvoiceItem[];
  orders?: LabOrderSummary[];
  [key: string]: unknown;
}

export interface LabReleasedReportItem {
  id: string;
  order_id: string;
  order_number?: string;
  version: number;
  status: string;
  signed_at: string;
  amendment_reason?: string | null;
}

export interface LabCriticalAlertItem {
  id: string;
  result_id?: string;
  order_number?: string;
  parameter_name?: string;
  clinical_value?: string;
  acknowledged?: boolean;
  created_at?: string;
}

export interface LabOperationsResponse {
  name: string;
  code: string;
  license?: string;
  audit: Array<{ id: string; created_at: string; event_type: string; actor?: string | null }>;
  tests: Array<{ parameter_code: string; count: number }>;
  totals: { invoices: number; billed: number; discounts: number; tax: number };
}

export interface LabReagentItem {
  id: string;
  name: string;
  code?: string;
  unit?: string;
  quantity?: number;
}

export interface LabResourceItem {
  id: string;
  name: string;
  resource_type?: string;
  status?: string;
}

export interface LabQcLotItem {
  id: string;
  lot_number: string;
  test_code?: string;
  parameter_name?: string;
  mean?: number;
  sd?: number;
  status?: string;
}

export interface LabPatientRecordItem {
  id: string;
  global_patient_id?: string | null;
  permanent_patient_id?: string | null;
  full_name?: string;
  phone_number?: string | null;
  created_at?: string;
}

export interface DoctorClinicalEntryItem {
  id: string;
  doctor: string;
  patient: string;
  created_at: string;
  details: {
    kind: "Consultation" | "Clinical note" | "Diagnosis" | "Prescription";
    complaint?: string;
    findings?: string;
    assessment?: string;
    advice?: string;
    diagnosis?: string;
    code?: string;
    notes?: string;
    medicines?: Array<{
      name: string;
      strength?: string;
      dosage: string;
      frequency: string;
      duration: string;
      instructions?: string;
    }>;
  };
}

export interface DoctorOrderCatalogItem {
  id: string;
  name: string;
  test_code: string;
}

export interface DoctorNotificationItem {
  id: string;
  event_type: string;
  created_at: string;
  details: Record<string, unknown>;
}

export interface LaboratorySummary {
  id: string;
  name: string;
  code: string;
  city?: string;
  state?: string;
  is_active?: boolean;
}

export interface LabTestCatalogItem {
  id: string;
  code: string;
  name: string;
  category?: string;
  price_inr?: number;
  turnaround_hours?: number;
  sample_type?: string;
}

export interface LabOrderSummary {
  id: string;
  order_number?: string;
  patient_name?: string;
  global_patient_id?: string;
  barcode?: string;
  status: string;
  created_at: string;
  tests?: string[];
  amount_inr?: number;
  payment_status?: string;
}

export interface SandboxBranchItem {
  branch_id: string;
  laboratory_id?: string;
  code: string;
  display_name: string;
  status: string;
  site_verified: boolean;
  site_evidence_ref?: string;
  revision: number;
}

export interface SandboxBranchAuditEvent {
  id: string;
  event_type: string;
  actor_user_id: string;
  target_ref: string;
  reason: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface SandboxWorkHandoffItem {
  handoff_id: string;
  record_origin_id: string;
  origin_branch_id: string;
  receiving_branch_id: string;
  assigned_user_id: string;
  purpose: string;
  status: string;
  expires_at?: string | null;
}
