# Clinical report release

The sandbox renders verified results from the clinical order, patient, branch, accessioned samples and catalog intervals. The PDF contains the permanent Health ID, sample barcodes and collection times, verification date, verifier identity and report version. Its report date is the latest verification date to keep bytes stable between preview and release.

The pathologist signs the SHA-256 digest using the existing signed metadata contract. The backend regenerates the PDF, compares the digest, checks the patient key and encrypts the exact signed bytes using the existing envelope. The signed report, patient key capsule, QC decisions and required audit share a transaction. Parallel initial release attempts produce at most one report. Post-release corrections require an approved amendment workflow.
