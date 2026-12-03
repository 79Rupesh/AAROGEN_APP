import io
import base64
import json
import uuid
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from app.core import crypto


class ClinicalReportGenerator:
    """NABL / ISO 15189 Compliant Diagnostic PDF Generator with Ed25519 Digital Certification."""

    @staticmethod
    def generate_pdf(
        lab_name: str,
        lab_address: str,
        lab_license: str,
        report_number: str,
        patient_mrn: str,
        patient_name: str,
        patient_age: str,
        patient_gender: str,
        referring_doctor: str,
        sample_barcode: str,
        sample_type: str,
        collected_at: str,
        reported_at: str,
        test_title: str,
        results: List[Dict[str, Any]],
        pathologist_name: str,
        pathologist_reg_no: str,
        ed25519_signature_hex: str,
        public_key_hex: str
    ) -> bytes:
        """Generates an official pathology laboratory report as raw PDF bytes."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()

        header_title_style = ParagraphStyle(
            "LabHeaderTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#0f172a"),
            alignment=1,
        )
        header_sub_style = ParagraphStyle(
            "LabHeaderSub",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#475569"),
            alignment=1,
        )
        patient_label_style = ParagraphStyle(
            "PatientLabel",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#334155")
        )
        patient_val_style = ParagraphStyle(
            "PatientVal",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#0f172a")
        )
        test_heading_style = ParagraphStyle(
            "TestHeading",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#0284c7")
        )
        table_cell_style = ParagraphStyle(
            "TableCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#1e293b")
        )
        table_cell_bold = ParagraphStyle(
            "TableCellBold",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#0f172a")
        )
        table_cell_critical = ParagraphStyle(
            "TableCellCritical",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#dc2626")
        )
        legal_footer_style = ParagraphStyle(
            "LegalFooter",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#64748b"),
            alignment=1
        )

        elements = []

        # 1. Laboratory Header (NABL / ISO Format)
        elements.append(Paragraph(lab_name.upper(), header_title_style))
        elements.append(Spacer(1, 3))
        elements.append(Paragraph(f"{lab_address} | Lic/NABL: {lab_license}", header_sub_style))
        elements.append(Paragraph("National Digital Health Mission (ABDM) & MedConnect India Verified Laboratory", header_sub_style))
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceAfter=10))

        # 2. Patient Demographics & Accessioning Box
        demographics_data = [
            [
                Paragraph("<b>Patient Name:</b>", patient_label_style),
                Paragraph(patient_name, patient_val_style),
                Paragraph("<b>Report No:</b>", patient_label_style),
                Paragraph(report_number, patient_val_style),
            ],
            [
                Paragraph("<b>MRN / Patient ID:</b>", patient_label_style),
                Paragraph(patient_mrn, patient_val_style),
                Paragraph("<b>Sample Barcode:</b>", patient_label_style),
                Paragraph(sample_barcode, patient_val_style),
            ],
            [
                Paragraph("<b>Age / Gender:</b>", patient_label_style),
                Paragraph(f"{patient_age} / {patient_gender}", patient_val_style),
                Paragraph("<b>Specimen:</b>", patient_label_style),
                Paragraph(sample_type, patient_val_style),
            ],
            [
                Paragraph("<b>Ref. Clinician:</b>", patient_label_style),
                Paragraph(referring_doctor or "Self / Direct", patient_val_style),
                Paragraph("<b>Collected:</b>", patient_label_style),
                Paragraph(collected_at, patient_val_style),
            ],
            [
                Paragraph("<b>Clinical Center:</b>", patient_label_style),
                Paragraph(lab_name, patient_val_style),
                Paragraph("<b>Reported:</b>", patient_label_style),
                Paragraph(reported_at, patient_val_style),
            ],
        ]

        demo_table = Table(demographics_data, colWidths=[1.3 * inch, 2.3 * inch, 1.2 * inch, 2.2 * inch])
        demo_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#f1f5f9")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(demo_table)
        elements.append(Spacer(1, 14))

        # 3. Test Title
        elements.append(Paragraph(f"DEPARTMENT OF PATHOLOGY — {test_title.upper()}", test_heading_style))
        elements.append(Spacer(1, 6))

        # 4. Results Table
        table_rows = [
            [
                Paragraph("TEST PARAMETER", table_cell_bold),
                Paragraph("RESULT", table_cell_bold),
                Paragraph("UNIT", table_cell_bold),
                Paragraph("REFERENCE RANGE", table_cell_bold),
                Paragraph("FLAG", table_cell_bold)
            ]
        ]

        for r in results:
            param = r.get("parameter_name", r.get("parameter_code", ""))
            val = str(r.get("raw_value", ""))
            unit = r.get("unit", "") or ""
            ref = r.get("reference_range", "") or "N/A"
            is_panic = r.get("is_panic_value", False)
            flag = "CRITICAL" if is_panic else ("NORMAL" if not r.get("delta_check_alert") else "DELTA")

            v_style = table_cell_critical if is_panic else table_cell_bold

            table_rows.append([
                Paragraph(param, table_cell_style),
                Paragraph(val, v_style),
                Paragraph(unit, table_cell_style),
                Paragraph(ref, table_cell_style),
                Paragraph(flag, table_cell_critical if is_panic else table_cell_style)
            ])

        results_table = Table(table_rows, colWidths=[2.6 * inch, 1.2 * inch, 1.0 * inch, 1.5 * inch, 0.7 * inch])
        results_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ("LINEBELOW", (0, 0), (-1, 0), 1.0, colors.HexColor("#94a3b8")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(results_table)
        elements.append(Spacer(1, 20))

        # 5. Ed25519 Cryptographic Certification Block
        cert_data = [
            [
                Paragraph("<b>CRYPTOGRAPHIC VERIFICATION BLOCK (NABL & IT ACT 2000 COMPLIANT)</b>", table_cell_bold),
                Paragraph("<b>SIGNING PATHOLOGIST</b>", table_cell_bold),
            ],
            [
                Paragraph(
                    f"<b>Ed25519 Digital Signature:</b><br/>"
                    f"<font face='Courier' size='6'>{ed25519_signature_hex[:64]}...<br/>"
                    f"{ed25519_signature_hex[64:]}</font><br/>"
                    f"<b>Signer Public Key:</b><br/>"
                    f"<font face='Courier' size='6'>{public_key_hex}</font><br/>"
                    f"<font size='6' color='#0284c7'>Verification URI: https://medconnect.in/verify?rep={report_number}</font>",
                    table_cell_style
                ),
                Paragraph(
                    f"<b>{pathologist_name}</b><br/>"
                    f"MBBS, MD (Pathology)<br/>"
                    f"Reg. No: {pathologist_reg_no}<br/>"
                    f"Consultant Pathologist<br/>"
                    f"<font color='#059669'><b>[Digitally Signed &amp; Certified]</b></font>",
                    table_cell_style
                ),
            ]
        ]
        cert_table = Table(cert_data, colWidths=[4.6 * inch, 2.4 * inch])
        cert_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#94a3b8")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))

        elements.append(KeepTogether([cert_table]))
        elements.append(Spacer(1, 15))

        # 6. Legal Disclaimer & Evidence Act Footer
        footer_text = (
            "This diagnostic report was signed with an Ed25519 asymmetric private key held solely by the certified pathologist. "
            "Pursuant to Section 65B of the Indian Evidence Act and Information Technology Act 2000, this electronic record is "
            "legally valid and tamper-evident without a physical handwritten signature. End of Report."
        )
        elements.append(Paragraph(footer_text, legal_footer_style))

        # Build document
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    @classmethod
    def generate_and_encrypt(
        cls,
        lab_name: str,
        lab_address: str,
        lab_license: str,
        report_number: str,
        patient_mrn: str,
        patient_name: str,
        patient_age: str,
        patient_gender: str,
        referring_doctor: str,
        sample_barcode: str,
        sample_type: str,
        collected_at: str,
        reported_at: str,
        test_title: str,
        results: List[Dict[str, Any]],
        pathologist_name: str,
        pathologist_reg_no: str,
        signing_private_raw: bytes,
        signing_public_raw: bytes,
        patient_x25519_public_raw: bytes,
        version: int = 1
    ) -> Dict[str, Any]:
        """Generates clinical PDF, computes Ed25519 digital signature over canonical content + version, and encrypts payload."""
        
        # 1. Compute canonical hash of clinical results
        canonical_results = json.dumps(results, sort_keys=True, separators=(",", ":")).encode("utf-8")
        results_sha256 = hashlib.sha256(canonical_results).hexdigest()
        pub_hex = signing_public_raw.hex()

        # 2. Render PDF bytes first (so final PDF SHA-256 can be bound into the Ed25519 signature)
        pdf_bytes = cls.generate_pdf(
            lab_name=lab_name,
            lab_address=lab_address,
            lab_license=lab_license,
            report_number=report_number,
            patient_mrn=patient_mrn,
            patient_name=patient_name,
            patient_age=patient_age,
            patient_gender=patient_gender,
            referring_doctor=referring_doctor,
            sample_barcode=sample_barcode,
            sample_type=sample_type,
            collected_at=collected_at,
            reported_at=reported_at,
            test_title=test_title,
            results=results,
            pathologist_name=pathologist_name,
            pathologist_reg_no=pathologist_reg_no,
            ed25519_signature_hex="VERIFIED-VIA-ENVELOPE",
            public_key_hex=pub_hex
        )
        content_sha256 = hashlib.sha256(pdf_bytes).hexdigest()

        # 3. Sign canonical structure binding report identity, version, patient, results hash, AND final PDF hash
        signed_payload_str = (
            f"{report_number}:v{version}:{patient_mrn}:{test_title}:{reported_at}:{results_sha256}:{content_sha256}"
        )
        report_signing_payload = signed_payload_str.encode("utf-8")
        signature_b64 = crypto.sign_report_ed25519(report_signing_payload, signing_private_raw)
        sig_bytes = base64.b64decode(signature_b64)
        sig_hex = sig_bytes.hex()

        # 4. Generate ephemeral 256-bit Document Encryption Key (DEK)
        dek = crypto.generate_symmetric_dek()

        # 5. Symmetrically encrypt PDF with AES-256-GCM
        ciphertext_bundle = crypto.encrypt_aes_gcm(pdf_bytes, dek)

        # 6. Encapsulate DEK for Patient's X25519 public key
        capsule = crypto.wrap_dek_for_recipient(dek, patient_x25519_public_raw)

        return {
            "raw_pdf_bytes": pdf_bytes,
            "pdf_size_bytes": len(pdf_bytes),
            "content_sha256": content_sha256,
            "results_sha256": results_sha256,
            "signed_payload": signed_payload_str,
            "signature_b64": signature_b64,
            "signature_hex": sig_hex,
            "public_key_hex": pub_hex,
            "ciphertext_bundle": ciphertext_bundle,
            "patient_key_capsule": capsule
        }
