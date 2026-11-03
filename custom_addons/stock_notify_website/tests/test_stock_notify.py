from lxml import html
from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, TransactionCase, tagged


class TestStockNotify(TransactionCase):

    def _stock(self, products):
        location = self.env["stock.warehouse"].search([], limit=1).lot_stock_id
        for product in products:
            self.env["stock.quant"]._update_available_quantity(
                product.product_variant_id, location, 5
            )

    def _category(self, name):
        # The guide matches categories by name; a fresh database has no demo catalogue.
        Category = self.env["product.category"]
        return Category.search([("name", "=", name)], limit=1) or Category.create({"name": name})

    def test_email_is_normalized(self):
        Request = self.env["stock.notify.request"]
        self.assertEqual(Request._normalize_email("  Client@Example.MA "), "client@example.ma")
        self.assertFalse(Request._normalize_email("pas-une-adresse"))

    def test_invalid_address_is_rejected(self):
        product = self.env["product.template"].create({
            "name": "Produit test notification",
            "type": "consu",
            "is_storable": True,
        })
        with self.assertRaises(ValidationError):
            self.env["stock.notify.request"].create({
                "product_tmpl_id": product.id,
                "email": "adresse invalide",
            })

    def test_delivery_error_can_be_retried(self):
        product = self.env["product.template"].create({
            "name": "Produit test échec courriel",
            "type": "consu",
            "is_storable": True,
        })
        mail = self.env["mail.mail"].create({
            "email_to": "client@example.invalid",
            "subject": "Test file Alya",
            "body_html": "<p>Test</p>",
        })
        mail.state = "exception"
        request = self.env["stock.notify.request"].create({
            "product_tmpl_id": product.id,
            "email": "client@example.invalid",
        })
        request.write({"state": "notified", "mail_id": mail.id})

        self.env["stock.notify.request"]._cron_notify_back_in_stock()
        self.assertEqual(request.state, "error")
        self.assertTrue(request.error_message)
        request.action_retry()
        self.assertEqual(request.state, "pending")

    def test_routine_guide_respects_category_and_budget(self):
        category = self._category("Solaire")
        Product = self.env["product.template"]
        low = Product.create({
            "name": "Solaire Alya accessible",
            "default_code": "TEST-GUIDE-SUN-100",
            "type": "consu",
            "is_storable": True,
            "is_published": True,
            "categ_id": category.id,
            "list_price": 100,
            "base_unit_count": 1,
        })
        high = Product.create({
            "name": "Solaire Alya budget supérieur",
            "default_code": "TEST-GUIDE-SUN-180",
            "type": "consu",
            "is_storable": True,
            "is_published": True,
            "categ_id": category.id,
            "list_price": 180,
            "base_unit_count": 1,
        })
        self._stock(low | high)

        guide = self.env["alyaskin.routine.guide"].sudo()
        affordable = guide.recommend_products(["sun"], "sensitive", 150)
        self.assertTrue(affordable["within_budget"])
        self.assertEqual(affordable["skin_profile"], "Sensible ou réactive")
        self.assertTrue(affordable["sensitive_profile"])
        self.assertEqual(affordable["products"].mapped("default_code"), ["TEST-GUIDE-SUN-100"])

        no_match = guide.recommend_products(["sun"], "dry", 70)
        self.assertFalse(no_match["within_budget"])
        self.assertEqual(no_match["products"][0].default_code, "TEST-GUIDE-SUN-100")

    def test_routine_guide_combines_concerns(self):
        categories = self._category("Hydratants et crèmes") | self._category("Solaire")
        products = self.env["product.template"]
        for category in categories:
            products |= products.create({
                "name": "Guide multi catégorie %s" % category.name,
                "default_code": "TEST-GUIDE-MULTI-%s" % category.id,
                "type": "consu",
                "is_storable": True,
                "is_published": True,
                "categ_id": category.id,
                "list_price": 90,
                "base_unit_count": 1,
            })
        self._stock(products)
        result = self.env["alyaskin.routine.guide"].sudo().recommend_products(
            ["hydrate", "sun"], "combination", 100
        )
        self.assertEqual(len(result["goals"]), 2)
        self.assertEqual(set(result["products"].mapped("categ_id.name")), {
            "Hydratants et crèmes", "Solaire",
        })

    def test_local_advisor_builds_a_complete_routine_without_photo_api(self):
        result = self.env["alyaskin.routine.guide"].sudo().advise_from_answers(
            ["imperfections", "spots"], "sensitive", 250
        )
        self.assertTrue(result["valid"])
        self.assertTrue(result["local_only"])
        self.assertEqual([item["category"] for item in result["goals"]], [
            "Nettoyants et toniques", "Hydratants et crèmes",
            "Sérums et essences", "Solaire",
        ])
        self.assertIn("SPF 30+", result["morning_steps"][-1])
        self.assertTrue(result["evening_steps"])
        self.assertIn("Introduisez un seul nouveau produit", result["advice_note"])

    def test_local_advisor_rejects_unknown_concerns(self):
        guide = self.env["alyaskin.routine.guide"].sudo()
        self.assertFalse(guide.advise_from_answers([], "dry")["valid"])
        self.assertFalse(guide.advise_from_answers(["diagnose_cancer"], "dry")["valid"])

    def test_guide_never_suggests_out_of_stock_products(self):
        category = self.env["product.category"].search([("name", "=", "Solaire")], limit=1)
        missing = self.env["product.template"].create({
            "name": "Solaire en rupture", "type": "consu", "is_storable": True,
            "is_published": True, "categ_id": category.id, "list_price": 1,
        })
        result = self.env["alyaskin.routine.guide"].sudo().recommend_products(["sun"], "dry", None)
        self.assertNotIn(missing, result["products"])

    def test_free_guide_gives_indication_needs_tips_and_routine(self):
        guide = self.env["alyaskin.routine.guide"].sudo()
        result = guide.free_guide("unsure", "sometimes", "yes", ["sebum", "sun"], "18_25", None)
        self.assertEqual(result["indication"], "Plutôt grasse ou mixte, à confirmer")
        self.assertEqual(len(result["needs_text"]), 2)
        self.assertTrue(result["morning_steps"] and result["evening_steps"])
        self.assertTrue(any("nouveau produit à la fois" in tip for tip in result["tips"]))


@tagged("post_install", "-at_install")
class TestStockNotifyForm(HttpCase):

    def test_duplicate_request_answers_like_a_new_one(self):
        product = self.env["product.template"].create({
            "name": "Produit test rupture formulaire",
            "type": "consu",
            "is_storable": True,
            "is_published": True,
            "website_published": True,
        })
        page = self.url_open(product.website_url)
        csrf_token = html.fromstring(page.text).xpath('//input[@name="csrf_token"]/@value')[0]
        data = {"csrf_token": csrf_token, "product_tmpl_id": product.id, "email": "Client@Example.invalid"}
        first = self.url_open("/shop/stock-notify", data=data)
        second = self.url_open("/shop/stock-notify", data=data)
        self.assertIn("stock_notify=success", first.url)
        self.assertIn("stock_notify=success", second.url)
        self.assertEqual(self.env["stock.notify.request"].search_count([
            ("product_tmpl_id", "=", product.id),
        ]), 1)
