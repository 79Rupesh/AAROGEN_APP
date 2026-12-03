import os
import re
from typing import Dict, Any


class LocalPrintSpooler:
    """Local printer agent generating thermal barcode labels (ZPL/ESC-POS) and report spool files."""

    def __init__(self, spool_dir: str = "./print_spool"):
        self.spool_dir = os.path.realpath(spool_dir)
        os.makedirs(self.spool_dir, exist_ok=True)

    def generate_zpl_barcode_label(self, barcode: str, patient_mrn: str, test_code: str) -> str:
        """Generates standard Zebra Programming Language (ZPL) code using a strict ASCII allowlist."""
        allowlist = r'[^A-Za-z0-9\-_.:/ ]'
        clean_barcode = re.sub(allowlist, '', barcode).strip()
        clean_mrn = re.sub(allowlist, '', patient_mrn).strip()
        clean_code = re.sub(allowlist, '', test_code).strip()

        zpl = f"""
        ^XA
        ^FO50,30^ADN,18,10^FDMedConnect Lab^FS
        ^FO50,60^BY2^BCN,60,Y,N,N^FD{clean_barcode}^FS
        ^FO50,150^ADN,18,10^FDMRN: {clean_mrn}  Test: {clean_code}^FS
        ^XZ
        """.strip()
        return zpl

    def spool_print_job(self, job_name: str, content: str) -> str:
        """Writes print command payload to local spool directory with symlink-safe path containment."""
        safe_job_name = re.sub(r'[^a-zA-Z0-9_\-]', '', job_name)
        if not safe_job_name:
            safe_job_name = "spool_job"
        file_path = os.path.realpath(os.path.join(self.spool_dir, f"{safe_job_name}.prn"))
        if os.path.commonpath([self.spool_dir, file_path]) != self.spool_dir:
            raise ValueError("Path traversal or symlink escape detected in spool job name")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return file_path
