# ANDROID-006 | Internal notification navigation

The manifest has no fabricated App Links domain and no public custom-scheme handler. A non-exported InboxEntryActivity accepts only an explicit internal ref extra containing a canonical UUID. The Android bridge retains at most one opaque reference in process memory and signals Flutter for a foreground event or supplies it on resume/initial mount. Sign-out clears pending state. No persisted link replay after process death is promised.

The Flutter parser accepts only the internal form `aarogen://inbox/<canonical lowercase UUID>`. It rejects query strings, fragments, encoded or extra paths, unsupported schemes and arbitrary sites. That string is an internal representation only. A current authenticated workspace posts the notice to `/inbox/{notice}/open`. Only the server can select an allowed destination. A Patient report may include an order UUID. Every other combination rejects a supplied order.

| Workspace | Refreshed destination |
|---|---|
| Patient | Booking history, Doctor records, consent management or report history for an authorized order |
| Doctor | Authorized patient directory or work area, with current scope checked before opening a record |
| All six laboratory workspaces | Current selected authorized site worklist |

No automatic PDF opening, grant creation, correction, QC approval, verification or signature. Expired authorization, wrong site, account changes or a revoked grant prevent reuse. External cold/background tap delivery remains dependent on approved provider and device testing.
