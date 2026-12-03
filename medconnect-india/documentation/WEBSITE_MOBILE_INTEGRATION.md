# MedConnect India — One Universal Application Architecture (Universal PWA Specification)

## 1. Executive Direction: One Universal Application, Not Disparate Products

### The Strategic Decision
MedConnect India adopts a **Universal Progressive Web Application (PWA)** strategy built on the unified **Next.js 15, React 19, TypeScript, and Tailwind CSS** stack. 

Instead of maintaining 6 fractured client applications (separate Patient App, Doctor App, Lab Desktop App, Supplier Portal, Print Partner App, and Admin Tool) across Android, iOS, Windows, and macOS, **MedConnect India is ONE single application codebase**.

```
                                  ┌──────────────────────────────────────────────┐
                                  │      ONE UNIVERSAL MEDCONNECT INDIA APP       │
                                  │        (Next.js 15 + React 19 + PWA)         │
                                  └──────────────────────┬───────────────────────┘
                                                         │
             ┌───────────────────────┬───────────────────┼───────────────────┬───────────────────────┐
             ▼                       ▼                   ▼                   ▼                       ▼
      [ Android Phone ]        [ iPhone / iPad ]   [ Windows PC / Laptop ]   [ macOS Desktop ]    [ Edge Browsers ]
      • Installable PWA        • Safari Add to Home• Chrome / Edge Window    • Safari / Chrome    • Cyber Cafe PC
      • Touch Navigation       • Touch Split-Pane  • Multi-Column Grid       • Multi-Monitor View • Ephemeral Print
      • Bottom App Bar         • Clinical Charting • Dense Analyzer Table    • Full Dashboard     • Auto-Wipe Session
```

---

## 2. Form Factor Adaptations (Mobile, Tablet, Laptop & Desktop)

The universal application dynamically adapts its UI shell, navigation paradigm, and density based on viewport dimensions and input capabilities (touch vs. mouse/keyboard):

```mermaid
graph TD
    UserLogin[Single Entry Point /login] --> RoleResolver[JWT & Active Role Resolver]
    
    RoleResolver --> DeviceDetector{Viewport & Device Detection}
    
    DeviceDetector -->|Mobile < 768px| MobileView[Mobile Shell: Bottom Nav, Large Touch Targets, Drawer]
    DeviceDetector -->|Tablet 768px-1024px| TabletView[Tablet Shell: Split-Pane Master-Detail, Collapsible Nav]
    DeviceDetector -->|Desktop > 1024px| DesktopView[Desktop Shell: Multi-Column Workbenches, Sticky Sidebars, High-Density Data Grids]
    
    MobileView --> RoleDashboard[Role-Specific Workspace]
    TabletView --> RoleDashboard
    DesktopView --> RoleDashboard
    
    RoleDashboard --> P[Patient Dashboard /patient]
    RoleDashboard --> D[Doctor Clinical Portal /doctor]
    RoleDashboard --> L[Lab LIS Workbench /lab]
    RoleDashboard --> S[B2B Supplier Portal /supplier]
    RoleDashboard --> PP[Printing Partner Portal /print-partner]
    RoleDashboard --> A[Platform Operations /platform]
```

### Form Factor Behavior Matrix:

| Form Factor | Viewport | Primary Navigation | Density & Layout | Hardware Integration |
| :--- | :--- | :--- | :--- | :--- |
| **Android & iPhone Smartphones** | `< 768px` | Persistent Bottom Bar (4 items) + Slide-out Drawer | Single-column fluid cards; 44px+ tap targets; swipe gestures | Device camera for barcode/QR scanning; 1-click WhatsApp link launching |
| **Tablets (iPads, Android Tabs)** | `768px – 1024px` | Collapsible Left Sidebar + Floating Action Buttons | Split-pane (Left: Patient/Order list, Right: Clinical chart / results) | Dual-orientation support; stylus/touch clinical note entry |
| **Windows Laptops & Desktops** | `> 1024px` | Persistent Compact Left Sidebar + Top Context Bar | High-density data grids; multi-column QC charts; dual-monitor report review | Keyboard shortcuts (`Ctrl+S`, `Enter`); direct USB barcode scanner support |
| **macOS & Large Workstations** | `> 1440px` | Wide Workspace Navigation with Quick Switcher | 3-column layout (Worklist + Analyzer Results + Delta History Graph) | High-DPI Retina charts; split-screen browser verification |

---

## 3. Dynamic Post-Login Role Routing

All users authenticate through a single canonical login portal (`/login` or `/auth`). Upon successful verification, the universal application inspects the user's verified privileges and automatically routes them to their primary workspace:

