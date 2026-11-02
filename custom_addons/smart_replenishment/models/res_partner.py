from collections import defaultdict

from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    sr_punctuality_score = fields.Float(
        string="Ponctualité (%)",
        compute="_compute_sr_supplier_scores",
        digits=(5, 2),
    )
    sr_quantity_score = fields.Float(
        string="Conformité des quantités (%)",
        compute="_compute_sr_supplier_scores",
        digits=(5, 2),
    )
    sr_price_score = fields.Float(
        string="Stabilité des prix (%)",
        compute="_compute_sr_supplier_scores",
        digits=(5, 2),
    )
    sr_supplier_score = fields.Float(
        string="Score fournisseur / 100",
        compute="_compute_sr_supplier_scores",
        digits=(5, 2),
    )

    @api.depends(
        "purchase_line_ids.qty_received",
        "purchase_line_ids.product_qty",
        "purchase_line_ids.price_unit",
        "purchase_line_ids.invoice_lines.price_unit",
        "purchase_line_ids.invoice_lines.move_id.state",
        "purchase_line_ids.move_ids.date",
    )
    def _compute_sr_supplier_scores(self):
        Partner = self.env["res.partner"]
        Line = self.env["purchase.order.line"]
        lines = Line.search([
            ("partner_id", "in", self.ids),
            ("order_id.state", "in", ("purchase", "done")),
            ("display_type", "=", False),
            ("product_id", "!=", False),
        ])
        by_partner = defaultdict(list)
        for line in lines:
            by_partner[line.partner_id.id].append(line)

        moves = self.env["stock.move"].search([
            ("purchase_line_id", "in", lines.ids),
            ("state", "=", "done"),
            ("picking_type_id.code", "=", "incoming"),
            ("location_id.usage", "=", "supplier"),
        ])
        receipts_by_partner = defaultdict(list)
        for move in moves:
            receipts_by_partner[move.purchase_line_id.partner_id.id].append(move)

        params = self.env["ir.config_parameter"].sudo()
        weights = [
            max(float(params.get_param("smart_replenishment.weight_punctuality", 0.5)), 0.0),
            max(float(params.get_param("smart_replenishment.weight_quantity", 0.3)), 0.0),
            max(float(params.get_param("smart_replenishment.weight_price", 0.2)), 0.0),
        ]
        weight_sum = sum(weights) or 1.0

        for partner in self:
            partner_lines = by_partner.get(partner.id, [])
            receipts = receipts_by_partner.get(partner.id, [])

            # Odoo purchase_stock fournit le taux de ponctualité en pourcentage.
            native_rate = getattr(partner, "on_time_rate", -1.0)
            punctuality = native_rate / 100.0 if native_rate is not None and native_rate >= 0 else 0.5

            ordered = sum(max(line.product_qty, 0.0) for line in partner_lines)
            received = sum(max(line.qty_received, 0.0) for line in partner_lines)
            quantity_score = min(received / ordered, 1.0) if ordered else 0.5

            invoice_lines = [
                invoice_line
                for line in partner_lines
                for invoice_line in line.invoice_lines
                if invoice_line.move_id.state == "posted"
                and invoice_line.move_id.move_type == "in_invoice"
                and invoice_line.display_type == "product"
            ]
            stable_count = 0
            for invoice_line in invoice_lines:
                ordered_price = invoice_line.purchase_line_id.price_unit
                invoiced_price = invoice_line.price_unit
                if abs(ordered_price) < 1e-9:
                    stable_count += int(abs(invoiced_price) < 1e-9)
                else:
                    stable_count += int(
                        abs(invoiced_price - ordered_price) / abs(ordered_price) < 0.01
                    )
            price_score = stable_count / len(invoice_lines) if invoice_lines else 0.5

            # Sans historique d'achat, chaque critère reste à 50 %.
            if not partner_lines and not receipts:
                punctuality = quantity_score = price_score = 0.5

            partner.sr_punctuality_score = punctuality * 100.0
            partner.sr_quantity_score = quantity_score * 100.0
            partner.sr_price_score = price_score * 100.0
            partner.sr_supplier_score = 100.0 * (
                weights[0] * punctuality
                + weights[1] * quantity_score
                + weights[2] * price_score
            ) / weight_sum
