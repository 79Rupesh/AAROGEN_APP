import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import gateway_config
from buffer.sqlite_buffer import SQLiteBuffer
from connectors.astm_driver import ASTMParser
from connectors.hl7_driver import HL7Parser
from sync.sync_agent import SyncAgent
from print_agent.spooler import LocalPrintSpooler


async def run_gateway():
    print(f"[*] Starting MedConnect Local Lab Gateway for Lab ID: {gateway_config.LABORATORY_ID}")
    print(f"[*] Local Station ID: {gateway_config.STATION_ID}")
    print(f"[*] Durable SQLite Buffer initialized at: {gateway_config.SQLITE_BUFFER_PATH}")

    buffer = SQLiteBuffer(gateway_config.SQLITE_BUFFER_PATH)
    sync_agent = SyncAgent(buffer)
    spooler = LocalPrintSpooler(gateway_config.PRINT_SPOOL_DIR)

    # Example: Receive and buffer simulated ASTM/HL7 analyzer packet
    sample_astm = """
H|\\^&|||Sysmex^XN-1000||||||||E1394-97\r
P|1|||||||||||||\r
O|1|BAR-SIM-001||^^^CBC\r
R|1|^^^WBC|8.2|10*3/uL|4.0-10.0|N||F\r
R|2|^^^RBC|4.8|10*6/uL|4.5-5.5|N||F\r
R|3|^^^HGB|14.5|g/dL|13.0-17.0|N||F\r
L|1|N\r
"""
    parsed_astm = ASTMParser.parse_records(sample_astm)
    print(f"[*] Ingested {len(parsed_astm)} analyzer records from Sysmex ASTM driver")
    for r in parsed_astm:
        is_new = buffer.buffer_raw_result(
            barcode=r["barcode"],
            parameter_code=r["parameter_code"],
            parameter_name=r["parameter_name"],
            raw_value=r["raw_value"],
            numeric_value=r["numeric_value"],
            unit=r["unit"],
            analyzer_serial=r["analyzer"]
        )
        if is_new:
            print(f"    [+] Buffered new unverified result: {r['parameter_code']} = {r['raw_value']} {r['unit']}")

    print("[*] Performing test sync with cloud API...")
    synced_count = await sync_agent.sync_batch()
    print(f"[*] Cloud sync completed: {synced_count} records pushed")


if __name__ == "__main__":
    asyncio.run(run_gateway())
