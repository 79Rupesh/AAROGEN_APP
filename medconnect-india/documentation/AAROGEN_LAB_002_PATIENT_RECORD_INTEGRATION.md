# LAB-002 · patient record integration

Check-in resolves the central patient UUID and current or legacy Health ID, reuses the active lab registration, records the branch of origin and calls the existing FastAPI order writer. The concurrency test inspected persisted order prices, patient UUID and sample count. Duplicate or ambiguous identities fail closed.

The sandbox exposes the existing patient history and consent-bound doctor report reads. The patient encrypted-report wrapper requires a report linked to that patient and a patient capsule. Existing signed documents, versions, amendments and digests stay in the clinical subsystem. The Chromium scenario checked that the patient report list stayed empty after sample collection.

The last verified clinical action for a newly booked order was collection. The sandbox does not yet connect the order to the named technician/pathologist work handoff, D4 on-site session evidence and the real signed PDF release in a single browser scenario. Neither a final report for this booking nor its subsequent appearance in the patient's cross-laboratory history was demonstrated.
