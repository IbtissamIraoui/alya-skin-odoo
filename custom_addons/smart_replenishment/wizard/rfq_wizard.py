from collections import defaultdict
from datetime import timedelta

from odoo import _, fields, models
from odoo.exceptions import UserError


class SmartReplenishmentRFQWizard(models.TransientModel):
    _name = "smart.replenishment.rfq.wizard"
    _description = "Assistant de demandes de prix de réapprovisionnement"

    product_tmpl_ids = fields.Many2many(
        "product.template",
        string="Produits à réapprovisionner",
        required=True,
    )

    def action_create_rfqs(self):
        self.ensure_one()
        grouped = defaultdict(list)
        for template in self.product_tmpl_ids:
            quantity = template.sr_suggested_qty
            if quantity <= 0:
                continue
            sellers = template.seller_ids.filtered(lambda seller: seller.partner_id)
            sellers = sellers.sorted(
                key=lambda seller: (
                    -seller.partner_id.sr_supplier_score,
                    seller.delay,
                    seller.sequence,
                )
            )
            if sellers:
                # A suggestion below the supplier minimum is rounded up instead of being dropped.
                grouped[sellers[0].partner_id].append(
                    (template, sellers[0], max(quantity, sellers[0].min_qty))
                )

        if not grouped:
            raise UserError(_("Aucun produit sélectionné n'a de quantité positive et de fournisseur adapté."))

        purchase_orders = self.env["purchase.order"]
        for partner, rows in grouped.items():
            order = self.env["purchase.order"].create({
                "partner_id": partner.id,
                "origin": _("Alya Skin - Réapprovisionnement intelligent"),
            })
            for template, seller, quantity in rows:
                product = template.product_variant_id
                self.env["purchase.order.line"].create({
                    "order_id": order.id,
                    "product_id": product.id,
                    "name": product.display_name,
                    "product_qty": quantity,
                    "product_uom_id": template.uom_id.id,
                    "price_unit": seller.price,
                    "date_planned": fields.Datetime.now() + timedelta(days=seller.delay),
                })
            purchase_orders |= order

        return {
            "type": "ir.actions.act_window",
            "name": _("Demandes de prix créées"),
            "res_model": "purchase.order",
            "view_mode": "list,form",
            "domain": [("id", "in", purchase_orders.ids)],
            "target": "current",
        }
