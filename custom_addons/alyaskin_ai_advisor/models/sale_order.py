from odoo import _, fields, models
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    alya_terms_accepted_at = fields.Datetime(
        string="Conditions Alya acceptées le", readonly=True, copy=False
    )

    def _verify_updated_quantity(self, order_line, product_id, new_qty, uom_id, **kwargs):
        quantity, warning = super()._verify_updated_quantity(
            order_line, product_id, new_qty, uom_id, **kwargs
        )
        product = self.env["product.product"].sudo().browse(product_id)
        if product.product_tmpl_id.alya_analysis_service and quantity > 1:
            return 1, _("Une commande correspond à une seule analyse Alya.")
        return quantity, warning

    def _check_cart_is_ready_to_be_paid(self):
        super()._check_cart_is_ready_to_be_paid()
        service_lines = self.order_line.filtered(
            lambda line: line.product_id.product_tmpl_id.alya_analysis_service
        )
        if service_lines and not self.alya_terms_accepted_at:
            raise ValidationError(_(
                "Acceptez les conditions depuis la page du guide premium avant de payer l’analyse Alya."
            ))
        if service_lines:
            status = self.env["alyaskin.ai.service"].sudo().ai_status()
            if not status["sellable"]:
                raise ValidationError(status["reason"])
