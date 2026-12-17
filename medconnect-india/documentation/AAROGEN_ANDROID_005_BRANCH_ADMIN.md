# ANDROID-005 | Branch administration

The branch database maps an active LAB_ADMIN lab membership to an explicitly approved BRANCH_ADMIN branch assignment. The workspace also needs the current WORKLIST and VOID decisions. An owner cannot pick this role by changing the client type. A dual-role lab manager selects separate cards. The server rechecks each requested operation. An inactive site cannot be selected for staff work.

The dashboard uses the selected site's status, published counts if the profile grant permits, roster if ROSTER_ROUTINE is allowed, branch invoices and dispatch metadata. Authorized users can assign existing routine staff, propose a named time-limited PROCESS or VERIFY task or accept an incoming one. The server enforces destination, order, staff and scope. Administrative voids require an unpaid zero-paid invoice, reason and expected revision. See [billing](AAROGEN_ANDROID_005_BILLING.md).

An administrative grant does not confer receptionist PAY or an unrestricted sample queue. A daily queue, alert inbox and order totals require separately authorized aggregate data. The handoff view is bounded and does not reveal case results. Verify the role split with apps/android/test/lab005_test.dart and the HTTP boundaries in backend/tests/lab002_acceptance.py.
