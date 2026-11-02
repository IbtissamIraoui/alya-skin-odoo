from odoo import models


class PaymentTransaction(models.Model):
    _inherit = "payment.transaction"

    def _post_process(self):
        result = super()._post_process()
        paid_orders = self.filtered(lambda tx: tx.state == "done").mapped("sale_order_ids")
        for order in paid_orders.filtered(lambda so: so.state in ("sale", "done")):
            service_lines = order.order_line.filtered(
                lambda line: line.product_id.product_tmpl_id.alya_analysis_service
            )
            for line in service_lines:
                self.env["alyaskin.skin.analysis"].sudo()._grant_for_order_line(line)
        return result
