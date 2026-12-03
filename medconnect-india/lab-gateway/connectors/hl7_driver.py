from typing import List, Dict, Any, Optional


class HL7Parser:
    """HL7 v2.x Message Parser for Clinical Laboratory Observation Results (ORU^R01)."""

    START_BLOCK = b"\x0b"  # <VT>
    END_BLOCK = b"\x1c\x0d"  # <FS><CR>

    @classmethod
    def parse_oru_r01(cls, hl7_text: str) -> List[Dict[str, Any]]:
        """Parses HL7 v2.3 / v2.5 ORU^R01 message segments into standardized result records."""
        results: List[Dict[str, Any]] = []
        current_barcode: Optional[str] = None
        current_analyzer = "HL7_ANALYZER"

        segments = hl7_text.replace("\r\n", "\r").replace("\n", "\r").split("\r")
        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue

            fields = seg.split("|")
            seg_name = fields[0]

            if seg_name == "MSH":
                # MSH|^~\&|Roche Cobas||MedConnect||...
                if len(fields) > 2 and fields[2]:
                    current_analyzer = fields[2]

            elif seg_name == "OBR":
                # OBR|1|BAR-88219||...
                if len(fields) > 2 and fields[2]:
                    current_barcode = fields[2].split("^")[0]
                elif len(fields) > 3 and fields[3]:
                    current_barcode = fields[3].split("^")[0]

            elif seg_name == "OBX":
                # OBX|1|NM|GLU^Glucose||95|mg/dL|70-100|N|||F
                if len(fields) > 5 and current_barcode:
                    code_parts = fields[3].split("^")
                    param_code = code_parts[0]
                    param_name = code_parts[1] if len(code_parts) > 1 else param_code
                    raw_val = fields[5]
                    unit = fields[6] if len(fields) > 6 else None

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
