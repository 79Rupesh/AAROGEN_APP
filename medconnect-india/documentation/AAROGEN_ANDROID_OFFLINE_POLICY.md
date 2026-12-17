# ANDROID-006 | Offline and recovery behavior

Use an actual response from the configured server to determine success. Network errors, timeouts, session expiry and temporary service errors have localized messages. The inbox clears its rows on failure or lost authorization. General help text and device information can be read locally when the settings screen is available. No offline access to a new protected workspace is promised.

The notification repository retries a transient GET once after 350 ms. It checks its session and cancellation scope before and after the request. Navigation disposal cancels pending work. No automatic transport retry for mark, open, device changes, preferences or clinical writes. A server-confirmed response controls displayed state. Existing session refresh and request idempotency behavior are preserved. Never resend a clinical operation just because the first response was lost.

No notification database replica, plaintext PDF cache, offline grant, privileged write queue, report release, signature or QC approval. The app keeps platform TLS validation, pin configuration, Android-backed session storage and existing protected document clearing. Loopback HTTP in the debug APK is only for authorized emulator tunnels. There is no fallback to insecure production endpoints.
