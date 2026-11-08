from io import BytesIO
import json


from dateutil.relativedelta import relativedelta
from lxml import html
from odoo import fields

from PIL import Image

from psycopg2 import IntegrityError

from odoo.exceptions import UserError
from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestAlyaAIAdvisor(TransactionCase):
    def test_mock_is_validated_and_explicitly_demo(self):
        service = self.env["alyaskin.ai.service"]
        payload = service.validate_payload(service._mock_payload())
        self.assertEqual(payload["skin_type_estimate"], "unsure")
        self.assertEqual(payload["photo_quality"], {"ok": True, "issues": []})

    def test_schema_rejects_unapproved_diagnosis(self):
        service = self.env["alyaskin.ai.service"]
        payload = service._mock_payload()
        payload["observations"] = [{"zone": "front", "description": "Cela ressemble à un cancer."}]
        with self.assertRaises(UserError):
            service.validate_payload(payload)

    def test_photo_validation_checks_signature_and_resizes_in_memory(self):
        service = self.env["alyaskin.ai.service"]
        with self.assertRaises(UserError):
            service.prepare_photo(b"not an image")
        image = Image.effect_noise((500, 500), 80).convert("RGB")
        buffer = BytesIO()
        image.save(buffer, format="JPEG")
        prepared, mimetype = service.prepare_photo(buffer.getvalue())
        self.assertEqual(mimetype, "image/jpeg")
        self.assertLessEqual(len(prepared), 4 * 1024 * 1024)

    def test_dermatologist_ranking_filters_thin_review_counts(self):
        service = self.env["alyaskin.dermatologist.service"]
        ranked = service.rank_places([
            {"displayName": {"text": "Cabinet A"}, "rating": 4.9, "userRatingCount": 8},
            {"displayName": {"text": "Cabinet B"}, "rating": 4.6, "userRatingCount": 120},
            {"displayName": {"text": "Cabinet C"}, "rating": 4.8, "userRatingCount": 40},
        ])
        self.assertEqual([row["name"] for row in ranked], ["Cabinet B", "Cabinet C", "Cabinet A"])

    def test_dermatologist_ranking_favours_closer_practices_and_names_its_source(self):
        service = self.env["alyaskin.dermatologist.service"]
        ranked = service.rank_places([
            {"displayName": {"text": "Loin"}, "rating": 4.8, "userRatingCount": 200,
             "location": {"latitude": 33.57, "longitude": -7.59}},
            {"displayName": {"text": "Proche"}, "rating": 4.5, "userRatingCount": 100,
             "location": {"latitude": 33.25, "longitude": -8.50}},
            {"displayName": {"text": "Sans note"}, "location": {"latitude": 33.25, "longitude": -8.50}},
        ], origin=(33.25, -8.50))
        self.assertEqual([row["name"] for row in ranked], ["Proche", "Loin", "Sans note"])
        self.assertEqual(ranked[0]["source"], "Google Places")
        self.assertLess(ranked[0]["distance_km"], 1)
        self.assertIsNone(ranked[2]["rating"])

    def test_dermatologist_search_requires_a_listed_city_or_a_position(self):
        service = self.env["alyaskin.dermatologist.service"]
        with self.assertRaises(UserError):
            service.search(city="Atlantide")
        with self.assertRaises(UserError):
            service.search()
        self.env["ir.config_parameter"].sudo().set_param("alyaskin_ai.google_places_key", "")
        result = service.search(city="El Jadida")
        self.assertFalse(result["configured"])
        self.assertIn("El+Jadida", result["maps_url"])

    def test_unpaid_purchase_never_grants_access_and_expiry_is_enforced(self):
        product = self.env.ref("alyaskin_ai_advisor.analysis_service_product")
        order = self.env["sale.order"].create({
            "partner_id": self.env["res.partner"].create({"name": "Test Alya"}).id,
        })
        line = self.env["sale.order.line"].create({
            "order_id": order.id,
            "product_id": product.product_variant_id.id,
            "name": product.name,
            "product_uom_qty": 1,
            "price_unit": 50,
        })
        entitlement = self.env["alyaskin.skin.analysis"].create({
            "sale_order_line_id": line.id,
        })
        self.assertFalse(entitlement._has_valid_access())
        entitlement.write({"expires_at": fields.Datetime.now() - relativedelta(days=1)})
        self.assertTrue(entitlement._refresh_expiry())
        self.assertEqual(entitlement.state, "expired")

    def test_reportlab_export_is_a_pdf(self):
        from odoo.addons.alyaskin_ai_advisor.report.pdf_generator import build_analysis_pdf

        pdf = build_analysis_pdf(
            {"skin_type_estimate": "unsure", "confidence": 0.2, "observations": []},
            {"budget": "250"},
            {"morning": [], "evening": [], "total": 0},
        )
        self.assertTrue(pdf.startswith(b"%PDF-"))


