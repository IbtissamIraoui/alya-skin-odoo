from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestShop3DProducts(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Category = cls.env["product.category"]
        cls.cleanser_category = (
            Category.search([("name", "=", "Nettoyants et toniques")], limit=1)
            or Category.create({"name": "Nettoyants et toniques"})
        )
        cls.other_category = Category.create({"name": "Catégorie test 3D"})
        Product = cls.env["product.template"]
        common = {"type": "consu", "is_storable": True, "is_published": True, "sale_ok": True}
        cls.in_stock = Product.create(dict(common, name="Gel test 3D en stock",
                                           categ_id=cls.cleanser_category.id, list_price=120))
        cls.low_stock = Product.create(dict(common, name="Gel test 3D presque épuisé",
                                            categ_id=cls.cleanser_category.id, list_price=90))
        cls.out_of_stock = Product.create(dict(common, name="Gel test 3D en rupture",
                                               categ_id=cls.cleanser_category.id, list_price=80))
        cls.unmapped = Product.create(dict(common, name="Produit test 3D hors rayon",
                                           categ_id=cls.other_category.id, list_price=50))
        cls.unpublished = Product.create(dict(common, name="Produit test 3D non publié",
                                              is_published=False, list_price=70))
        cls.analysis = Product.create({
            "name": "Analyse test 3D", "type": "service", "is_published": True,
            "sale_ok": True, "alya_analysis_service": True, "list_price": 50,
        })
        location = cls.env["stock.warehouse"].search([], limit=1).lot_stock_id
        Quant = cls.env["stock.quant"]
        Quant._update_available_quantity(cls.in_stock.product_variant_id, location, 25)
        Quant._update_available_quantity(cls.low_stock.product_variant_id, location, 3)

    def _payload(self):
        response = self.url_open("/boutique-3d/products")
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/json", response.headers["Content-Type"])
        return response.json()

    def _product(self, payload, template):
        return next((row for row in payload["products"] if row["template_id"] == template.id), None)

    def test_payload_lists_published_products_with_cart_ids(self):
        payload = self._payload()
        row = self._product(payload, self.in_stock)
        self.assertTrue(row)
        self.assertEqual(row["variant_id"], self.in_stock.product_variant_id.id)
        self.assertEqual(row["aisle"], "01")
        self.assertEqual(row["category"], "Nettoyants et toniques")
        self.assertIn("/web/image/product.template/%s/image_256" % self.in_stock.id, row["image_url"])
        self.assertRegex(row["price_label"], r"120[,.]00")
        self.assertEqual(row["price"], 120)
        self.assertEqual(row["variant_count"], 1)
        self.assertEqual([aisle["code"] for aisle in payload["aisles"]],
                         ["01", "02", "03", "04", "05", "06", "07"])

    def test_stock_is_capped_and_out_of_stock_is_flagged(self):
        payload = self._payload()
        plenty = self._product(payload, self.in_stock)
        self.assertTrue(plenty["in_stock"])
        self.assertEqual(plenty["quantity"], 10)
        self.assertEqual(plenty["quantity_label"], "10+")
        few = self._product(payload, self.low_stock)
        self.assertEqual((few["quantity"], few["quantity_label"]), (3, "3"))
        missing = self._product(payload, self.out_of_stock)
        self.assertFalse(missing["in_stock"])
        self.assertEqual(missing["quantity"], 0)

    def test_hidden_products_are_excluded(self):
        payload = self._payload()
        self.assertIsNone(self._product(payload, self.unpublished))
        self.assertIsNone(self._product(payload, self.analysis))

    def test_unmapped_category_goes_to_aisle_07(self):
        self.assertEqual(self._product(self._payload(), self.unmapped)["aisle"], "07")

    def test_empty_sections_stay_empty(self):
        row = self._product(self._payload(), self.in_stock)
        self.assertEqual(row["description"], "")
        self.assertEqual(row["skin_types"], [])
        self.assertEqual(row["concerns"], [])

    def test_page_and_fallback_notice(self):
        page = self.url_open("/boutique-3d")
        self.assertEqual(page.status_code, 200)
        self.assertIn("alya_shop_3d/static/src/js/alya-main.js", page.text)
        fallback = self.url_open("/shop?alya3d=webgl")
        self.assertIn("Réessayer la visite 3D", fallback.text)
        self.assertIn("/boutique-3d?forcer=1", fallback.text)

    def test_cart_summary_is_empty_for_a_new_visitor(self):
        data = self.url_open("/boutique-3d/panier").json()
        self.assertEqual(data["quantity"], 0)
        self.assertRegex(data["amount_label"], r"0[,.]00")

    def test_each_category_lands_in_its_aisle(self):
        Category = self.env["product.category"]
        Product = self.env["product.template"]
        expected = {
            "Sérums et essences": "02", "Hydratants et crèmes": "03", "Solaire": "04",
            "Corps et mains": "07", "Cheveux": "07", "Coffrets": "07",
        }
        created = {}
        for name, aisle in expected.items():
            category = Category.search([("name", "=", name)], limit=1) or Category.create({"name": name})
            created[name] = Product.create({
                "name": f"Produit test 3D {name}", "type": "consu", "is_published": True,
                "sale_ok": True, "categ_id": category.id, "list_price": 100,
            })
        payload = self._payload()
        for name, aisle in expected.items():
            self.assertEqual(self._product(payload, created[name])["aisle"], aisle, name)

    def test_paid_analysis_stays_off_shelves_but_feeds_the_cabin(self):
        service = self.env.ref("alyaskin_ai_advisor.analysis_service_product")
        payload = self._payload()
        self.assertIsNone(self._product(payload, service))
        cabin = payload["services"]["analysis"]
        self.assertEqual(cabin["price"], service.list_price)
        self.assertRegex(cabin["price_label"], r"50[,.]00")
        aisle_06 = next(aisle for aisle in payload["aisles"] if aisle["code"] == "06")
        self.assertEqual(aisle_06["url"], "/guide-routine-premium")

    def test_page_lists_checkout_and_map(self):
        page = self.url_open("/boutique-3d").text
        self.assertIn('value="caisse"', page)
        self.assertIn("data-alya3d-map", page)
        self.assertIn("alya_shop_3d/static/src/js/stations.js", page)
