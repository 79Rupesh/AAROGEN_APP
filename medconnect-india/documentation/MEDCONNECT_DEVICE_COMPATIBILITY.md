# MedConnect India — Device & Browser Compatibility Matrix

**Date:** 2026-11-25  

---

## 1. Verified Viewport & Browser Matrix

| Platform / Viewport | Verification Method | Result | Notes |
|:---|:---|:---|:---|
| **Desktop (`1280x800`)** | Playwright Headless Chromium (automated) | **Verified** | Sidebar visible, bottom nav hidden, zero horizontal overflow |
| **Tablet (`768x1024`)** | Playwright Headless Chromium (automated) | **Verified** | Adaptive top bar + drawer, zero horizontal overflow |
| **Mobile (`390x844`)** | Playwright Headless Chromium (automated) | **Verified** | Bottom navigation visible, compact top bar, zero horizontal overflow |
| **Android (Chrome)** | Manifest + SW spec check only | **Not tested on physical device** | Meets WebAPK installability criteria (`manifest.webmanifest`, `192x192` & `512x512` PNGs, `sw.js`, `display: standalone`) |
| **iPhone / iPad (Safari)** | `appleWebApp` metadata + `180x180` icon | **Not tested on physical device** | Supports "Add to Home Screen"; iOS Safari does not trigger `beforeinstallprompt` |
| **Windows / macOS Desktop** | Chrome/Edge PWA manifest verified locally | **Verified on Windows** | macOS Safari/Chrome **Not tested on physical Mac** |

---

## 2. Known Browser & OS Caveats

- **iOS Safari:** Does not support the `beforeinstallprompt` event; users install via Share -> "Add to Home Screen".
- **HTTPS Requirement:** In production, Service Workers and `Secure` `HttpOnly` cookies require HTTPS (localhost/127.0.0.1 is treated as a secure context by browsers for local testing).
- **Same-Origin Deployment:** Production deployment should route frontend and backend behind a single TLS reverse proxy so `SameSite=Lax` cookies operate on the same origin.
