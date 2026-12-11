# Laboratory workflow

Patient intake links the central UUID to the tenant's local MRN. A booking captures the test and price. Billing issues an invoice and records collections. Staff collect a barcoded sample; rejection and recollection preserve the original specimen link. Results capture values, units and the selected reference interval. Technician review precedes pathologist verification. The signing endpoint verifies the digest-bound signature and records a versioned encrypted report and patient key capsule.

The existing signing transaction also completes the order and records release or amendment. A separately scheduled release and delivery workflow, branch-specific appointments and full deployment-specific QC sign-off require further implementation or acceptance. See [clinical integration test](../backend/tests/test_clinical_core.py) and [delivery history](LIMS_DELIVERY.md).
