# Analyzer integration

The Python edge gateway parses ASTM/HL7, buffers results in SQLite and posts pending measurements to the tenant's ingest endpoint using the station configuration. The service matches the sample barcode and test context and stores an unverified result. The local print agent produces ZPL labels.

Parser/buffer tests exercise synthetic instrument messages. Device-specific enrollment, station binding, repeat-delivery reconciliation, QC hold behavior, vendor mappings, actual serial/TCP connectivity and printed barcode readability require separate acceptance. Preserve the edge buffer during outages. See [the sync client](../lab-gateway/sync/sync_agent.py) and [gateway tests](../backend/tests/test_gateway.py).
