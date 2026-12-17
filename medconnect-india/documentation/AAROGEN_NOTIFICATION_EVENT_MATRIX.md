# Notification event and recipient design | phase 1

This pre-implementation mapping is a design. Execution coverage is recorded separately in the ANDROID-006 test report. All sources are inside the isolated FastAPI booking service. Every read, read-state mutation and delivery must check the current account and scope again. All references leaving the server are opaque.

| Authoritative source | Transition | Recipients and route |
|---|---|---|
| booking_sandbox.events and bookings | Confirm, change schedule, cancel, check-in, collect, missed or failed visit | Owning patient to bookings, named site desk and delegated administrator to branch work, verified owner to exceptions |
| Confirmed booking or doctor appointment | Configured lead before the current start, superseded schedules suppressed | Owning patient to bookings or appointments |
| home_visit | Assignment, changed schedule and custody | Current assigned collector only, visit workspace |
| branch_work_handoffs, samples and test_results | Accepted processing or verification, receipt, review and QC work | Current named processor or credentialed assigned reviewer, staff workspace with workstation warning |
| correction_inbox | Revision changes | Assigned processor and assigned reviewer, no clinical action from a notice |
| diagnostic_reports and version_notice | First signed release, correction, withdrawal and identity hold | Patient and currently authorized Doctor within the specific grant scope, refreshed report history |
| consent_grants | Request, approve, reject or revoke | Patient and requesting Doctor, status only on termination |
| clinical_prescriptions | Issued including a signed successor | Owning patient to prescriptions |
| doctor_appointments | Confirm, reschedule or cancel | Booking patient and scheduled Doctor to appointments |
| laboratory_branches, branch_memberships and reagent_items | Branch decision, staffing change or configured inventory alert | Current verified owner, permitted branch administrator for staffing |
| Pending administrative and desk tasks | Actual booking, check-in or branch workflow event | Assigned branch only, no invented daily tasks |

No alert is a care instruction, sign-off or substitute for professional recall escalation. Do not attach result values, patient identifiers, practitioner notes, contact details or URLs. Provider submission is separate from the durable in-app event.
