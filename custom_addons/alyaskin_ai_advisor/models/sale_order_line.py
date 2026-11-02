from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    alyaskin_analysis_ids = fields.One2many(
        "alyaskin.skin.analysis", "sale_order_line_id", string="Accès analyse Alya"
    )
