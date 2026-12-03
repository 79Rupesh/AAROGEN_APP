# MedConnect India — Master Frontend Design

- **Product Name:** MedConnect India
- **Tagline:** "Your Healthcare, Connected."
- **Architecture:** Single unified Next.js 15 + React 19 + TypeScript + Tailwind CSS responsive web application and installable PWA (`manifest.webmanifest`, zero-PHI `sw.js`).
- **Color System (`tailwind.config.ts`, `globals.css`):**
  - Deep Medical Blue: `#123D50`
  - Medical Teal: `#087E8B`
  - Soft White: `#F3F8FA`
  - Soft Green: `#DDF4EA`
- **Design Principles:**
  - Clean enterprise healthcare hierarchy without excessive gradients, cluttered tables, or fake metrics.
  - Real backend APIs (`HttpOnly` cookies + `X-CSRF-Token`, `Cache-Control: no-store` on sensitive endpoints, PostgreSQL RLS).
  - Unimplemented Phase 6 modules are honestly labelled `Unavailable` / `Planned` with zero fabricated data.
  - Ready for mobile (`360px`, `390px`), tablet (`768px`, `1024px`), and desktop (`1280px`, `1440px`).
