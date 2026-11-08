import json
import os
from unittest.mock import MagicMock, patch

from lxml import etree

from odoo.exceptions import AccessError, UserError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

from odoo.addons.alyaskin_ai_advisor.models import ai_service as ai_service_module

POST = "odoo.addons.alyaskin_ai_advisor.models.ai_providers.requests.post"
FAKE_KEY = "cle-admin-ne-jamais-afficher"
SECRET_FIELDS = {"api_key", "alyaskin_ai_api_key", "analysis_json", "answers_json", "photo", "image"}


def _gemini_reply(payload):
    response = MagicMock(status_code=200)
    response.json.return_value = {
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(payload)}]}}],
        "usageMetadata": {"promptTokenCount": 1500, "candidatesTokenCount": 200},
    }
    return response


class AlyaAdminCase(TransactionCase):
    def setUp(self):
        super().setUp()
        self.manager = new_test_user(self.env, "alya_gestionnaire", groups="alya_admin.group_alya_manager")
        self.admin = new_test_user(self.env, "alya_admin_test", groups="alya_admin.group_alya_admin")
        self.params = self.env["ir.config_parameter"].sudo()
        self.params.set_param("alyaskin_ai.provider", "gemini")
        self.params.set_param("alyaskin_ai.model", "")
        self.params.set_param("alyaskin_ai.tier", "free")
        self.params.set_param("alyaskin_ai.api_key", "")
        ai_service_module._HOURLY_CALLS.clear()
        env_patch = patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY})
        env_patch.start()
        self.addCleanup(env_patch.stop)


