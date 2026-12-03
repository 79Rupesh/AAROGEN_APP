# AAROGEN — Laboratory Workflow (`LABORATORY_PORTAL_WORKFLOW.md`)

1. **Patient Intake (Receptionist):** Blind-index lookup (`POST /patients/lookup`) &rarr; Duplicate-safe registration (`POST /patients/{labId}/patients`) &rarr; Test selection (`GET /catalog`) &rarr; Order creation (`POST /orders`) &rarr; Sample collection (`POST /samples/{barcode}/collect`).
2. **Bench Processing (Technician):** Barcode verification (`POST /samples/{barcode}/collect`) &rarr; Analytical result entry (`POST /results/ingest`).
3. **Clinical Verification & Release (Pathologist):** Result review & verification (`POST /results/verify`) &rarr; Ed25519 digital signature & encrypted report release (`POST /reports/sign`).
4. **Operations Oversight (Lab Admin):** Staff (`GET /members`), Catalog (`GET/POST /catalog`), Inventory (`GET /reagents`), Equipment (`GET /resources`), and QC (`GET /qc/lots`).