```mermaid
flowchart LR
    A[User Enters Credentials] --> B[POST /api/v1/auth/login]
    B --> C{Inspect Primary Role}
    C -->|PATIENT| D[/patient]
    C -->|DOCTOR| E[/doctor]
    C -->|LAB_ADMIN / PATHOLOGIST / TECH| F[/lab]
    C -->|SUPPLIER| G[/supplier]
    C -->|PRINT_PARTNER| H[/print-partner]
    C -->|PLATFORM_ADMIN| I[/platform]
```

- **Multi-Role Switching:** If a doctor also owns a private laboratory, a single **Workspace Switcher** in the top navigation allows seamless toggling between `/doctor` and `/lab` without requiring re-authentication.

---

## 4. Progressive Web App (PWA) Technical Foundation

MedConnect India achieves an "installable app" experience natively across all platforms without separate binary builds:

1. **Web App Manifest (`manifest.json`):**
   - `display: "standalone"` removes the browser URL bar on Android, iOS, Windows, and macOS, giving the application the exact look, feel, and windowing of a native desktop/mobile app.
   - `theme_color: "#0284c7"` (Medical Teal) and `background_color: "#f8fafc"`.
   - Responsive multi-resolution icons (`192x192`, `512x512`, maskable vector icons).
2. **Service Worker Strategy:**
   - **Cache First:** Static assets (compiled JavaScript chunks, Tailwind CSS, brand SVGs, UI icons).
   - **Network First with Zero PHI Cache:** All API requests (`/api/v1/*`) and patient data queries bypass offline persistent storage.
   - **Offline Capability Boundary:** Only non-sensitive resources (application shell, offline informational banners, emergency hotline numbers, test catalog descriptions) are accessible offline.
3. **Cross-Platform Installability:**
   - **Android / Chrome:** Automatic "Add MedConnect to Home Screen" prompt; installs as a native WebAPK.
   - **iOS / Safari:** Guided "Add to Home Screen" instructions utilizing standard web standards.
   - **Windows / macOS (Chrome, Edge):** Direct "Install App" button in the address bar; pins to Windows Start Menu / Taskbar or macOS Dock with native window frame.

---

## 5. Security Architecture for Public & Shared Computers

In India, a substantial volume of laboratory access and report viewing occurs on shared clinic PCs, cyber cafes, and hospital workstations. MedConnect India enforces strict protections:

> [!IMPORTANT]
> **Strict Non-Persistence Rule for Decrypted PHI:**
> Decrypted medical data or PDF documents must **NEVER** be written to persistent browser storage (`localStorage`, `sessionStorage`, `IndexedDB`, or FileSystem API).

1. **In-Memory Ephemeral Blob Rendering:**
   - Decrypted diagnostic PDFs exist strictly as volatile in-memory `Uint8Array` byte buffers.
   - Displayed via ephemeral object URLs (`URL.createObjectURL(blob)`).
   - Upon closing the modal or navigating away, `URL.revokeObjectURL()` is immediately executed.
2. **Shared Terminal Login Flag:**
   - The login screen includes an explicit toggle: **"Public or Shared Computer"**.
   - When checked:
     - Disables long-lived refresh tokens.
     - Sets session inactivity auto-logout to **5 minutes**.
     - Completely purges browser memory and sessionStorage upon window/tab close.
3. **PWA Security Boundary Realism:**
   - Installing a PWA does **NOT** provide sandboxed operating system memory isolation equivalent to a hardware security module (HSM).
   - Browser XSS defenses (Strict CSP, `HttpOnly` cookie flags, subresource integrity) remain the primary defense perimeter.
4. **Platform Compatibility & Fallbacks:**
   - **Supported Browsers:** Chrome 90+, Safari 14.1+, Edge 90+, Firefox 90+, Samsung Internet 15+.
   - **Web Crypto Support:** All target platforms support `window.crypto.subtle` natively for `X25519`, `AES-GCM`, `HKDF`, and `PBKDF2`.

---

## 6. Migration and Consolidation Plan

Because the existing workspace consists of the Next.js 15 web platform, our consolidation strategy preserves 100% of the verified codebase while augmenting it into the Universal Application:

```
[Existing Frontend: Next.js 15]
   ├── Retain existing working modules:
   │   ├── /patient (Zero-Knowledge Web Crypto Decryption & Vault)
   │   ├── /lab (Workbench, Sample Barcode, Inventory, Westgard QC)
   │   ├── /platform (Tenant Management & Multi-Lab Oversight)
   │   └── /(auth) (Login, Registration, ProtectedRoute)
   └── Add Universal Enhancements:
       ├── PWA Manifest & Service Worker registration (next-pwa / Workbox)
       ├── Mobile Responsive Shell (Bottom Navigation Bar & Drawer for < 768px)
       ├── Add /doctor Workspace (Longitudinal History & Consent Modal)
       ├── Add /supplier Workspace (B2B Reagent & Equipment Marketplace)
       ├── Add /print-partner Workspace (Watermarked Ephemeral Printing)
       └── Shared Computer Inactivity Timeout & In-Memory Blob Revocation
```
