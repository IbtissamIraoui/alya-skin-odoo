"""ReportLab renderer shared by the Odoo download route and local CLI helper."""

from io import BytesIO
from xml.sax.saxutils import escape

from odoo import fields
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _fr_number(value, decimals=2):
    return f"{value:.{decimals}f}".replace(".", ",")


def build_replenishment_pdf(product):
    """Return a one-page A4 PDF for an authorized product record."""
    product.ensure_one()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="AlyaTitle", parent=styles["Title"], alignment=TA_CENTER,
        textColor=colors.HexColor("#6B4560"), spaceAfter=5 * mm,
    ))
    styles.add(ParagraphStyle(
        name="AlyaNote", parent=styles["BodyText"], textColor=colors.HexColor("#6B5A63"),
        fontSize=8, leading=11,
    ))
    company = product.company_id or product.env.company
    rows = [
        ["Société", company.name],
        ["Date du rapport", fields.Date.to_string(fields.Date.context_today(product))],
        ["Référence", product.default_code or "—"],
        ["Produit", product.display_name],
        ["Stock physique", f"{_fr_number(product.qty_available)} unité(s)"],
        ["Demande moyenne par jour", f"{_fr_number(product.sr_average_daily_demand, 4)} unité(s)"],
        ["Seuil d'alerte", f"{_fr_number(product.sr_alert_threshold)} unité(s)"],
        ["Couverture", f"{_fr_number(product.sr_stock_coverage_days)} jours"],
        ["Quantité suggérée", f"{_fr_number(product.sr_suggested_qty)} unité(s)"],
        ["Niveau", dict(product._fields["sr_alert_level"].selection).get(product.sr_alert_level, "—")],
        ["Meilleur fournisseur", product.sr_best_supplier_id.display_name or "—"],
        ["Dernier recalcul", fields.Datetime.to_string(product.sr_last_recomputed) if product.sr_last_recomputed else "—"],
    ]
    story = [
        Paragraph("Fiche de réapprovisionnement", styles["AlyaTitle"]),
        Paragraph(escape(product.display_name), styles["Heading2"]),
        Spacer(1, 4 * mm),
    ]
    table = Table(
        [[Paragraph(escape(str(cell)), styles["BodyText"]) for cell in row] for row in rows],
        colWidths=[54 * mm, 112 * mm], hAlign="LEFT",
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8EEEB")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#2E2229")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#E6D5D3")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([
        table,
        Spacer(1, 8 * mm),
        Paragraph(
            "Document de démonstration Alya Skin. Généré à partir des données Odoo. "
            "Ce rendu ReportLab ne dépend pas de wkhtmltopdf.", styles["AlyaNote"],
        ),
    ])
    stream = BytesIO()

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#6B5A63"))
        canvas.drawString(20 * mm, 12 * mm, f"{company.name} - {product.default_code or product.id}")
        canvas.drawRightString(190 * mm, 12 * mm, f"Page {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(
        stream, pagesize=A4, rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=20 * mm, bottomMargin=20 * mm,
        title=f"Fiche de réapprovisionnement {product.default_code or product.name}",
        author="Alya Skin - projet universitaire",
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()
