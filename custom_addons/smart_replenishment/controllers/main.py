from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import content_disposition, request

from odoo.addons.smart_replenishment.report.pdf_generator import build_replenishment_pdf


class SmartReplenishmentReportController(http.Controller):

    @http.route(
        "/smart_replenishment/replenishment-pdf/<int:product_id>",
        type="http", auth="user", methods=["GET"],
    )
    def replenishment_pdf(self, product_id, **kwargs):
        product = request.env["product.template"].browse(product_id).exists()
        if not product or not product.is_storable:
            raise NotFound()
        product.check_access("read")
        payload = build_replenishment_pdf(product)
        filename = f"Fiche-reapprovisionnement-{product.default_code or product.id}.pdf"
        return request.make_response(payload, headers=[
            ("Content-Type", "application/pdf"),
            ("Content-Length", str(len(payload))),
            ("Content-Disposition", content_disposition(filename)),
        ])
