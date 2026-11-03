from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class SmartABCReportLine(models.Model):
    _name = "smart.replenishment.abc.line"
    _description = "Classement ABC des produits Alya Skin"
    # The cumulative amount is a stable rank that preserves the calculation order,
    # including when multiple products have the same revenue.
    _order = "cumulative_revenue asc, id"

    product_tmpl_id = fields.Many2one(
        "product.template", string="Produit", required=True, index=True, ondelete="cascade"
    )
    default_code = fields.Char(related="product_tmpl_id.default_code", string="Référence", store=True)
    revenue = fields.Monetary(string="Chiffre d'affaires", currency_field="currency_id")
    cumulative_revenue = fields.Monetary(string="Cumul", currency_field="currency_id")
    cumulative_percent = fields.Float(string="Cumul (%)", digits=(5, 2))
    abc_class = fields.Selection(
        [("a", "A"), ("b", "B"), ("c", "C")],
        string="Classe ABC",
        required=True,
        index=True,
    )
    currency_id = fields.Many2one("res.currency", related="company_id.currency_id", store=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)

    @api.model
    def _abc_class_for(self, previous_percent, total_revenue):
        """Classe un produit; sans chiffre d'affaires, aucun produit n'est A ou B."""
        if total_revenue <= 0:
            return "c"
        if previous_percent < 0.80:
            return "a"
        if previous_percent < 0.95:
            return "b"
        return "c"

    @api.model
    def action_refresh(self):
        if not self.env.user.has_group("stock.group_stock_manager"):
            raise AccessError(_("Seuls les responsables de stock peuvent recalculer l'analyse ABC."))
        today = fields.Date.context_today(self)
        start = today - timedelta(days=365)
        grouped = self.env["sale.order.line"].sudo()._read_group(
            [
                ("order_id.state", "in", ("sale", "done")),
                ("order_id.date_order", ">=", fields.Datetime.to_datetime(start)),
                ("product_id", "!=", False),
                # Services and delivery fees are not stock and would distort the A/B/C thresholds.
                ("product_id.is_storable", "=", True),
                ("display_type", "=", False),
            ],
            ["product_id"],
            ["price_subtotal:sum"],
        )
        revenue_by_template = {}
        for product, revenue in grouped:
            if product:
                revenue_by_template[product.product_tmpl_id.id] = (
                    revenue_by_template.get(product.product_tmpl_id.id, 0.0) + (revenue or 0.0)
                )

        # Inclure aussi les produits sans vente: leur chiffre d'affaires nul les classe en C.
        templates = self.env["product.template"].sudo().search([("is_storable", "=", True)])
        for template in templates:
            revenue_by_template.setdefault(template.id, 0.0)

        rows = sorted(revenue_by_template.items(), key=lambda item: (-item[1], item[0]))
        total = sum(amount for _, amount in rows)
        cumulative = 0.0
        values = []
        for template_id, revenue in rows:
            previous_percent = cumulative / total if total else 0.0
            cumulative += revenue
            percent = cumulative / total if total else 0.0
            # Le produit qui franchit un seuil reste dans la classe qui atteint ce seuil.
            category = self._abc_class_for(previous_percent, total)
            values.append({
                "product_tmpl_id": template_id,
                "revenue": revenue,
                "cumulative_revenue": cumulative,
                "cumulative_percent": percent * 100.0,
                "abc_class": category,
                "company_id": self.env.company.id,
            })

        current = self.sudo().search([("company_id", "=", self.env.company.id)])
        current.unlink()
        if values:
            self.sudo().create(values)
        return True