@tagged("post_install", "-at_install")
class TestAlyaRoutineEngine(TransactionCase):
    def setUp(self):
        super().setUp()
        self.engine = self.env["alyaskin.routine.engine"]
        self.Product = self.env["product.template"]
        self.stock = self.env["stock.warehouse"].search([], limit=1).lot_stock_id
        self.Product.search([("alya_routine_step", "!=", False)]).write({"alya_routine_step": False})
        self.concern = self.env["alyaskin.skin.concern"].search([("key", "=", "dehydration")])
        self.aha = self.env["alyaskin.skin.active"].search([("key", "=", "aha")])
        for step, morning in (("cleanse", True), ("hydrate", True), ("spf", True), ("remove", False)):
            self._product("Test %s" % step, step, 50, morning=morning)

    def _product(self, name, step, price, qty=5, morning=True, **values):
        product = self.Product.create({
            "name": name, "type": "consu", "is_storable": True, "is_published": True,
            "list_price": price, "alya_routine_step": step,
            "alya_use_morning": morning, "alya_use_evening": step != "spf", **values,
        })
        if qty:
            self.env["stock.quant"]._update_available_quantity(
                product.product_variant_id, self.stock, qty
            )
        return product

    def _answers(self, **overrides):
        return {
            "skin_type": "normal", "after_wash": "comfortable", "main_concern": "dehydration",
            "reactivity": "no", "budget": "800", "age_range": "26_35", "makeup": "no",
            "current_routine": "basic", "avoid_actives": [], "avoid_text": "", "city": "", **overrides,
        }

    def _steps(self, routine, moment):
        return [row["step"] for row in routine[moment]]

    def test_routine_follows_the_morning_and_evening_order_of_the_specification(self):
        self._product("Sérum test", "serum", 50, alya_concern_ids=[(6, 0, self.concern.ids)])
        routine = self.engine.build_routine({"concerns": []}, self._answers(makeup="yes"))
        self.assertEqual(self._steps(routine, "morning"), ["cleanse", "serum", "hydrate", "spf"])
        self.assertEqual(self._steps(routine, "evening"), ["remove", "cleanse", "serum", "hydrate"])

    def test_steps_stay_optional(self):
        routine = self.engine.build_routine({"concerns": []}, self._answers())
        self.assertNotIn("serum", self._steps(routine, "morning"))
        self.assertNotIn("remove", self._steps(routine, "evening"))

    def test_every_declared_profile_gets_the_essential_products(self):
        for skin_type in ("dry", "oily", "combination", "normal", "sensitive", "unsure"):
            routine = self.engine.build_routine({"concerns": []}, self._answers(skin_type=skin_type))
            self.assertTrue(all(row["product_id"] for row in routine["morning"]), skin_type)

    def test_out_of_stock_products_are_never_recommended(self):
        missing = self._product("Rupture", "hydrate", 1, qty=0)
        routine = self.engine.build_routine({"concerns": []}, self._answers())
        self.assertNotIn(missing.id, [row["product_id"] for row in routine["morning"]])

    def test_avoided_ingredients_exclude_products_and_raise_a_warning(self):
        declared = self._product("Crème parfumée", "hydrate", 1, alya_inci_actives="Parfum, glycérine")
        acid = self._product("Crème AHA", "hydrate", 2, alya_active_ids=[(6, 0, self.aha.ids)])
        routine = self.engine.build_routine({"concerns": []}, self._answers(
            avoid_text="parfum", avoid_actives=["aha"],
        ))
        chosen = [row["product_id"] for row in routine["morning"]]
        self.assertNotIn(declared.id, chosen)
        self.assertNotIn(acid.id, chosen)
        self.assertTrue(routine["avoid_warning"])

    def test_strong_actives_are_not_stacked_and_stay_out_of_the_morning(self):
        bha = self.env["alyaskin.skin.active"].search([("key", "=", "bha")])
        tags = {"alya_concern_ids": [(6, 0, self.concern.ids)]}
        self._product("Sérum AHA", "serum", 10, alya_active_ids=[(6, 0, self.aha.ids)], **tags)
        self._product("Nettoyant BHA", "cleanse", 1, alya_active_ids=[(6, 0, bha.ids)], **tags)
        # Le nettoyant du matin n'est pas réutilisable le soir : le BHA est retenu le soir.
        self.Product.search([("name", "=", "Test cleanse")]).alya_use_evening = False
        routine = self.engine.build_routine({"concerns": []}, self._answers())
        evening = {row["name"] for row in routine["evening"] if row.get("name")}
        self.assertFalse({"Sérum AHA", "Nettoyant BHA"} <= evening)
        self.assertTrue(routine["conflicts"])
        self.assertNotIn("Sérum AHA", {row["name"] for row in routine["morning"] if row.get("name")})

    def test_budget_keeps_the_essentials_before_the_serum(self):
        self._product("Sérum test", "serum", 40, alya_concern_ids=[(6, 0, self.concern.ids)])
        routine = self.engine.build_routine({"concerns": []}, self._answers(budget="150"))
        self.assertEqual(routine["total"], 150)
        self.assertNotIn("serum", self._steps(routine, "morning"))

    def test_red_flag_blocks_every_product(self):
        routine = self.engine.build_routine({"red_flags": ["changing_mole"]}, self._answers())
        self.assertTrue(routine["blocked_for_safety"])
        self.assertEqual(routine["morning"], [])

    def test_displayed_stock_and_price_are_read_live(self):
        routine = self.engine.build_routine({"concerns": []}, self._answers())
        row = routine["morning"][0]
        product = self.Product.browse(row["product_id"])
        product.list_price = 77
        self.env["stock.quant"]._update_available_quantity(
            product.product_variant_id, self.stock, -5
        )
        self.env.invalidate_all()
        refreshed = self.engine.refresh_rows(routine)
        self.assertEqual(refreshed["morning"][0]["price"], 77)
        self.assertEqual(refreshed["morning"][0]["available_qty"], 0)

    def test_branded_products_are_preferred_to_generic_demo_references(self):
        generic = self._product("Nettoyant générique", "cleanse", 5, alya_catalog_placeholder=True)
        routine = self.engine.build_routine({"concerns": []}, self._answers())
        chosen = [row["product_id"] for row in routine["morning"]]
        self.assertNotIn(generic.id, chosen)
        self.Product.search([("name", "=", "Test cleanse")]).alya_routine_step = False
        routine = self.engine.build_routine({"concerns": []}, self._answers())
        self.assertIn(generic.id, [row["product_id"] for row in routine["morning"]])

    def test_main_concern_favours_the_matching_active_unless_excluded(self):
        pores = self.env["alyaskin.skin.concern"].search([("key", "=", "pores")])
        bha = self.env["alyaskin.skin.active"].search([("key", "=", "bha")])
        tags = {"alya_concern_ids": [(6, 0, pores.ids)]}
        plain = self._product("Sérum pores", "serum", 20, **tags)
        acid = self._product("Sérum BHA", "serum", 60, alya_active_ids=[(6, 0, bha.ids)], **tags)
        routine = self.engine.build_routine({"concerns": []}, self._answers(main_concern="pores"))
        evening = [row["product_id"] for row in routine["evening"]]
        self.assertIn(acid.id, evening)
        self.assertNotIn(acid.id, [row["product_id"] for row in routine["morning"]])
        routine = self.engine.build_routine({"concerns": []}, self._answers(main_concern="pores", avoid_actives=["bha"]))
        self.assertNotIn(acid.id, [row["product_id"] for row in routine["evening"]])
        self.assertIn(plain.id, [row["product_id"] for row in routine["evening"]])

    def _row(self, routine, step):
        return next(row for row in routine["morning"] if row["step"] == step)

    def test_over_budget_routine_shows_one_total_and_a_coherent_split(self):
        # Essentiels : nettoyant 100 + crème 50 + solaire 50 = 200 DH pour un budget de 150 DH.
        self.Product.search([("name", "=", "Test cleanse")]).list_price = 100
        routine = self.engine.build_routine({"concerns": []}, self._answers(budget="150"))
        self.assertEqual(routine["total"], 200)
        self.assertEqual(routine["over_budget_amount"], 50)
        self.assertIn("Hors budget", routine["budget_note"])
        # Les moins chers entrent dans le budget, le plus cher est « Hors budget ».
        self.assertFalse(self._row(routine, "spf")["over_budget"])
        self.assertFalse(self._row(routine, "hydrate")["over_budget"])
        self.assertTrue(self._row(routine, "cleanse")["over_budget"])
        # Un solaire plus cher que tout le budget est quand même proposé, signalé hors budget.
        self.Product.search([("name", "=", "Test spf")]).list_price = 200
        routine = self.engine.build_routine({"concerns": []}, self._answers(budget="150"))
        self.assertTrue(self._row(routine, "spf")["product_id"])
        self.assertTrue(self._row(routine, "spf")["over_budget"])
        self.assertFalse(self._row(routine, "cleanse")["over_budget"])
        self.assertEqual(routine["total"], 350)
        self.assertEqual(routine["over_budget_amount"], 200)

    def test_over_budget_picks_the_cheapest_compatible_essential(self):
        pores = self.env["alyaskin.skin.concern"].search([("key", "=", "pores")])
        combination = self.env["alyaskin.skin.profile"].search([("key", "=", "combination")])
        self.Product.search([("name", "=", "Test spf")]).list_price = 200
        tailored = self._product("Crème pores mixte", "hydrate", 90, alya_concern_ids=[(6, 0, pores.ids)],
                                 alya_skin_type_ids=[(6, 0, combination.ids)])
        answers = self._answers(budget="150", skin_type="combination", after_wash="shiny", main_concern="pores")
        routine = self.engine.build_routine({"concerns": []}, answers)
        self.assertEqual(routine["profile"], "combination")
        self.assertNotIn(tailored.id, [row["product_id"] for row in routine["morning"]])
        self.assertEqual(self._row(routine, "hydrate")["price"], 50)
        # Budget suffisant : le produit le mieux adapté reprend la main.
        routine = self.engine.build_routine({"concerns": []}, dict(answers, budget="800"))
        self.assertEqual(self._row(routine, "hydrate")["product_id"], tailored.id)
        self.assertFalse(routine["over_budget_amount"])
        self.assertFalse(routine["budget_note"])


