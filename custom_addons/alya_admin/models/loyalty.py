from datetime import timedelta

from odoo import _, api, fields, models


class LoyaltyProgram(models.Model):
    """Deux réglages ajoutés au programme standard « Coupons pour la prochaine commande »."""

    _inherit = "loyalty.program"

    alya_first_order_only = fields.Boolean(
        string="Première commande uniquement",
        help="Le bon n'est généré que pour la première commande payée de la cliente sur le site "
             "(une commande ne contenant qu'une analyse premium ne compte pas).",
    )
    alya_coupon_validity_days = fields.Integer(
        string="Validité des bons (jours)",
        help="Durée de validité des bons générés, à partir de la confirmation de la commande. 0 : sans limite.",
    )


class LoyaltyCard(models.Model):
    _inherit = "loyalty.card"

    @api.model
    def _alya_portal_coupons(self, partner):
        """Bons de prochaine commande encore utilisables par la cliente (affichage portail)."""
        today = fields.Date.context_today(self)
        return self.sudo().search([
            ("partner_id", "child_of", partner.commercial_partner_id.id),
            ("program_id.program_type", "=", "next_order_coupons"),
            ("program_id.active", "=", True),
            ("points", ">", 0),
            "|", ("expiration_date", "=", False), ("expiration_date", ">=", today),
        ], order="expiration_date, id")

    def _alya_reward_label(self):
        self.ensure_one()
        return ", ".join(self.program_id.reward_ids.mapped("description"))


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _alya_is_returning_customer(self, program):
        """Vrai si la cliente a déjà une commande payée sur le site (avec des produits) ou un bon de ce programme."""
        self.ensure_one()
        partner = self.partner_id.commercial_partner_id
        if not partner or self.partner_id.is_public:
            return False
        Order = self.env["sale.order"].sudo()
        previous = Order.search_count([
            ("id", "!=", self.id),
            ("partner_id", "child_of", partner.id),
            ("state", "=", "sale"),
            ("website_id", "!=", False),
            ("order_line.product_id.type", "=", "consu"),
        ], limit=1)
        if previous:
            return True
        return bool(self.env["loyalty.card"].sudo().search_count([
            ("program_id", "=", program.id),
            ("partner_id", "child_of", partner.id),
            ("order_id", "!=", self.id),
        ], limit=1))

    def _program_check_compute_points(self, programs):
        result = super()._program_check_compute_points(programs)
        for program in programs.filtered("alya_first_order_only"):
            if "error" not in result.get(program, {}) and self._alya_is_returning_customer(program):
                result[program] = {"error": _("Ce bon d'achat est réservé à la première commande sur le site.")}
        return result

    def _alya_set_coupon_expiration(self):
        today = fields.Date.context_today(self)
        for order in self:
            for coupon in order._get_reward_coupons():
                days = coupon.program_id.alya_coupon_validity_days
                if days and not coupon.expiration_date:
                    coupon.sudo().expiration_date = today + timedelta(days=days)

    def _send_reward_coupon_mail(self):
        # La date d'expiration doit figurer dans l'e-mail du bon, envoyé ici à la confirmation.
        self._alya_set_coupon_expiration()
        return super()._send_reward_coupon_mail()

    def _alya_next_order_coupons(self):
        """Bons de prochaine commande générés par cette commande (page de confirmation, portail)."""
        self.ensure_one()
        if self.state != "sale":
            return self.env["loyalty.card"]
        return self.sudo()._get_reward_coupons().filtered(
            lambda coupon: coupon.program_id.program_type == "next_order_coupons"
        )