@tagged("post_install", "-at_install")
class TestAlyaAdminSecurity(AlyaAdminCase):
    def test_manager_cannot_open_the_ai_configuration(self):
        with self.assertRaises(AccessError):
            self.env["alya.ai.config"].with_user(self.manager).create({})
        with self.assertRaises(AccessError):
            self.env["alya.ai.config"].with_user(self.manager).action_open_config()
        with self.assertRaises(AccessError):
            self.env["alya.shop3d.config"].with_user(self.manager).browse(self.env.ref("alya_admin.shop3d_config").id).read(["enabled"])
        config_menu = self.env.ref("alya_admin.menu_alya_config")
        visible = self.env["ir.ui.menu"].with_user(self.manager)._visible_menu_ids()
        self.assertNotIn(config_menu.id, visible)
        self.assertIn(self.env.ref("alya_admin.menu_alya_dashboard").id, visible)
        self.assertIn(config_menu.id, self.env["ir.ui.menu"].with_user(self.admin)._visible_menu_ids())

    def test_catalog_menu_uses_standard_actions_with_role_rights(self):
        Menu = self.env["ir.ui.menu"]
        expected = {
            "alya_admin.menu_alya_catalog_products": "website_sale.product_template_action_website",
            "alya_admin.menu_alya_catalog_stock": "stock.action_view_inventory_tree",
            "alya_admin.menu_alya_catalog_receipts": "stock.action_picking_tree_incoming",
        }
        for menu_xmlid, action_xmlid in expected.items():
            menu = self.env.ref(menu_xmlid)
            self.assertEqual(menu.action, self.env.ref(action_xmlid))
            for user in (self.manager, self.admin):
                self.assertIn(menu.id, Menu.with_user(user)._visible_menu_ids(), (menu_xmlid, user.login))
        Product = self.env["product.template"]
        # Gestionnaire : lecture des produits, comptage du stock et réceptions.
        self.assertTrue(Product.with_user(self.manager).has_access("read"))
        self.assertFalse(Product.with_user(self.manager).has_access("create"))
        self.assertTrue(self.env["stock.quant"].with_user(self.manager).has_access("write"))
        self.assertTrue(self.env["stock.picking"].with_user(self.manager).has_access("write"))
        # Administrateur : création, prix et publication sur le site.
        product = Product.with_user(self.admin).create({"name": "Produit admin Alya", "list_price": 99})
        product.write({"list_price": 120, "is_published": True})
        self.assertTrue(product.is_published)
        self.assertFalse(self.admin.has_group("base.group_system"))

    def test_manager_reads_analyses_but_cannot_erase_them(self):
        analysis = self._paid_analysis()
        self.assertTrue(analysis.with_user(self.manager).read(["state", "alya_provider"]))
        with self.assertRaises(AccessError):
            analysis.with_user(self.manager).action_alya_erase_data()
        analysis.with_user(self.admin).action_alya_erase_data()
        self.assertEqual(analysis.state, "deleted")
        # Une fois effacée, l'analyse sort de la liste du gestionnaire (règle d'enregistrement).
        self.assertFalse(self.env["alyaskin.skin.analysis"].with_user(self.manager).search([("id", "=", analysis.id)]))
        self.assertTrue(self.env["alyaskin.skin.analysis"].with_user(self.admin).search([("id", "=", analysis.id)]))

    def test_admin_configuration_shows_the_key_state_never_its_value(self):
        config = self.env["alya.ai.config"].with_user(self.admin)._alya_default_config()
        self.assertEqual(config.provider, "gemini")
        self.assertEqual(config.key_status, "Présente")
        self.assertEqual(config.key_variable, "GEMINI_API_KEY")
        values = config.read()[0]
        self.assertNotIn(FAKE_KEY, json.dumps(values, default=str))
        config.write({"tier": "paid", "hourly_cap": 25})
        self.assertEqual(self.params.get_param("alyaskin_ai.tier"), "paid")
        self.assertEqual(self.params.get_param("alyaskin_ai.hourly_cap"), "25")
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            config.invalidate_recordset()
            self.assertEqual(config.key_status, "Absente")

    def test_menu_always_opens_the_single_saved_configuration(self):
        Config = self.env["alya.ai.config"].with_user(self.admin)
        first = Config.action_open_config()
        self.assertTrue(first["res_id"])
        self.assertEqual(Config.browse(first["res_id"]).provider, "gemini")
        # Une valeur changée ailleurs (Réglages) est relue ; la fiche reste la même.
        self.params.set_param("alyaskin_ai.provider", "anthropic")
        second = Config.action_open_config()
        self.assertEqual(second["res_id"], first["res_id"])
        self.assertEqual(Config.browse(second["res_id"]).provider, "anthropic")
        self.assertEqual(self.env["alya.ai.config"].sudo().search_count([]), 1)
        with self.assertRaises(UserError):
            Config.create({})
        menu_action = self.env.ref("alya_admin.menu_alya_ai_config").action
        self.assertEqual(menu_action._name, "ir.actions.server")
        result = menu_action.with_user(self.admin).run()
        self.assertEqual(result["res_id"], first["res_id"])

    def test_test_connection_sends_a_text_request_and_hides_the_key(self):
        config = self.env["alya.ai.config"].with_user(self.admin)._alya_default_config()
        ok = MagicMock(status_code=200)
        ok.json.return_value = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "OK"}]}}]}
        with patch(POST, return_value=ok) as post:
            config.action_test_connection()
        self.assertIn("Connexion réussie", config.test_result)
        body = post.call_args.kwargs["json"]
        self.assertNotIn("inlineData", json.dumps(body))
        self.assertNotIn(FAKE_KEY, post.call_args.args[0])
        with patch(POST, return_value=MagicMock(status_code=403)):
            config.action_test_connection()
        self.assertIn("Clé refusée", config.test_result)
        self.assertNotIn(FAKE_KEY, config.test_result)

    def test_no_view_exposes_the_key_or_the_photo(self):
        views = self.env["ir.ui.view"].search([("model_data_id.module", "=", "alya_admin")])
        self.assertTrue(views)
        for view in views:
            if view.type == "qweb":
                continue
            arch = etree.fromstring(self.env[view.model].with_user(self.admin).get_views([(view.id, view.type)])["views"][view.type]["arch"])
            names = {node.get("name") for node in arch.iter("field")}
            self.assertFalse(names & SECRET_FIELDS, "%s affiche %s" % (view.xml_id, names & SECRET_FIELDS))
        binary = [name for name, field in self.env["alyaskin.skin.analysis"]._fields.items() if field.type in ("binary", "image")]
        self.assertFalse(binary, "Aucune photo ne doit être stockée sur l'analyse")

    def _paid_analysis(self):
        partner = self.env["res.partner"].create({"name": "Cliente admin", "email": "admin-alya@example.invalid"})
        service = self.env.ref("alyaskin_ai_advisor.analysis_service_product")
        order = self.env["sale.order"].create({
            "partner_id": partner.id,
            "website_id": self.env["website"].search([], limit=1).id,
            "order_line": [(0, 0, {"product_id": service.product_variant_id.id})],
        })
        provider = self.env["payment.provider"].search([("code", "=", "demo")], limit=1)
        tx = self.env["payment.transaction"].create({
            "provider_id": provider.id,
            "payment_method_id": (provider.payment_method_ids[:1] or self.env["payment.method"].search(
                [("code", "=", "demo")], limit=1)).id,
            "amount": order.amount_total,
            "currency_id": order.currency_id.id,
            "partner_id": partner.id,
            "reference": "ALYA-ADMIN-%s" % order.id,
            "sale_order_ids": [(6, 0, order.ids)],
        })
        tx._set_done()
        tx._post_process()
        return self.env["alyaskin.skin.analysis"].search([("sale_order_id", "=", order.id)])


