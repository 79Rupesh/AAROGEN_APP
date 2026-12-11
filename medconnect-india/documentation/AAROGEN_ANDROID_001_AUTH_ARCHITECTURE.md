# AAROGEN ANDROID-001 native authentication

FastAPI distinguishes native JSON login and refresh from browsers using request headers. The Flutter client requests JSON, sends no cookie jar, and uses `Authorization: Bearer` for protected routes. In the existing browser flow cookies remain HttpOnly with the current same-site and CSRF behavior. `backend/app/api/deps.py` verifies live account and session state for protected access. The app does not decode claims to create permissions.

| Transition | Behavior |
| --- | --- |
| Startup | Read the encrypted refresh token for the environment and origin, rotate it, and load `/auth/me` before displaying protected state. Temporary network errors preserve the encrypted token for a retry. |
| Login | Confirm identity and live memberships first, then write the refresh token. Password and access token stay in memory. |
| Role selection | Active server workspaces determine routes; unknown and inactive staff roles are omitted. |
| Expiry | Join a single serialized refresh flight. Revalidate membership. Retry eligible reads once. Return to safe UI if refresh fails. |
| Resume | Clear protected UI while revalidating and restore the previous workspace only if still granted. |
| Logout | Invalidate requests, clear profile and local tokens, and ask FastAPI to revoke the session even if deleting local storage needs a retry. If connectivity prevents remote revocation, distinguish local sign-out. |
| Account/workspace switch | Cancel earlier reads and discard old responses before displaying the next protected state. |

Account registration is the existing portal account contract. Identity-proof enrollment, SMS/mail delivery acceptance, Android-managed reset links, session device management and explicit branch membership context remain for later milestones.

