# ANDROID-006 | SMS and email boundary

**Live SMS and SMTP BLOCKED.** Existing authentication delivery, password recovery and verification remain isolated from general notifications. Reusing an OTP template, recipient override or reset link for this queue would disclose the wrong information. No real credentials or recipients were used.

Account opt-ins create channel-specific jobs. The delivery port in `backend/app/services/notifications.py` accepts an opaque UUID target, generic English/Hindi template and stable job ID. Retry, per-owner throttling, failure, provider acceptance and distinct receipt confirmation use the same outbox. The test adapter never looks up a phone number or mailbox. The email queue and synthetic confirmation were exercised. No assertion of an SMS carrier or mailbox receipt.

Before activation approve verified contact routing, templates and sender identities, privacy agreements, suppression lists and rate limits. Bind the approved provider interface with authenticated callback validation, replay prevention, bounce handling and reconciliation. A queue record, SMTP handoff or message ID alone cannot prove a person received the message.
