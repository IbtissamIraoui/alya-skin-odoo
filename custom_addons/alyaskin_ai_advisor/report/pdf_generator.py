"""Generate the premium report without ever reading or storing the uploaded image."""

from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def _bullets(story, heading, items, styles):
    if items:
        story.append(Paragraph(heading, styles["Heading2"]))
        story.extend(Paragraph("• %s" % escape(str(item)), styles["BodyText"]) for item in items)


DEMO_BANNERS = {
    "mock": "Démo : résultat fictif, aucune IA n’analyse votre photo.",
    "free": "Démo : analyse par un service d’IA gratuit, n’envoyez pas de vraies photos de clientes.",
}


def build_analysis_pdf(analysis, answers, routine, doctors=None, labels=None, base_url=""):
    labels = labels or {}
    money = labels.get("money") or (lambda amount: "%.2f DH" % float(amount or 0))
    meta = labels.get("meta") or {"mode": "mock"}
    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm,
        title="Rapport Alya Skin", author="Alya Skin",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="AlyaTitle", parent=styles["Title"], textColor=colors.HexColor("#6B4560"), alignment=TA_CENTER))
    styles.add(ParagraphStyle(
        name="AlyaBanner", parent=styles["BodyText"], textColor=colors.HexColor("#7A4B00"),
        backColor=colors.HexColor("#FFF3CD"), borderPadding=6, spaceAfter=8,
    ))
    story = [Paragraph("Alya Skin — votre rapport personnalisé", styles["AlyaTitle"]), Spacer(1, 5 * mm)]
    if meta.get("mode") in DEMO_BANNERS:
        story.append(Paragraph("<b>%s</b>" % escape(DEMO_BANNERS[meta["mode"]]), styles["AlyaBanner"]))
    if meta.get("mode") != "mock":
        story.append(Paragraph("Analyse réalisée par %s%s." % (
            escape(str(meta.get("label", ""))),
            " le %s" % escape(str(meta["date"])) if meta.get("date") else "",
        ), styles["BodyText"]))
    story.append(Paragraph("Estimation visuelle indicative, sans diagnostic médical. Vérifiez les compositions sur les emballages.", styles["BodyText"]))
    _bullets(story, "Vos informations", labels.get("summary", []), styles)

    story.append(Paragraph("Analyse visuelle", styles["Heading2"]))
    story.append(Paragraph("Type estimé : %s · confiance indicative : %s %%" % (
        escape(str(labels.get("skin_type", analysis.get("skin_type_estimate", "non déterminé")))),
        round(float(analysis.get("confidence", 0)) * 100),
    ), styles["Normal"]))
    for item in analysis.get("observations", []):
        zone = labels.get("zones", {}).get(item.get("zone"), item.get("zone", ""))
        story.append(Paragraph("• %s — %s" % (escape(str(zone)), escape(str(item.get("description", "")))), styles["BodyText"]))
    _bullets(story, "Vos besoins cutanés", routine.get("needs", []), styles)
    _bullets(story, "Avis dermatologique recommandé", routine.get("red_flag_messages", []), styles)

    for key, heading in (("morning", "Routine du matin"), ("evening", "Routine du soir")):
        rows = [["Étape", "Produit", "Prix"]]
        for item in routine.get(key, []):
            name = escape(str(item.get("name") or "À choisir dans le catalogue"))
            if item.get("url"):
                name = '<link href="%s">%s</link>' % (escape(base_url + item["url"], quote=True), name)
            if item.get("over_budget"):
                name += " <i>(hors budget)</i>"
            rows.append([
                Paragraph(escape(str(item.get("label", item.get("step", "")))), styles["BodyText"]),
                Paragraph(name, styles["BodyText"]),
                money(item.get("price", 0)),
            ])
        if len(rows) == 1:
            continue
        story.append(Paragraph(heading, styles["Heading2"]))
        table = Table(rows, colWidths=[52 * mm, 95 * mm, 25 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6B4560")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E6D5D3")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.extend([table, Spacer(1, 3 * mm)])
    story.append(Paragraph("Prix total de la routine complète : %s hors taxes et livraison · budget déclaré : %s DH" % (
        escape(money(routine.get("total", 0))), escape(str(answers.get("budget", "—"))),
    ), styles["Heading3"]))
    if routine.get("over_budget_amount"):
        story.append(Paragraph("Dépassement de budget : %s" % escape(money(routine["over_budget_amount"])), styles["Heading4"]))
        if routine.get("budget_note"):
            story.append(Paragraph(escape(routine["budget_note"]), styles["BodyText"]))

    if doctors:
        story.append(Paragraph("Dermatologues à proximité (source : %s)" % escape(doctors[0]["source"]), styles["Heading2"]))
        for doctor in doctors[:5]:
            details = [doctor["address"]]
            if doctor.get("distance_km") is not None:
                details.append("%s km" % doctor["distance_km"])
            if doctor.get("rating"):
                details.append("%s/5 (%s avis)" % (doctor["rating"], doctor.get("review_count") or "—"))
            if doctor.get("phone"):
                details.append(doctor["phone"])
            story.append(Paragraph("• <b>%s</b> — %s" % (
                escape(doctor["name"]), escape(" · ".join(details)),
            ), styles["BodyText"]))
    _bullets(story, "Conseils d’utilisation", routine.get("advice", []), styles)
    _bullets(story, "Précautions", routine.get("precautions", []), styles)
    doc.build(story)
    return output.getvalue()
