# AAROGEN NGINX HTTPS ACCEPTANCE

14 December 2026 · TEST ONLY · Production BLOCKED

## Local Nginx and HTTPS

**VERIFIED WITH LIMITATIONS** on the Windows loopback rehearsal. The smoke used the actual 1.30.9 Windows binary with the staging configuration, substituting the process addresses, health port and ephemeral prefix. `nginx.exe -p <temporary-prefix>/ -c nginx.conf -t` exited 0. The initial prefix lacked temp, then the first HTTPS probe failed before receiving a successful readiness response. The certificate builder now emits CA constraints, authority and subject identifiers, key usage, serverAuth and SANs for localhost and 127.0.0.1. The subsequent integration run passed. No OS trust installation, certificate exception or provider call was used.

`backend/tests/integration_stage.py` constructs a fresh four-hour CA and server pair in a disposable directory. It verifies HTTPS on 127.0.0.1:18443. The test checks 421 on an unexpected Host, readiness, 32-character request ID, no-store, self-only camera policy, script policy without eval, an authenticated-service boundary for three namespaces, local Nest health and wrong-prefix 404s. The repeated nonexistent auth-path test observed HTTP 429. Both portal listeners responded. The configuration discards incoming forwarding chains, uses direct peer addresses, strips authorization from portal upstreams, disables proxy caching, caps bodies at 15 MiB and uses TLS 1.2 or 1.3.

The API runs with proxy processing disabled in this sandbox. No trust is extended to an arbitrary forwarded address. The Vite script policy excludes unsafe-inline and eval. Next permits inline scripts for framework boot. Inline styles remain. CSP rendering for every view, over-limit upload, physical camera use, public certificate rotation, HSTS deployment and container DNS have not been proven. The local test origin is intentionally temporary.
