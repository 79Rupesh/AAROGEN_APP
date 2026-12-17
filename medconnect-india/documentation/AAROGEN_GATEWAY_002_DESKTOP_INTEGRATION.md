# AAROGEN GATEWAY 002 DESKTOP INTEGRATION

13 December 2026 · TEST ONLY · Production BLOCKED

## R and S · Installed Windows application

The Tauri interface uses React in `apps/desktop/src/operations.tsx` and `src/main.tsx`. Restricted Rust actions live in `src-tauri/src/commands.rs`. Role and site choices are reloaded from the current API grants. The native boundary remains limited to dispatch and lock. No raw URL, command execution, arbitrary browser navigation, hardware access, clinical signing or generic printing was added.

| Action | Role | Backend |
| --- | --- | --- |
| gateway | Owner, Branch Admin, authorized Technician | Scoped monitor including simulated/configured status, serial, source, mapping, last receipt, last reported queue counts, accepted, quarantined and duplicate counts |
| gateway plus incoming | Technician | Current assigned observations, source code, serial, sample, exact unit, version, duplicates, receipt time, QC and review state |
| gatewayEnter | Technician | Enter selected staged observation, followed by a separate reviewResults action through existing QC |
| card, scanSample | Receptionist, Technician respectively | Card resolution or exact assigned barcode |
| printAllowlist, printDecision | Receptionist | Explicit virtual proof and same-session decision |
| workstationStatus | Pathologist | BROWSER_WORKSTATION_REQUIRED. Case and correction details remain server-restricted |

The installed 0.3.0 Technician test exercised the authenticated gateway command, incoming result, mapping, hold, duplicate, entry and QC review, including duplicate sample receipt rejection. Reception UI exercised the card and printing. Earlier 0.2.1 exercised the other staff screens. Administrative gateway dashboards share the action but were not independently traversed for every role. Provisioning, rotation, mapping approval and disposition are restricted API operations, without a native credential editor. Monitoring is pull-based and the first 100 records are shown. A reported synchronization count never indicates a hardware connection.
