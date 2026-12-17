# AAROGEN GATEWAY BACKEND INTEGRATION

- **Gateway Package (`lab-gateway/`):** Local daemon (`aarogen_gateway`, `buffer/sqlite_buffer.py`, `connectors/astm_driver.py`, `connectors/hl7_driver.py`, `print_agent/spooler.py`, `sync/sync_agent.py`) integrates with isolated `booking_sandbox` / `gateway_test` endpoints under `/lab-booking` (`0029_gateway_002`).
- **Isolation:** Gateway endpoints remain strictly isolated in `backend/app/booking/app.py` and are not exposed on production `backend/app/main.py`.
- **Hardware Status:** Physical analyzer, physical barcode scanner, and physical printer acceptance remain **BLOCKED** / **NOT EXECUTED**.
