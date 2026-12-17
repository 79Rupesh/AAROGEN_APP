# AAROGEN PROVIDER-001 OBJECT STORAGE

- **Implementation:** `backend/app/phr/object_store.py` (`PrivateS3Store`, `https_endpoint`, `namespace`, `check_key`, `sdk_client`).
- **Security Controls:** Enforces `https://` endpoints, `BlockPublicAcls`, `IgnorePublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets`, `BucketOwnerEnforced`, HTTPS-only bucket policy, bucket versioning, lifecycle rules, and SHA-256 tenant-prefixed opaque object keys (`vault2/{sha256(tenant)}/{48-hex}`).
- **Presigned URL Limitation:** Previously issued short-lived storage grants remain valid until their short expiry unless proxied through an authenticated backend stream.
- **Live Status:** **BLOCKED** (no live S3 bucket or IAM workload identity configured).
