# Dependency security report

## 6 December 2026 verification

The installed Next.js dependency now resolves PostCSS 8.5.33 via the project override and updated lockfile. After deduplication, `npm audit --omit=dev --json` returned zero reported vulnerabilities. The scope is the frontend production dependency graph.

## Historical scan

**Scan date:** 2026-11-28  
**Frontend command:** `npm audit --omit=dev --json`  
**Scope:** production npm dependency graph only.

## Result

The audit returned **2 findings**: one high and one moderate. Neither was automatically changed because the reported automated path is a **major** Next.js upgrade and must be compatibility-tested.

| Severity | Dependency | Detail | Current action |
|---|---|---|---|
| High | nested `postcss` under Next.js | Source-map comment handling advisories include file disclosure/path traversal risk in affected ranges (including GHSA-6g55-p6wh-862q and GHSA-r28c-9q8g-f849). | Track as release blocker for environments that compile untrusted CSS. Test an upgrade path or compensating build isolation. |
| Moderate | `next` dependency chain | Audit associates the vulnerable nested PostCSS chain with the installed Next range. | Do not use `npm audit fix --force`; it proposes Next 16.4.6, a major upgrade. Create a tested upgrade branch first. |

## Operational mitigation

1. Never build user-supplied or tenant-supplied CSS on production application hosts.
2. Build immutable frontend assets in CI/container build stages with least-privilege filesystem access.
3. Keep source maps private in production unless explicitly required.
4. Re-run the audit after any lockfile change and before release.
5. Run a Python dependency scanner such as `pip-audit` in CI once it is added to the controlled build environment; it was not installed or run during this audit.

## Important limits

This report does not certify absence of vulnerabilities. It reflects the npm advisory response for the installed production tree at the time of the scan; transitive Python and base-image vulnerabilities need separate, repeatable CI scans.