@tagged("post_install", "-at_install")
class TestAlyaAdminJournal(AlyaAdminCase):
    def test_each_provider_call_is_journaled_without_secret(self):
        analysis = TestAlyaAdminSecurity._paid_analysis(self)
        payload = self.env["alyaskin.ai.service"]._mock_payload()
        with patch(POST, return_value=_gemini_reply(payload)):
            self.env["alyaskin.ai.service"].analyze_photo(b"jpeg", "image/jpeg", reference=analysis.sale_order_id.name)
        call = self.env["alya.ai.call"].search([("analysis_id", "=", analysis.id)])
        self.assertEqual(len(call), 1)
        self.assertEqual((call.status, call.provider, call.model_name), ("ok", "gemini", "gemini-3.5-flash-lite"))
        self.assertEqual((call.tokens_input, call.tokens_output), (1500, 200))
        # 1 500 × 0,30 $ + 200 × 2,50 $ par million, au taux de 10 DH.
        self.assertAlmostEqual(call.cost, 0.0095, places=4)
        self.assertNotIn(FAKE_KEY, json.dumps(call.read()[0], default=str))
        self.assertEqual(analysis.alya_failures, 0)
        self.assertGreater(analysis.alya_cost, 0)

        # Pas d'assertRaises d'Odoo : son point de sauvegarde annulerait aussi l'entrée du journal.
        with patch(POST, return_value=MagicMock(status_code=429)):
            try:
                self.env["alyaskin.ai.service"].analyze_photo(b"jpeg", "image/jpeg", reference=analysis.sale_order_id.name)
            except UserError as exc:
                self.assertIn("très sollicité", str(exc))
            else:
                self.fail("Une erreur 429 doit être signalée à la cliente")
        analysis.invalidate_recordset()
        self.assertEqual(analysis.alya_failures, 1)

    def test_dashboard_counts_alerts_critical_products_and_ai_calls(self):
        dashboard = self.env.ref("alya_admin.dashboard_main").with_user(self.manager)
        before = (dashboard.pending_alert_count, dashboard.ai_month_analyses)
        product = self.env["product.template"].create({"name": "Sérum test admin", "is_storable": True})
        self.env["stock.notify.request"].create({"product_tmpl_id": product.id, "email": "attente@example.invalid"})
        self.env["alya.ai.call"].create({"provider": "gemini", "model_name": "gemini-3.5-flash-lite", "status": "ok", "cost": 0.01})
        dashboard.invalidate_recordset()
        self.assertEqual(dashboard.pending_alert_count, before[0] + 1)
        self.assertEqual(dashboard.ai_month_analyses, before[1] + 1)
        self.assertIn("Google (Gemini)", dashboard.ai_mode)
        for method in ("action_open_sales_today", "action_open_critical", "action_open_alerts", "action_open_ai_calls"):
            self.assertEqual(getattr(dashboard, method)()["type"], "ir.actions.act_window")

    def test_relaunch_puts_errors_back_in_the_queue(self):
        product = self.env["product.template"].create({"name": "Crème test relance", "is_storable": True})
        request = self.env["stock.notify.request"].create({"product_tmpl_id": product.id, "email": "erreur@example.invalid"})
        request.write({"state": "error", "error_message": "SMTP"})
        request.with_user(self.manager).action_alya_relaunch()
        self.assertEqual(request.state, "pending")
        self.assertFalse(request.error_message)


@tagged("post_install", "-at_install")
class TestAlyaAdminShop3D(HttpCase):
    def setUp(self):
        super().setUp()
        self.config = self.env.ref("alya_admin.shop3d_config")
        self.category = self.env["product.category"].create({"name": "Catégorie test 3D"})
        self.product = self.env["product.template"].create({
            "name": "Produit test 3D", "categ_id": self.category.id, "list_price": 120,
            "sale_ok": True, "is_published": True, "type": "consu",
        })

    def _products(self):
        return {item["template_id"]: item for item in self.url_open("/boutique-3d/products").json()["products"]}

    def test_mapping_and_hidden_products_apply_to_the_visit(self):
        self.assertEqual(self._products()[self.product.id]["aisle"], "07", "Catégorie non rangée : rayon 07")
        self.env.ref("alya_admin.shop3d_aisle_02").category_ids = [(4, self.category.id)]
        self.assertEqual(self._products()[self.product.id]["aisle"], "02")
        self.config.hidden_product_ids = [(4, self.product.id)]
        self.assertNotIn(self.product.id, self._products())
        # La boutique classique n'est pas concernée.
        self.assertEqual(self.url_open("/shop").status_code, 200)

    def test_switch_disables_the_visit_and_hides_the_menu(self):
        self.config.enabled = False
        response = self.url_open("/boutique-3d", allow_redirects=False)
        self.assertIn(response.status_code, (302, 303))
        self.assertTrue(response.headers["Location"].endswith("/shop"))
        self.assertEqual(self.url_open("/boutique-3d/products").status_code, 404)
        home = self.url_open("/").text
        self.assertNotIn('role="menuitem" href="/boutique-3d"', home)
        self.assertNotIn('href="/boutique-3d"', home, "Le lien de l'accueil disparaît aussi")
        self.config.enabled = True
        self.assertEqual(self.url_open("/boutique-3d?forcer=1").status_code, 200)
        self.assertIn('href="/boutique-3d"', self.url_open("/").text)
