/**
 * Canonical API paths implemented by the AAROGEN FastAPI & NestJS backends.
 * Production routes are mounted under /api/v1 via the Vite dev proxy or reverse proxy.
 * Unmounted sandbox routes (PHR-001, VAULT-002, BRANCH-002) are explicitly separated
 * under phrSandboxPlanned and must handle 404/501 gracefully without fabricating data.
 */
export const endpoints = {
  health: "/health",
  auth: {
    login: "/auth/login",
    logout: "/auth/logout",
    me: "/auth/me",
    register: "/auth/register",
    refresh: "/auth/refresh",
    passwordResetRequest: "/auth/password-reset/request",
    passwordResetConfirm: "/auth/password-reset/confirm",
  },
  patients: {
    profile: "/patients/me/profile",
    card: "/patients/card",
    reports: "/patients/me/reports",
    encryptedReport: (reportId: string) => `/patients/reports/${reportId}/encrypted`,
    medicalHistory: "/patients/me/medical-history",
    testOrders: "/patients/me/test-orders",
    bills: "/patients/me/bills",
    bookingCatalog: (laboratoryId: string) => `/patients/me/booking/${laboratoryId}`,
    bookTests: (laboratoryId: string) => `/patients/me/booking/${laboratoryId}`,
    sharingLaboratories: "/patients/sharing-laboratories",
    publicKey: "/patients/me/public-key",
    lookup: "/patients/lookup",
    qrResolve: "/patients/qr/resolve",
    otpRequest: "/patients/otp/request",
    otpVerify: "/patients/otp/verify",
    register: "/patients/register",
    recover: "/patients/recover",
    labPatients: (laboratoryId: string) => `/patients/${laboratoryId}/patients`,
  },
  consent: {
    create: "/consent",
    me: "/consent/me",
    history: "/consent/me/history",
    approve: (consentId: string) => `/consent/${consentId}/approve`,
    reject: (consentId: string) => `/consent/${consentId}/reject`,
    revoke: (consentId: string) => `/consent/${consentId}/revoke`,
    capsules: (consentId: string) => `/consent/${consentId}/capsules`,
  },
  doctors: {
    overview: "/doctors/me",
    profileEnroll: "/doctors/profile/enroll",
    keyChallenge: "/doctors/encryption-key/challenge",
    keyEnroll: "/doctors/encryption-key",
    keyRevoke: "/doctors/encryption-key/revoke",
    laboratories: "/doctors/laboratories",
    consentRequests: "/doctors/consent-requests",
    patients: "/doctors/patients",
    reports: "/doctors/reports",
    encryptedReport: (reportId: string) => `/doctors/reports/${reportId}/encrypted`,
    reportCapsule: (reportId: string) => `/doctors/reports/${reportId}/capsule`,
    notifications: "/doctors/notifications",
    clinicalEntries: "/doctors/clinical-entries",
    consentCatalog: (consentId: string) => `/doctors/consents/${consentId}/catalog`,
    testOrders: "/doctors/test-orders",
    consultations: "/doctors/consultations",
    consultation: (id: string) => `/doctors/consultations/${id}`,
    consultationFinalize: (id: string) => `/doctors/consultations/${id}/finalize`,
    consultationAmend: (id: string) => `/doctors/consultations/${id}/amend`,
    consultationDiscard: (id: string) => `/doctors/consultations/${id}/discard`,
    signingKeys: "/doctors/signing-keys",
    signingKeyChallenge: "/doctors/signing-keys/challenge",
    signingKeyEnroll: "/doctors/signing-keys/enroll",
    prescriptions: "/doctors/prescriptions",
    prescriptionPrepareIssue: (id: string) => `/doctors/prescriptions/${id}/prepare-issue`,
    prescriptionIssue: (id: string) => `/doctors/prescriptions/${id}/issue`,
    prescriptionAmend: (id: string) => `/doctors/prescriptions/${id}/amend`,
    prescriptionPdf: (id: string) => `/doctors/prescriptions/${id}/pdf`,
    availability: "/doctors/availability",
    appointments: "/doctors/appointments",
  },
  patientClinical: {
    consultations: "/patients/me/consultations",
    prescriptions: "/patients/me/prescriptions",
    prescriptionPdf: (id: string) => `/patients/me/prescriptions/${id}/pdf`,
    appointments: "/patients/me/appointments",
    bookAppointment: "/appointments/doctors",
    cancelAppointment: (id: string) => `/appointments/doctors/${id}/cancel`,
    rescheduleAppointment: (id: string) => `/appointments/doctors/${id}/reschedule`,
    verifyPrescription: (code: string) => `/prescriptions/verify/${encodeURIComponent(code)}`,
  },
  laboratories: {
    list: "/laboratories",
    dashboardSummary: (laboratoryId: string) => `/laboratories/${laboratoryId}/dashboard-summary`,
    catalog: (laboratoryId: string) => `/laboratories/${laboratoryId}/catalog`,
    catalogProfiles: (laboratoryId: string) => `/laboratories/${laboratoryId}/catalog/profiles`,
    catalogRate: (laboratoryId: string, itemId: string) =>
      `/laboratories/${laboratoryId}/catalog/${itemId}`,
    members: (laboratoryId: string) => `/laboratories/${laboratoryId}/members`,
    member: (laboratoryId: string, userId: string) =>
      `/laboratories/${laboratoryId}/members/${userId}`,
    orders: (laboratoryId: string) => `/laboratories/${laboratoryId}/orders`,
    samples: (laboratoryId: string, page = 1) =>
      `/laboratories/${laboratoryId}/samples?page=${page}`,
    worklist: (laboratoryId: string, page = 1) =>
      `/laboratories/${laboratoryId}/worklist?page=${page}`,
    collectSample: (laboratoryId: string, barcode: string) =>
      `/laboratories/${laboratoryId}/samples/${encodeURIComponent(barcode)}/collect`,
    receiveSample: (laboratoryId: string, barcode: string) =>
      `/laboratories/${laboratoryId}/samples/${encodeURIComponent(barcode)}/receive`,
    rejectSample: (laboratoryId: string, barcode: string) =>
      `/laboratories/${laboratoryId}/samples/${encodeURIComponent(barcode)}/reject`,
    ingestResult: (laboratoryId: string) => `/laboratories/${laboratoryId}/results/ingest`,
    reviewResult: (laboratoryId: string) => `/laboratories/${laboratoryId}/results/review`,
    verifyResult: (laboratoryId: string) => `/laboratories/${laboratoryId}/results/verify`,
    clearResultDraft: (laboratoryId: string, resultId: string) =>
      `/laboratories/${laboratoryId}/results/${resultId}/clear-draft`,
    orderRecipient: (laboratoryId: string, orderId: string) =>
      `/laboratories/${laboratoryId}/orders/${orderId}/recipient`,
    orderEntry: (laboratoryId: string, orderId: string) =>
      `/laboratories/${laboratoryId}/orders/${orderId}/entry`,
    verifiedPdf: (laboratoryId: string, orderId: string) =>
      `/laboratories/${laboratoryId}/orders/${orderId}/verified-pdf`,
    signReport: (laboratoryId: string) => `/laboratories/${laboratoryId}/reports/sign`,
    enrollSigningKey: (laboratoryId: string) =>
      `/laboratories/${laboratoryId}/signing-keys/enroll`,
    revokeSigningKey: (laboratoryId: string, keyId: string) =>
      `/laboratories/${laboratoryId}/signing-keys/${keyId}/revoke`,
    billing: (laboratoryId: string) => `/laboratories/${laboratoryId}/billing`,
    createInvoice: (laboratoryId: string) => `/laboratories/${laboratoryId}/billing/invoices`,
    recordPayment: (laboratoryId: string, invoiceId: string) =>
      `/laboratories/${laboratoryId}/billing/invoices/${invoiceId}/payments`,
    cancelInvoice: (laboratoryId: string, invoiceId: string) =>
      `/laboratories/${laboratoryId}/billing/invoices/${invoiceId}/cancel`,
    collections: (laboratoryId: string) => `/laboratories/${laboratoryId}/billing/collections`,
    expenses: (laboratoryId: string) => `/laboratories/${laboratoryId}/billing/expenses`,
    releasedReports: (laboratoryId: string) => `/laboratories/${laboratoryId}/released-reports`,
    criticalAlerts: (laboratoryId: string) => `/laboratories/${laboratoryId}/critical-alerts`,
    acknowledgeAlert: (laboratoryId: string, alertId: string) =>
      `/laboratories/${laboratoryId}/critical-alerts/${alertId}/acknowledge`,
    operations: (laboratoryId: string, day: string, page = 1) =>
      `/laboratories/${laboratoryId}/operations?day=${encodeURIComponent(day)}&page=${page}`,
    reagents: (laboratoryId: string) => `/laboratories/${laboratoryId}/reagents`,
    reagentLots: (laboratoryId: string, reagentId: string) =>
      `/laboratories/${laboratoryId}/reagents/${reagentId}/lots`,
    consumeReagent: (laboratoryId: string) => `/laboratories/${laboratoryId}/reagents/consume`,
    resources: (laboratoryId: string) => `/laboratories/${laboratoryId}/resources`,
    qcLots: (laboratoryId: string) => `/laboratories/${laboratoryId}/qc/lots`,
    qcRuns: (laboratoryId: string) => `/laboratories/${laboratoryId}/qc/runs`,
    qcLotRuns: (laboratoryId: string, lotId: string) =>
      `/laboratories/${laboratoryId}/qc/lots/${lotId}/runs`,
  },
  /**
   * Documented PHR-001 & VAULT-002 sandbox endpoints (backend/app/phr/app.py & documents.py).
   * Not mounted in the production FastAPI router yet; UI must handle 404/501 gracefully.
   */
  phrSandboxPlanned: {
    documents: (patientId: string) => `/phr/patients/${patientId}/documents`,
    timeline: (patientId: string) => `/phr/patients/${patientId}/timeline`,
    recordDetail: (patientId: string, recordId: string) =>
      `/phr/patients/${patientId}/records/${recordId}`,
    uploadDocument: (patientId: string) => `/phr/patients/${patientId}/documents/upload`,
    downloadGrant: (patientId: string, documentId: string) =>
      `/phr/patients/${patientId}/documents/${documentId}/download-authorization`,
    downloadDocument: (patientId: string, documentId: string) =>
      `/phr/patients/${patientId}/documents/${documentId}/download`,
    accessHistory: (patientId: string) => `/phr/patients/${patientId}/access-history`,
  },
  /**
   * Documented BRANCH-002 / BRANCH-003 sandbox endpoints (backend/app/branch_sandbox/app.py).
   * Not mounted in the production FastAPI router yet; UI handles 404/403/501 gracefully.
   */
  branchSandbox: {
    branches: (laboratoryId: string) => `/sandbox/laboratories/${laboratoryId}/branches`,
    assignedBranches: (laboratoryId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/assigned`,
    updateBranch: (laboratoryId: string, branchId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}`,
    verifySite: (laboratoryId: string, branchId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}/verify-site`,
    activateBranch: (laboratoryId: string, branchId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}/activate`,
    deactivateBranch: (laboratoryId: string, branchId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}/deactivate`,
    branchAuditHistory: (laboratoryId: string, branchId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}/audit-history`,
    branchHandoffs: (laboratoryId: string, branchId: string) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}/handoffs`,
    revokePathologistAssignment: (
      laboratoryId: string,
      branchId: string,
      assignmentId: string
    ) =>
      `/sandbox/laboratories/${laboratoryId}/branches/${branchId}/pathologist-assignments/${assignmentId}/revoke`,
    resolveLegacyAttribution: (laboratoryId: string, recordOriginId: string) =>
      `/sandbox/laboratories/${laboratoryId}/legacy-attributions/${recordOriginId}/resolve`,
  },
  finance: {
    myPaymentOrders: "/finance/patients/me/payment-orders",
    myRefunds: "/finance/patients/me/refunds",
    requestPatientRefund: (invoiceId: string) => `/finance/patients/me/invoices/${invoiceId}/refunds`,
    createPaymentOrder: (invoiceId: string) => `/finance/invoices/${invoiceId}/payment-orders`,
    verifyPaymentOrder: (orderId: string) => `/finance/payment-orders/${orderId}/verify`,
    requestRefund: (invoiceId: string) => `/finance/invoices/${invoiceId}/refunds`,
    reviewRefund: (refundId: string) => `/finance/refunds/${refundId}/review`,
    approveRefund: (refundId: string) => `/finance/refunds/${refundId}/approve`,
    invoices: (laboratoryId: string) => `/finance/laboratories/${laboratoryId}/invoices`,
    refunds: (laboratoryId: string) => `/finance/laboratories/${laboratoryId}/refunds`,
    settlements: (laboratoryId: string) => `/finance/laboratories/${laboratoryId}/settlements`,
    reconciliationExceptions: (laboratoryId: string) =>
      `/finance/laboratories/${laboratoryId}/reconciliation-exceptions`,
    resolveReconciliationException: (laboratoryId: string, exceptionId: string) =>
      `/finance/laboratories/${laboratoryId}/reconciliation-exceptions/${exceptionId}/resolve`,
    ledger: (laboratoryId: string) => `/finance/laboratories/${laboratoryId}/ledger`,
    importSettlement: (laboratoryId: string) => `/finance/laboratories/${laboratoryId}/settlements/import`,
    resolveDiscrepancy: (laboratoryId: string, itemId: string) =>
      `/finance/laboratories/${laboratoryId}/settlements/items/${itemId}/resolve`,
    summary: (laboratoryId: string) => `/finance/laboratories/${laboratoryId}/summary`,
    receipt: (invoiceId: string) => `/finance/invoices/${invoiceId}/receipt`,
  },
  admin: {
    overview: "/admin/overview",
    labApplications: "/admin/laboratories/applications",
    decideLabApplication: (applicationId: string) =>
      `/admin/laboratories/applications/${applicationId}/decide`,
    branchApplications: "/admin/branches/applications",
    decideBranchApplication: (applicationId: string) =>
      `/admin/branches/applications/${applicationId}/decide`,
    doctorApplications: "/admin/doctors/applications",
    decideDoctorApplication: (applicationId: string) =>
      `/admin/doctors/applications/${applicationId}/decide`,
    users: "/admin/users",
    updateUserStatus: (userId: string) => `/admin/users/${userId}/status`,
    revokeUserSessions: (userId: string) => `/admin/users/${userId}/revoke-sessions`,
    grants: "/admin/grants",
    revokeGrant: (grantId: string) => `/admin/grants/${grantId}/revoke`,
    financeOverview: "/admin/finance/overview",
    supportTickets: "/admin/support/tickets",
    resolveSupportTicket: (ticketId: string) => `/admin/support/tickets/${ticketId}/resolve`,
    privacyRequests: "/admin/privacy/requests",
    decidePrivacyRequest: (requestId: string) => `/admin/privacy/requests/${requestId}/decide`,
    securityEvents: "/admin/security/events",
    audit: "/admin/audit",
    systemHealth: "/admin/system/health",
    exportSummaryCsv: "/admin/export/summary.csv",
  },
} as const;
