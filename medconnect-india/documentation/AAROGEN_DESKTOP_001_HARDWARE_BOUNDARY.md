# Hardware integration boundary

lab-gateway/main.py starts the existing gateway code. connectors/astm_driver.py and connectors/hl7_driver.py define parsers. buffer/sqlite_buffer.py, sync/sync_agent.py and print_agent/spooler.py are separate trust boundaries. No physical acceptance inferred from source. Desktop has no serial, TCP device, external executable or spooler capability.

GATEWAY-002 should validate vendor specifications and device identity, bind analyzer and gateway to one authorized branch, constrain serial and network interfaces, authenticate gateway submissions and audit acknowledgements. Treat scanner input as untrusted. Use encrypted bounded queues with replay prevention and quarantine malformed or ambiguous samples. Use server-authorized expiring print jobs, fixed barcode or approved report templates, printer allowlists, confirmation and retry audit. Never let a WebView submit raw commands or paths. No actual device command or clinical operation was issued.
