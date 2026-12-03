import os
import tempfile
import pytest
import sys

# Add lab-gateway to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "lab-gateway")))

from connectors.astm_driver import ASTMParser
from connectors.hl7_driver import HL7Parser
from buffer.sqlite_buffer import SQLiteBuffer
from print_agent.spooler import LocalPrintSpooler


def test_astm_parser_and_checksum():
    frame = b"1H|\\^&|||Sysmex^XN-1000\r\x03"
    bcc = ASTMParser.calculate_checksum(frame)
    assert len(bcc) == 2

    raw_astm = """
H|\\^&|||Sysmex^XN-1000||||||||E1394-97\r
P|1|||||||||||||\r
O|1|BAR-TEST-100||^^^CBC\r
R|1|^^^WBC|7.4|10*3/uL|4.0-10.0|N||F\r
R|2|^^^HGB|13.8|g/dL|12.0-16.0|N||F\r
L|1|N\r
"""
    records = ASTMParser.parse_records(raw_astm)
    assert len(records) == 2
    assert records[0]["barcode"] == "BAR-TEST-100"
    assert records[0]["parameter_code"] == "WBC"
    assert records[0]["numeric_value"] == 7.4
    assert records[1]["parameter_code"] == "HGB"
    assert records[1]["numeric_value"] == 13.8


def test_hl7_oru_r01_parser():
    raw_hl7 = """
MSH|^~\\&|Roche Cobas 6000|Lab A|MedConnect||20261117120000||ORU^R01|MSG001|P|2.3\r
PID|1||MRN-90214||Doe^John\r
OBR|1|BAR-HL7-200||^^^CHEM7\r
OBX|1|NM|GLU^Glucose||95|mg/dL|70-100|N|||F\r
OBX|2|NM|CREAT^Creatinine||1.1|mg/dL|0.7-1.3|N|||F\r
"""
    records = HL7Parser.parse_oru_r01(raw_hl7)
    assert len(records) == 2
    assert records[0]["barcode"] == "BAR-HL7-200"
    assert records[0]["parameter_code"] == "GLU"
    assert records[0]["numeric_value"] == 95.0
    assert records[1]["parameter_code"] == "CREAT"
    assert records[1]["numeric_value"] == 1.1


def test_sqlite_durable_buffer_and_deduplication():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    try:
        buffer = SQLiteBuffer(db_path)
        
        # 1. Insert new result
        is_new1 = buffer.buffer_raw_result(
            barcode="BAR-BUF-01",
            parameter_code="WBC",
            raw_value="7.4",
            numeric_value=7.4,
            analyzer_serial="SYS-001"
        )
        assert is_new1 is True

        # 2. Duplicate transmission from analyzer (Should be suppressed!)
        is_new2 = buffer.buffer_raw_result(
            barcode="BAR-BUF-01",
            parameter_code="WBC",
            raw_value="7.4",
            numeric_value=7.4,
            analyzer_serial="SYS-001"
        )
        assert is_new2 is False

        # 3. Fetch pending
        pending = buffer.fetch_pending_sync(limit=10)
        assert len(pending) == 1
        assert pending[0]["barcode"] == "BAR-BUF-01"

        # 4. Mark synced
        buffer.mark_synced([pending[0]["id"]])
        remaining = buffer.fetch_pending_sync(limit=10)
        assert len(remaining) == 0
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


def test_zpl_thermal_barcode_label_generation():
    with tempfile.TemporaryDirectory() as tmpdir:
        spooler = LocalPrintSpooler(tmpdir)
        zpl = spooler.generate_zpl_barcode_label("BAR-90214", "MRN-100", "CBC")
        assert "^XA" in zpl
        assert "BAR-90214" in zpl
        assert "^XZ" in zpl
        
        spool_file = spooler.spool_print_job("job_001", zpl)
        assert os.path.exists(spool_file)
