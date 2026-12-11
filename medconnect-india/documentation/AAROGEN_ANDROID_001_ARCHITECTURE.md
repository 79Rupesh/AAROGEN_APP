# AAROGEN ANDROID-001 architecture

`lib/main.dart` loads the environment, creates the HTTP client and injects `ApiClient → AuthService → SessionController` and `SecureSessionStore`. `AarogenApp` chooses exactly one state-driven shell for startup, welcome and auth, workspace selection, or an authorized portal. Constructor injection makes each dependency testable. `PatientRepository` maps server responses into small card and summary models.

| Layer | Responsibility |
| --- | --- |
| Presentation | Native Material 3 Flutter widgets, localization, accessible forms, adaptive content width and navigation. |
| Session and policy | Live profile, canonical role and laboratory membership, guarded selection, epoch-based invalidation and serialized credential changes. |
| Data | Allowlisted origin, JSON contracts, timeouts, cancellation and sanitized error categories. Only authenticated reads can issue one retry after successful session refresh. |
| Android host | Splash and launcher resources, HTTPS in release, debug-only local cleartext, backup exclusions and screenshot/recents protection. |

The foundation uses SDK `ChangeNotifier` and a state-driven `MaterialApp`. This keeps one source of truth for navigation and session state in the current single-shell application. Riverpod and go_router are candidates when feature dependency graphs and guarded deep links expand. There are no external protected deep-link intents in this milestone. Role selection is a screen preference drawn from the live profile. Any future clinical request must carry the backend-required, independently verified tenant and branch context.

| Role | Routing basis | ANDROID-001 UI |
| --- | --- | --- |
| Patient | Patient account or server-linked patient identity | Home, Medical records, Book tests, Profile |
| Doctor | Server doctor account or flag | Doctor workspace with returned verification status |
| Lab Owner / Lab Admin | Active `LAB_ADMIN` membership | Laboratory shell with selected lab |
| Branch Admin | Explicit authorization only | Guard defined. Current main auth feed has no branch-admin role. |
| Receptionist | Active `RECEPTIONIST` membership | Laboratory shell |
| Technician | Active `TECHNICIAN` membership | Laboratory shell |
| Phlebotomist | Active `PHLEBOTOMIST` membership | Laboratory shell |
| Pathologist | Active `PATHOLOGIST` membership | Laboratory shell |

The doctor and laboratory shells identify future clinical functions as pending. Placement into a workspace grants no backend permissions. Unsupported and inactive memberships are excluded before selection.

