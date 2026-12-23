# QA-FINAL-001 · Audit and baseline

**TEST ONLY · PARTIAL.** The scope is the existing AAROGEN workspace. FastAPI remains authoritative. The local release guard stays closed for staging and production. No customer DB, medical device, payment network, real account, clinical SOP or signing identity was used.

## Before changes on 21 December 2026

- Working root was `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india`. Git HEAD `c95153b9fb973b0b66f3ebe1ed93ea0e0f1296be`. There were 174 pre-existing status entries. Connectivity check `git fsck --connectivity-only --no-dangling` exited 0. A commit alone would miss local work.
- The previous source export under `D:\AarogenDev\hp-local` matched all 1,722 archived files byte for byte. SHA-256 `544a053ce4fb1b32319fa986699043fd523e8c1e0c71e0d6debdf1c8ee766578`. All 13 previous package entries passed the manifest verifier. Prior manifest SHA-256 `c1761208d0713dc5fd070fdefa6471db7f5bf6bb544cdabad500be167c5b2e35`. The prior evidence had 91 run markers including 12 failed or interrupted attempts. They are historical evidence only.
- Release closure, manifest, native workflow matrix, clinical defect and professional approval registers and current status identify remaining gates. RELEASE-001 was PARTIAL. Clinical and external release approval remain absent. These dependencies permit isolated regression, fixture-based data checks and local builds.
- FastAPI, Nest, Next and Vite 0.1.0. Gateway 0.3.0. Android 0.10.6+18. Desktop 0.4.8. PostgreSQL 18.4. `python -B -m alembic heads` from backend reported the single head `0037_clinical_acceptance`. Earlier schema rehearsals in individual suites are scoped to those migrations.
- C and D had approximately 64 and 94 GB free. QA mirrors, packages, logs and temporary clusters use D. Existing build caches, backups, artifacts, SDKs and keys stay in place. No production configuration or migration changed.

## Reconciliation

`scripts/qa_final001_screens.py` discovers current Next pages, Vite page modules, admin destinations, separately exported access history and two viewer dialogs. It enumerates Flutter screen and panel files and maps the named workstation panels to their two Tauri frontend entry files. The old 211 rows included web. All source paths still exist. The three Next auth URLs formerly containing the filesystem group `(auth)` have been normalized. There were no confirmed screen renames or removals. Overview and dashboard shells, repeated routes for distinct sandbox variants, shared clinical entry forms and desktop tabs use different counting units. Identical source paths by themselves do not establish duplicates.

| Inventory unit | Historical | Current |
|---|---:|---:|
| Next App Router pages | 124 | 124 |
| Vite pages, guards, named admin sections and dialogs | 52 | 55 |
| Flutter screen and panel sources | 23 | 23 |
| Named Windows views | 12 | 12 |
| Total | 211 | 214 |

Access history, secure document viewer and encrypted report viewer were previously grouped or omitted. These are existing views. No new clinical capability was introduced. Supporting utilities, widgets, APIs, migrations, Nest readers, providers and gateway modules are indexed separately in the JSON. The matrix records source, environment, expected action, role, permission, service hint and scoped runtime disposition. A symbol match identifies a place to inspect. It does not establish a tested interaction. API coverage uses independent OpenAPI comparison and template-level observations.

## Decision rules

A route render establishes entry only. A guarded landing or unavailable boundary cannot establish use of protected content. A successful widget, mocked IPC or backend test cannot prove the installed screen. Named runtime evidence covers the specified steps only. Recheck reference aliases, shared roles, grant, branch, consent and workstation binding before expanding access. No complete screen or production claim follows from a successful build.
