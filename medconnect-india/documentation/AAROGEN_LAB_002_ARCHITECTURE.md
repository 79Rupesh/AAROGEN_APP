# LAB-002 · architecture

The standalone FastAPI factory in backend/app/booking/app.py joins the existing clinical writer, authentication dependencies and BRANCH-003 predicates with the booking_sandbox schema. It requires testing mode and verifies the loopback database, database name, non-superuser role and row security on each database dependency. The production router has no booking-sandbox paths.

The Vite application selects the appointment UI in lab002 mode. The default build retains the existing immediate-order entry point. The isolated runner starts Vite with its API proxy pointing to the disposable service. Chromium uses the same cookie session, CSRF handling and network routes as the application.

To reproduce, set PG_BINDIR to the PostgreSQL 18 bin directory and run `python -u test/run_parity.py --lab002` from backend-nest. The runner provisions fresh roles, rehearses migrations, seeds synthetic records, runs API and Chromium checks and stops the cluster. Installed frontend and backend dependencies and a Playwright Chromium installation are prerequisites.
