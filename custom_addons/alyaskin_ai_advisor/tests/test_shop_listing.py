import base64
from io import BytesIO

from PIL import Image

from odoo.fields import Domain
from odoo.tests import HttpCase, new_test_user, tagged

ANALYSIS_NAME = "Analyse de peau Alya Premium"


@tagged("post_install", "-at_install")
class TestAlyaShopListing(HttpCase):
    """Favoris (point 1) et retrait du service d'analyse des listes de la boutique (point 3)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.service = cls.env.ref("alyaskin_ai_advisor.analysis_service_product")
        cls.cream = cls.env["product.template"].create({
            "name": "Crème test favoris Alya",
            "type": "consu",
            "list_price": 120,
            "sale_ok": True,
            "is_published": True,
            "website_id": cls.website.id,
        })
        cls.client_user = new_test_user(
            cls.env, login="alya_wishlist_client", password="alya_wishlist_client",
            groups="base.group_portal", name="Cliente favoris",
        )

    def _wish(self, template):
        return self.env["product.wishlist"].create({
            "partner_id": self.client_user.partner_id.id,
            "product_id": template.product_variant_id.id,
            "website_id": self.website.id,
            "price": template.list_price,
        })

    # Point 1 ---------------------------------------------------------------------------------

    def test_wishlist_page_without_favourite(self):
        self.authenticate("alya_wishlist_client", "alya_wishlist_client")
        page = self.url_open("/shop/wishlist")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("Crème test favoris Alya", page.text)

    def test_wishlist_page_with_favourite_renders_the_alya_tile(self):
        """La tuile Alya lisait get_product_prices, absent de /shop/wishlist : erreur 500."""
        self._wish(self.cream)
        self.authenticate("alya_wishlist_client", "alya_wishlist_client")
        page = self.url_open("/shop/wishlist")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Crème test favoris Alya", page.text)
        self.assertIn("data-alya-ritual", page.text)
        # La tuile de la grille /shop garde le même rendu.
        self.assertEqual(self.url_open("/shop").status_code, 200)

    # Point 3 ---------------------------------------------------------------------------------

    def test_analysis_service_is_hidden_from_shop_lists(self):
        self.assertTrue(self.service.is_published and self.service.sale_ok)
        for url in ("/shop", "/shop?search=analyse", "/shop?search=Alya+Premium"):
            page = self.url_open(url)
            self.assertEqual(page.status_code, 200, url)
            self.assertNotIn(ANALYSIS_NAME, page.text, url)
        domain = self.website.sale_product_domain()
        self.assertFalse(self.env["product.template"].search_count(domain & Domain("id", "=", self.service.id)))
        self.assertTrue(self.env["product.template"].search_count(domain & Domain("id", "=", self.cream.id)))

    def test_analysis_service_is_hidden_from_search_suggestions(self):
        response = self.make_jsonrpc_request("/website/snippet/autocomplete", {
            "search_type": "products_only", "term": "analyse", "order": "name asc", "limit": 10,
            "options": {"displayImage": True, "displayDescription": True, "displayExtraLink": True,
                        "displayDetail": True, "allowFuzzy": True},
        })
        self.assertNotIn(ANALYSIS_NAME, [result.get("name") for result in response["results"]])

    def test_analysis_service_is_hidden_from_wishlist(self):
        self._wish(self.service)
        self._wish(self.cream)
        self.authenticate("alya_wishlist_client", "alya_wishlist_client")
        page = self.url_open("/shop/wishlist")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn(ANALYSIS_NAME, page.text)
        self.assertIn("Crème test favoris Alya", page.text)

    def test_analysis_service_stays_purchasable_from_its_page(self):
        variant = self.service.product_variant_id
        # Le panier accepte toujours le service (route d'achat inchangée, voir TestAlyaPremiumCheckout).
        order = self.env["sale.order"].create({"partner_id": self.client_user.partner_id.id, "website_id": self.website.id})
        order._cart_add(variant.id, 1)
        self.assertEqual(order.order_line.product_id, variant)

    def test_analysis_product_page_redirects_visitors_to_the_analysis_page(self):
        url = self.service.website_url
        for login in (None, "alya_wishlist_client"):
            if login:
                self.authenticate(login, login)
            response = self.url_open(url, allow_redirects=False)
            self.assertIn(response.status_code, (301, 302, 303), login)
            self.assertTrue(response.headers["Location"].endswith("/guide-routine-premium"), login)
        # Les autres fiches produit restent affichées normalement.
        self.assertEqual(self.url_open(self.cream.website_url, allow_redirects=False).status_code, 200)
        # Les utilisateurs internes gardent l'accès à la fiche (édition du site).
        self.authenticate("admin", "admin")
        self.assertEqual(self.url_open(url, allow_redirects=False).status_code, 200)

    def test_analysis_service_has_a_branded_square_image(self):
        image = Image.open(BytesIO(base64.b64decode(self.service.image_1920)))
        self.assertEqual(image.size, (1024, 1024))
        self.assertEqual(image.getpixel((5, 5))[:3], (0xFB, 0xF4, 0xF2))

    def test_analysis_service_stays_out_of_shop_3d_and_routines(self):
        self.assertFalse(self.service.alya_routine_step)
        response = self.url_open("/boutique-3d/products")
        if response.status_code == 404:  # alya_shop_3d n'est pas une dépendance de ce module
            self.skipTest("Boutique 3D non installée")
        payload = response.json()
        products = payload.get("products", payload)
        self.assertNotIn(ANALYSIS_NAME, [product["name"] for product in products])
