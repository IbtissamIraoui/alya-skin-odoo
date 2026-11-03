from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged
from odoo.addons.smart_replenishment.report.pdf_generator import build_replenishment_pdf


@tagged("-at_install", "post_install")
class TestSmartReplenishment(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ProductTemplate = cls.env["product.template"]

    def test_alert_levels(self):
        get_level = self.ProductTemplate._sr_alert_level
        self.assertEqual(get_level(120, 100, 12, 5, True), "normal")
        self.assertEqual(get_level(90, 100, 10, 5, True), "attention")
        self.assertEqual(get_level(50, 100, 10, 5, True), "critical")
        self.assertEqual(get_level(10, 100, 4, 5, True), "critical")
        self.assertEqual(get_level(0, 0, 0, 0, False), "critical")

    def test_alert_activity_is_not_duplicated(self):
        product = self.ProductTemplate.create({
            "name": "Produit test alerte",
            "type": "consu",
            "is_storable": True,
            "base_unit_count": 1,
        })
        product._sr_schedule_level_activity("attention")
        product._sr_schedule_level_activity("attention")
        model_id = self.env["ir.model"]._get_id("product.template")
        activities = self.env["mail.activity"].search([
            ("res_model_id", "=", model_id),
            ("res_id", "=", product.id),
            ("summary", "=", "Réapprovisionnement : Attention"),
        ])
        self.assertEqual(len(activities), 1)

    def test_rfq_uses_best_supplier_and_suggested_quantity(self):
        product = self.ProductTemplate.create({
            "name": "Produit test RFQ",
            "type": "consu",
            "is_storable": True,
            "purchase_ok": True,
            "sr_suggested_qty": 7,
            "base_unit_count": 1,
        })
        vendor = self.env["res.partner"].create({
            "name": "Fournisseur test Alya",
            "company_type": "company",
            "supplier_rank": 1,
        })
        self.env["product.supplierinfo"].create({
            "partner_id": vendor.id,
            "product_tmpl_id": product.id,
            "price": 12.5,
            "delay": 4,
            "min_qty": 1,
        })
        wizard = self.env["smart.replenishment.rfq.wizard"].create({
            "product_tmpl_ids": [(6, 0, product.ids)],
        })
        action = wizard.action_create_rfqs()
        orders = self.env["purchase.order"].search([
            ("origin", "=", "Alya Skin - Réapprovisionnement intelligent"),
            ("partner_id", "=", vendor.id),
        ])
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders.order_line.product_qty, 7)
        self.assertEqual(orders.order_line.product_id.product_tmpl_id, product)
        self.assertEqual(action["res_model"], "purchase.order")

    def test_supplier_without_history_starts_at_fifty(self):
        vendor = self.env["res.partner"].create({
            "name": "Fournisseur sans historique",
            "company_type": "company",
            "supplier_rank": 1,
        })
        vendor._compute_sr_supplier_scores()
        self.assertEqual(vendor.sr_punctuality_score, 50.0)
        self.assertEqual(vendor.sr_quantity_score, 50.0)
        self.assertEqual(vendor.sr_price_score, 50.0)
        self.assertEqual(vendor.sr_supplier_score, 50.0)

    def test_abc_includes_products_without_revenue_as_class_c(self):
        product = self.ProductTemplate.create({
            "name": "Produit Alya sans vente pour ABC",
            "type": "consu",
            "is_storable": True,
            "base_unit_count": 1,
        })
        self.env["smart.replenishment.abc.line"].action_refresh()
        line = self.env["smart.replenishment.abc.line"].search([
            ("product_tmpl_id", "=", product.id),
            ("company_id", "=", self.env.company.id),
        ], limit=1)
        self.assertTrue(line)
        self.assertEqual(line.revenue, 0.0)
        self.assertEqual(line.abc_class, "c")

        lines = self.env["smart.replenishment.abc.line"].search([
            ("company_id", "=", self.env.company.id),
        ])
        cumulative = 0.0
        for report_line in lines:
            cumulative += report_line.revenue
            self.assertAlmostEqual(report_line.cumulative_revenue, cumulative, places=2)

    def test_abc_all_zero_revenue_defaults_to_class_c(self):
        ABCLine = self.env["smart.replenishment.abc.line"]
        self.assertEqual(ABCLine._abc_class_for(0.0, 0.0), "c")
        self.assertEqual(ABCLine._abc_class_for(0.0, 1250.0), "a")
        self.assertEqual(ABCLine._abc_class_for(0.80, 1250.0), "b")
        self.assertEqual(ABCLine._abc_class_for(0.95, 1250.0), "c")

    def test_stock_user_can_read_but_cannot_change_abc_report(self):
        product = self.ProductTemplate.create({
            "name": "Produit ABC lecture seule",
            "type": "consu",
            "is_storable": True,
            "base_unit_count": 1,
        })
        line = self.env["smart.replenishment.abc.line"].create({
            "product_tmpl_id": product.id,
            "revenue": 0.0,
            "cumulative_revenue": 0.0,
            "cumulative_percent": 0.0,
            "abc_class": "c",
            "company_id": self.env.company.id,
        })
        stock_user = self.env["res.users"].create({
            "name": "Lecteur ABC de test",
            "login": "test.abc.readonly",
            "company_id": self.env.company.id,
            "company_ids": [(6, 0, [self.env.company.id])],
            "group_ids": [(6, 0, [
                self.env.ref("base.group_user").id,
                self.env.ref("stock.group_stock_user").id,
            ])],
        })
        user_lines = self.env["smart.replenishment.abc.line"].with_user(stock_user)
        self.assertEqual(user_lines.search_count([("id", "=", line.id)]), 1)
        with self.assertRaises(AccessError):
            user_lines.browse(line.id).write({"cumulative_percent": 10.0})
        with self.assertRaises(AccessError):
            user_lines.action_refresh()

    def test_pdf_action_and_reportlab_payload(self):
        product = self.ProductTemplate.create({
            "name": "Produit test PDF",
            "default_code": "ALY-PDF-TEST",
            "type": "consu",
            "is_storable": True,
            "sr_alert_level": "critical",
            "sr_suggested_qty": 6,
            "base_unit_count": 1,
        })
        action = product.action_download_replenishment_pdf()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertEqual(action["url"], f"/smart_replenishment/replenishment-pdf/{product.id}")
        payload = build_replenishment_pdf(product)
        self.assertTrue(payload.startswith(b"%PDF-1."))
        self.assertTrue(payload.endswith(b"%%EOF\n"))

    def test_automatic_rfq_does_not_duplicate_open_requests(self):
        product = self.ProductTemplate.create({
            "name": "Produit critique test RFQ automatique",
            "type": "consu",
            "is_storable": True,
            "purchase_ok": True,
            "sr_suggested_qty": 3,
            "base_unit_count": 1,
        })
        vendor = self.env["res.partner"].create({
            "name": "Fournisseur RFQ automatique",
            "company_type": "company",
            "supplier_rank": 1,
        })
        self.env["product.supplierinfo"].create({
            "partner_id": vendor.id,
            "product_tmpl_id": product.id,
            "price": 9.0,
            "delay": 5,
            "min_qty": 1,
        })
        Product = self.ProductTemplate.with_context(active_test=False)
        Product._sr_create_auto_rfqs(product)
        Product._sr_create_auto_rfqs(product)
        requests = self.env["purchase.order"].search([
            ("partner_id", "=", vendor.id),
            ("origin", "=", "Alya Skin - Réapprovisionnement intelligent"),
            ("order_line.product_id.product_tmpl_id", "=", product.id),
            ("state", "in", ("draft", "sent", "to approve")),
        ])
        self.assertEqual(len(requests), 1)

    def test_rfq_rounds_up_to_the_supplier_minimum(self):
        product = self.ProductTemplate.create({
            "name": "Produit test minimum fournisseur",
            "type": "consu",
            "is_storable": True,
            "purchase_ok": True,
            "sr_suggested_qty": 3,
            "base_unit_count": 1,
        })
        vendor = self.env["res.partner"].create({
            "name": "Fournisseur test minimum",
            "company_type": "company",
            "supplier_rank": 1,
        })
        self.env["product.supplierinfo"].create({
            "partner_id": vendor.id,
            "product_tmpl_id": product.id,
            "price": 10.0,
            "delay": 2,
            "min_qty": 12,
        })
        wizard = self.env["smart.replenishment.rfq.wizard"].create({
            "product_tmpl_ids": [(6, 0, product.ids)],
        })
        wizard.action_create_rfqs()
        line = self.env["purchase.order.line"].search([("product_id.product_tmpl_id", "=", product.id)])
        self.assertEqual(line.product_qty, 12)

    def test_level_change_closes_the_previous_activity(self):
        product = self.ProductTemplate.create({
            "name": "Produit test changement de niveau",
            "type": "consu",
            "is_storable": True,
            "base_unit_count": 1,
        })
        model_id = self.env["ir.model"]._get_id("product.template")

        def open_summaries():
            return self.env["mail.activity"].search([
                ("res_model_id", "=", model_id), ("res_id", "=", product.id),
            ]).mapped("summary")

        product._sr_schedule_level_activity("critical")
        product._sr_schedule_level_activity("attention")
        self.assertEqual(open_summaries(), ["Réapprovisionnement : Attention"])
        product._sr_schedule_level_activity("normal")
        self.assertFalse(open_summaries())

    def test_abc_ignores_services_and_delivery_fees(self):
        service = self.ProductTemplate.create({
            "name": "Service test hors ABC",
            "type": "service",
            "list_price": 1000,
        })
        order = self.env["sale.order"].create({
            "partner_id": self.env["res.partner"].create({"name": "Client test ABC"}).id,
            "order_line": [(0, 0, {"product_id": service.product_variant_id.id, "product_uom_qty": 1})],
        })
        order.action_confirm()
        self.env["smart.replenishment.abc.line"].action_refresh()
        self.assertFalse(self.env["smart.replenishment.abc.line"].search([
            ("product_tmpl_id", "=", service.id),
        ]))
