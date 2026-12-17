"""Controlled server-side Prescription PDF generator using ReportLab."""
from datetime import datetime
from html import escape
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class PrescriptionPDFService:
    """Generates deterministic, sanitized AAROGEN prescription PDFs."""

    @staticmethod
    def _safe(val: Any) -> str:
        return escape(str(val or ""))

    @classmethod
    def generate_pdf(
        cls,
        *,
        prescription_number: str,
        version: int,
        status: str,
        doctor_name: str,
        doctor_nmc_number: str | None,
        doctor_qualification: str | None,
        doctor_specialization: str | None,
        organization_name: str,
        patient_name: str,
        patient_health_id: str | None,
        consultation_date: datetime | str,
        medicines: list[dict[str, Any]],
        clinical_notes: str = "",
        follow_up_instructions: str = "",
        verification_code: str | None = None,
        signature_ed25519: str | None = None,
    ) -> bytes:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            leftMargin=0.65 * inch,
            rightMargin=0.65 * inch,
            topMargin=0.6 * inch,
            bottomMargin=0.6 * inch,
            title=f"AAROGEN Prescription {cls._safe(prescription_number)}",
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "AarogenRxTitle",
            parent=styles["Heading1"],
            fontSize=15,
            textColor=colors.HexColor("#102B4E"),
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "AarogenRxSub",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#475569"),
            spaceAfter=8,
        )
        body_style = ParagraphStyle(
            "AarogenRxBody",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=13,
        )

        story: list[Any] = []
        status_label = "DRAFT — NOT ISSUED" if status == "DRAFT" else status
        story.append(Paragraph(f"AAROGEN DIGITAL PRESCRIPTION · {cls._safe(status_label)}", title_style))
        story.append(
            Paragraph(
                f"Rx: <b>{cls._safe(prescription_number)}</b> · Version {version} · Organization: {cls._safe(organization_name)}",
                sub_style,
            )
        )
        story.append(Spacer(1, 6))

        meta_rows = [
            ["Prescribing Doctor", cls._safe(doctor_name), "Patient Name", cls._safe(patient_name)],
            [
                "Registration (NMC)",
                cls._safe(doctor_nmc_number or "Unverified"),
                "Health ID",
                cls._safe(patient_health_id or "Not linked"),
            ],
            [
                "Qualification / Specialty",
                cls._safe(" · ".join(p for p in [doctor_qualification, doctor_specialization] if p) or "General"),
                "Consultation Date",
                cls._safe(str(consultation_date)[:19]),
            ],
        ]
        meta_table = Table(meta_rows, colWidths=[1.4 * inch, 2.2 * inch, 1.3 * inch, 2.3 * inch])
        meta_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(meta_table)
        story.append(Spacer(1, 10))

        med_rows = [["#", "Medicine", "Strength / Dosage", "Route / Freq / Duration", "Instructions"]]
        for idx, med in enumerate(medicines, start=1):
            med_rows.append(
                [
                    str(idx),
                    Paragraph(cls._safe(med.get("name", "")), body_style),
                    Paragraph(
                        cls._safe(f"{med.get('strength', '')} {med.get('dosage', '')}".strip()),
                        body_style,
                    ),
                    Paragraph(
                        cls._safe(
                            " · ".join(
                                p
                                for p in [
                                    med.get("route", ""),
                                    med.get("frequency", ""),
                                    med.get("duration", ""),
                                    med.get("quantity", ""),
                                ]
                                if p
                            )
                        ),
                        body_style,
                    ),
                    Paragraph(cls._safe(med.get("instructions", "")), body_style),
                ]
            )
        med_table = Table(
            med_rows,
            colWidths=[0.35 * inch, 1.8 * inch, 1.5 * inch, 1.85 * inch, 1.7 * inch],
            repeatRows=1,
        )
        med_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0756B8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(med_table)
        story.append(Spacer(1, 10))

        if clinical_notes:
            story.append(Paragraph(f"<b>Clinical Notes:</b> {cls._safe(clinical_notes)}", body_style))
            story.append(Spacer(1, 6))
        if follow_up_instructions:
            story.append(Paragraph(f"<b>Follow-up Instructions:</b> {cls._safe(follow_up_instructions)}", body_style))
            story.append(Spacer(1, 8))

        if status == "SIGNED" and signature_ed25519:
            sig_preview = cls._safe(signature_ed25519[:48])
            vcode = cls._safe(verification_code or "")
            story.append(
                Paragraph(
                    f"<b>Cryptographic Verification:</b> Ed25519 Signed · Verification Code: {vcode} · Sig: {sig_preview}...",
                    sub_style,
                )
            )
        elif status == "DRAFT":
            story.append(Paragraph("<b>Notice:</b> Draft only — not a valid issued prescription.", sub_style))
        else:
            story.append(Paragraph(f"<b>Signature Status:</b> {cls._safe(status)} (Unsigned)", sub_style))

        doc.build(story)
        return buf.getvalue()
