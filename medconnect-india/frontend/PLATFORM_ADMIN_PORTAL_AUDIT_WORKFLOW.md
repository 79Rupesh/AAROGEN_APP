# AAROGEN — Platform Admin Audit Workflow (`PLATFORM_ADMIN_PORTAL_AUDIT_WORKFLOW.md`)

1. All sensitive administrative actions (organization onboarding, suspension, verification decisions, role assignments, configuration updates) must be recorded server-side with `actor_id`, `role`, `action`, `resource`, `timestamp`, and `outcome`.
2. Audit entries are append-only and cannot be modified or deleted by administrators.
3. Passwords, tokens, private keys, and clinical PHI are excluded from audit metadata.
