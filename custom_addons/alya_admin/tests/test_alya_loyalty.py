from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAlyaSecondOrderCoupon(TransactionCase):
    """Bon de 10 % après la première commande payée sur le site (programme standard next_order_coupons)."""

    def setUp(self):
        super().setUp()
        self.program = self.env.ref("alya_admin.loyalty_program_second_order")
        self.website = self.program.website_id
        self.partner = self.env["res.partner"].create({"name": "Cliente fidélité", "email": "fidelite@example.test"})
        self.cream = self.env["product.product"].create({
            "name": "Crème test fidélité", "type": "consu", "list_price": 150.0, "taxes_id": [(5, 0, 0)],
        })
        self.analysis = self.env.ref("alyaskin_ai_advisor.analysis_service_product").product_variant_id

    def _order(self, *lines):
        order = self.env["sale.order"].create({
            "partner_id": self.partner.id,
            "website_id": self.website.id,
            "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 1}) for product in lines],
        })
        order._update_programs_and_rewards()
        return order

    def _confirm(self, order):
        order._update_programs_and_rewards()
        order.action_confirm()
        return order

    def test_program_matches_the_rules(self):
        self.assertEqual(self.program.program_type, "next_order_coupons")
        self.assertEqual(self.program.applies_on, "future")
        self.assertFalse(self.program.sale_ok)
        self.assertEqual(self.program.rule_ids.minimum_amount, 100)
        self.assertEqual(self.program.reward_ids.discount, 10)
        self.assertEqual(self.program.reward_ids.required_points, 1)
        self.assertEqual(self.program.alya_coupon_validity_days, 30)
        # Aucune pièce jointe PDF : son rendu bloquerait la confirmation sans wkhtmltopdf.
        template = self.program.communication_plan_ids.mail_template_id
        self.assertEqual(template, self.env.ref("alya_admin.mail_template_second_order_coupon"))
        self.assertFalse(template.report_template_ids)
        menu = self.env.ref("alya_admin.menu_alya_second_order_program")
        self.assertEqual(menu.parent_id, self.env.ref("alya_admin.menu_alya_shop"))
        self.assertEqual(menu.action.res_id, self.program.id)

    def test_first_order_coupon_is_used_once_on_the_next_order(self):
        first = self._confirm(self._order(self.cream))
        coupon = first._alya_next_order_coupons()
        self.assertEqual(len(coupon), 1)
        self.assertEqual(coupon.points, 1)
        self.assertEqual(coupon.partner_id, self.partner)
        self.assertEqual(coupon.expiration_date, fields.Date.context_today(coupon) + timedelta(days=30))
        self.assertIn(coupon, self.env["loyalty.card"]._alya_portal_coupons(self.partner))
        mail = self.env["mail.mail"].search([("model", "=", "loyalty.card"), ("res_id", "=", coupon.id)])
        self.assertEqual(len(mail), 1)
        self.assertIn(coupon.code, str(mail.body_html))

        # Deuxième commande : crème + analyse ; la remise ne porte que sur la crème.
        second = self._order(self.cream, self.analysis)
        rewards = second._try_apply_code(coupon.code)
        self.assertNotIn("error", rewards)
        second._apply_program_reward(rewards[coupon], coupon)
        discount = second.order_line.filtered("is_reward_line")
        self.assertAlmostEqual(sum(discount.mapped("price_subtotal")), -15.0)
        self._confirm(second)
        self.assertEqual(coupon.points, 0)
        # Pas de nouveau bon : ce n'est plus la première commande.
        self.assertFalse(second._alya_next_order_coupons())
        self.assertNotIn(coupon, self.env["loyalty.card"]._alya_portal_coupons(self.partner))

        third = self._order(self.cream)
        result = third._try_apply_code(coupon.code)
        self.assertIn("error", result)
        self.assertFalse(third.order_line.filtered("is_reward_line"))

    def test_analysis_alone_gives_no_coupon_and_does_not_count_as_first_order(self):
        analysis_only = self._confirm(self._order(self.analysis))
        self.assertFalse(analysis_only._alya_next_order_coupons())
        first_real = self._confirm(self._order(self.cream))
        self.assertTrue(first_real._alya_next_order_coupons())

    def test_minimum_amount_ignores_the_analysis(self):
        small = self.env["product.product"].create({
            "name": "Mini test", "type": "consu", "list_price": 60.0, "taxes_id": [(5, 0, 0)],
        })
        # 60 DH de produits + 50 DH d'analyse = 110 DH, mais le minimum de 100 DH ne compte pas l'analyse.
        mixed = self._confirm(self._order(small, self.analysis))
        self.assertFalse(mixed._alya_next_order_coupons())

    def test_backend_orders_do_not_generate_the_coupon(self):
        order = self.env["sale.order"].create({
            "partner_id": self.partner.id,
            "order_line": [(0, 0, {"product_id": self.cream.id, "product_uom_qty": 1})],
        })
        self._confirm(order)
        self.assertFalse(order._alya_next_order_coupons())
