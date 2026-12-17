# TEST ONLY quality revalidation

`clinical_step` in `backend/app/booking/corrections.py` reuses `release.check_quality` and `booking/quality.py`. The sandbox always rechecks applicable evidence on approval, preparation and publication, including an additional check linked to the new report ID before commit. There is no administrative shortcut. The source hash checks verified result IDs, technician, sample, test, site and analyzer origin. Changed evidence after approval invalidates preparation or release. Rejection and a fresh review can be used when the approval snapshot no longer matches.

The approval trace records resolved policy and run evidence. The issued decision is separately linked to its version. V1 decisions stay intact. Missing required control evidence causes conflict. Evidence is never inferred from a PDF or a previous authorization. The existing policy evaluator governs validity, branch binding and warning disposition.

Evidence is in `backend/tests/clinical005_acceptance.py`, including temporary loss of active control lots, and the LAB-002 policy and branch fixtures. Only disposable TEST ONLY data was used. No new clinical values, acceptance defaults, professional decisions or production SOPs were supplied. The real amendment policy and any exceptions require independent laboratory approval.
