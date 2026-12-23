# PERFORMANCE-001 | Caching and freshness

**PARTIAL · TEST ONLY.** No application response cache was added. Report metadata changes on amendment, hold and withdrawal. Access can change on consent withdrawal, tenant reassignment or session revocation. A shared hit would need to recheck these decisions. Batching within one request reduced query traffic without that risk.

- backend/app/main.py applies no-store to API responses. The local Nginx test checks TLS, routing, cache headers, CSP, forbidden routes and invalid hosts. Preserve protected responses and session freshness on every navigation.
- React lazy modules contain executable UI code. Keep the authenticated portal behind ProtectedRoute and the existing error boundary. Never persist report data or session values in the module loader. Only immutable, content-addressed static assets are candidates for long browser lifetimes. Keep the entry document revalidatable and retain old chunks across deployment rollover.
- No shared cache of clinical results, PHR data, signed PDFs, financial summaries, credentials, consent or identity. No cross-request tenant state, changes to rate limits, refresh rotation or audit logging.
- Local Redis was unavailable at baseline. Real invalidation, outage/reconnect, eviction, cache hit rate and multi-worker contention require the isolated Redis integration fixture. A mock or an unconfigured health response cannot certify those properties.

For a future public catalogue trial, measure origin time and reuse first. Include tenant, branch, visibility, locale and revision in any candidate key. Invalidate on publication and revocation, use bounded size and expiry, and fall back to the authoritative guarded read. Test disabled branches, stale revisions, tenant changes and outage under the same load. No caching approval is implied.
