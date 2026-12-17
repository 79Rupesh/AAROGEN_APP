# Desktop architecture

apps/desktop/index.html and src/main.tsx render bundled React with English/Hindi strings in src/localization.ts. Vite emits dist. src/services.ts calls two native commands. src-tauri/src/lib.rs owns the single main window, session state and cancellation. api.rs owns transport, commands.rs projects permitted data, security.rs encapsulates DPAPI. Cargo and npm lockfiles pin resolved dependencies.

Authentication → MFA → current directory → explicit role and branch → read-only operational views. The account menu ends the session. Sign in again to change accounts. No background clinical jobs. On loss of authority or connection, protected views are discarded. Refresh only by server confirmation. Branch data is not stored on disk. Closing the process discards local credentials. Use Sign out for server revocation.

The FastAPI booking sandbox is selected explicitly for the debug executable by the test runner using AAROGEN_TEST_PORT. No default server. The only resolved host is 127.0.0.1. Browser assets cannot select a server. A missing port or non-debug executable fails closed. No approved staging or production API endpoint, SPKI set, signing enrollment or update feed is configured. DDL and PostgreSQL connections are confined to existing server and fixture infrastructure.

Future updater requires an allowlisted HTTPS origin, separate protected release-signing key with rotation, verified signatures and hashes before install, authenticated monotonic version metadata and minimum-safe-version checks. Permit rollback only to an explicitly authorized signed compatible build after security review. Current build includes no updater.
