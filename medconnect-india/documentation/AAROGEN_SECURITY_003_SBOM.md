# AAROGEN — SECURITY-003 SBOM

Generated CycloneDX 1.5 JSON SBOMs from actual lockfiles/manifests and `npm sbom --sbom-format=cyclonedx --omit=dev` in `infrastructure/sbom/` (archived at `D:\AarogenDev\hp-local\artifacts\sbom\`):

| Component | File | Resolved Components | Source |
|---|---|---|---|
| `frontend-vite` | `infrastructure/sbom/frontend-vite.cdx.json` | `31` | `npm sbom` (`--omit=dev`) |
| `frontend` (Next.js) | `infrastructure/sbom/frontend.cdx.json` | `46` | `npm sbom` (`--omit=dev`) |
| `backend-nest` | `infrastructure/sbom/backend-nest.cdx.json` | `124` | `npm sbom` (`--omit=dev`) |
| `apps/desktop` (JS) | `infrastructure/sbom/apps-desktop.cdx.json` | `5` | `npm sbom` (`--omit=dev`) |
| `backend` (Python) | `infrastructure/sbom/backend-python.cdx.json` | `16` | `backend/requirements.txt` + `importlib.metadata` |
| `lab-gateway` (Python) | `infrastructure/sbom/lab-gateway-python.cdx.json` | `9` | `lab-gateway/requirements-gateway002.lock` |
| `apps/desktop` (Rust) | `infrastructure/sbom/desktop-rust.cdx.json` | `414` | `apps/desktop/src-tauri/Cargo.lock` |
| `apps/android` (Flutter) | `infrastructure/sbom/android-flutter.cdx.json` | `86` | `apps/android/pubspec.lock` |

- **Missing Coverage:** Container image SBOMs (`syft` / `trivy`) are `NOT EXECUTED` (Docker Engine `BLOCKED`).
