import re
from typing import List, Dict, Any, Optional


class ASTMParser:
    """ASTM E1381 / E1394 Standard Clinical Laboratory Analyzer Frame Parser."""

    STX = b"\x02"
    ETX = b"\x03"
    EOT = b"\x04"
    ENQ = b"\x05"
    ACK = b"\x06"
    NAK = b"\x15"
    CR = b"\x0d"
    LF = b"\x0a"

    @staticmethod
    def calculate_checksum(frame: bytes) -> str:
        """Calculates 2-character hex modulo-256 checksum (BCC) per ASTM E1381."""
        total = sum(frame) % 256
        return f"{total:02X}"

    @classmethod
    def parse_records(cls, raw_payload: str) -> List[Dict[str, Any]]:
        """Parses ASTM E1394 records into standardized dictionary results."""
        results: List[Dict[str, Any]] = []
        current_barcode: Optional[str] = None
        current_analyzer = "ASTM_ANALYZER"

        lines = raw_payload.replace("\r\n", "\r").split("\r")
        for line in lines:
            line = line.strip()
            if not line:
                continue

            fields = line.split("|")
            record_type = fields[0] if fields else ""

            if record_type == "H":
                # Header record (H|\^&|||Sysmex^XN-1000)
                if len(fields) > 4 and fields[4]:
                    current_analyzer = fields[4].split("^")[0]

            elif record_type == "O":
                # Order record (O|1|BAR-90214||^^^CBC)
                if len(fields) > 2 and fields[2]:
                    current_barcode = fields[2].split("^")[0]

            elif record_type == "R":
                # Result record (R|1|^^^WBC^White Blood Cell|7.4|10*3/uL|4.0-10.0|N||F)
                if len(fields) > 3 and current_barcode:
                    test_id_parts = fields[2].split("^")
                    param_code = test_id_parts[3] if len(test_id_parts) > 3 and test_id_parts[3] else test_id_parts[-1]
                    param_name = test_id_parts[4] if len(test_id_parts) > 4 else param_code
                    raw_val = fields[3]
                    unit = fields[4] if len(fields) > 4 else None

                    num_val = None
                    try:
                        num_val = float(raw_val)
                    except ValueError:
                        pass

                    results.append({
                        "analyzer": current_analyzer,
                        "barcode": current_barcode,
                        "parameter_code": param_code,
                        "parameter_name": param_name,
                        "raw_value": raw_val,
                        "numeric_value": num_val,
                        "unit": unit
                    })

        return results