@tagged("post_install", "-at_install")
class TestAlyaPremiumCheckout(HttpCase):
    def test_paid_service_checkout_route_adds_the_service_to_cart(self):
        page = self.url_open("/guide-routine-premium")
        self.assertEqual(page.status_code, 200)
        document = html.fromstring(page.text)
        form = document.xpath('//form[@action="/alya/skin-analysis/checkout"]')[0]
        csrf_token = form.xpath('.//input[@name="csrf_token"]/@value')[0]

        refused = self.url_open("/alya/skin-analysis/checkout", data={"csrf_token": csrf_token})
        self.assertIn("Acceptez les conditions", refused.text)

        response = self.url_open(
            "/alya/skin-analysis/checkout",
            data={"csrf_token": csrf_token, "accept_terms": "1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Analyse de peau Alya Premium", response.text)
        # The decimal separator follows the website language (fr_FR in the shop, en_US on a fresh base).
        self.assertRegex(response.text.replace("&nbsp;", " "), r"50[,.]00")

    def test_conditions_page_is_public(self):
        page = self.url_open("/alya/conditions")
        self.assertEqual(page.status_code, 200)
        self.assertIn("ni un diagnostic", page.text)

    def test_invalid_refine_answer_shows_an_error_instead_of_crashing(self):
        partner = self.env["res.partner"].create({"name": "Cliente affinage", "email": "affinage@example.invalid"})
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
            "reference": "ALYA-REFINE-%s" % order.id,
            "sale_order_ids": [(6, 0, order.ids)],
        })
        tx._set_done()
        tx._post_process()
        entitlement = self.env["alyaskin.skin.analysis"].search([("sale_order_id", "=", order.id)])
        payload = self.env["alyaskin.ai.service"]._mock_payload()
        entitlement.write({"state": "analyzed", "analyses_used": 1, "analysis_json": json.dumps(payload)})

        url = "/guide-routine-premium/analyse/%s" % entitlement.access_token
        page = self.url_open(url)
        csrf_token = html.fromstring(page.text).xpath('//input[@name="csrf_token"]/@value')[0]
        response = self.url_open(url, data={
            "csrf_token": csrf_token, "skin_type": "combination", "after_wash": "comfortable",
            "main_concern": "dehydration", "reactivity": "no", "budget": "250", "age_range": "999",
            "makeup": "no", "current_routine": "basic", "avoid_text": "", "city": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("ne figure pas dans les choix autorisés", response.text)
        self.assertFalse(entitlement.answers_json)


@tagged("post_install", "-at_install")
class TestAlyaPaidFlow(TransactionCase):
    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Cliente test", "email": "cliente@example.invalid"})
        self.service = self.env.ref("alyaskin_ai_advisor.analysis_service_product")
        self.provider = self.env["payment.provider"].search([("code", "=", "demo")], limit=1)
        self.order = self.env["sale.order"].create({
            "partner_id": self.partner.id,
            "website_id": self.env["website"].search([], limit=1).id,
            "order_line": [(0, 0, {"product_id": self.service.product_variant_id.id})],
        })
        self.line = self.order.order_line
        method = self.provider.payment_method_ids[:1] or self.env["payment.method"].search(
            [("code", "=", "demo")], limit=1
        )
        self.tx = self.env["payment.transaction"].create({
            "provider_id": self.provider.id,
            "payment_method_id": method.id,
            "amount": self.order.amount_total,
            "currency_id": self.order.currency_id.id,
            "partner_id": self.partner.id,
            "reference": "ALYA-TEST-%s" % self.order.id,
            "sale_order_ids": [(6, 0, self.order.ids)],
        })

    def _entitlement(self):
        return self.env["alyaskin.skin.analysis"].search([("sale_order_line_id", "=", self.line.id)])

    def test_confirmed_payment_grants_one_access_linked_to_the_client(self):
        self.assertEqual(self.order.amount_total, 50)
        self.tx._set_done()
        self.tx._post_process()
        self.assertEqual(self.order.state, "sale")
        entitlement = self._entitlement()
        self.assertEqual(len(entitlement), 1)
        self.assertEqual(entitlement.partner_id, self.partner)
        self.assertTrue(entitlement._has_valid_access(require_unused=True))
        self.assertEqual(self.order.invoice_ids.mapped("state"), ["posted"])
        self.assertEqual(self.env["alyaskin.skin.analysis"]._grant_for_order_line(self.line), entitlement)

    def test_failed_payment_gives_no_access(self):
        self.tx._set_error("Refus de test")
        self.tx._post_process()
        self.assertFalse(self._entitlement())
        self.assertFalse(self.env["alyaskin.skin.analysis"]._grant_for_order_line(self.line))

    def test_pending_payment_gives_no_access(self):
        self.tx._set_pending()
        self.tx._post_process()
        self.assertFalse(self._entitlement())

    def test_cart_cannot_hold_two_analyses(self):
        quantity, warning = self.order._verify_updated_quantity(
            self.line, self.service.product_variant_id.id, 3, self.line.product_uom_id.id
        )
        self.assertEqual(quantity, 1)
        self.assertTrue(warning)

    def test_sale_line_cannot_be_linked_to_two_accesses(self):
        Analysis = self.env["alyaskin.skin.analysis"]
        Analysis.create({"sale_order_line_id": self.line.id})
        with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
            Analysis.create({"sale_order_line_id": self.line.id})

    def test_erasing_data_closes_the_access_and_old_reports_are_purged(self):
        Analysis = self.env["alyaskin.skin.analysis"]
        erased = Analysis.create({"sale_order_line_id": self.line.id, "analysis_json": "{}"})
        erased._erase_personal_data()
        self.assertEqual(erased.state, "deleted")
        self.assertFalse(erased.analysis_json)
        self.assertFalse(erased._has_valid_access())

        erased.write({
            "state": "analyzed", "analysis_json": "{}",
            "expires_at": fields.Datetime.now() - relativedelta(days=91),
        })
        Analysis._cron_purge_old_data()
        self.assertEqual(erased.state, "deleted")
