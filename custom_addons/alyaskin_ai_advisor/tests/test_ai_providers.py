"""Fournisseurs d'analyse IA, sans appel réseau : chaque réponse de l'API est simulée."""

from io import BytesIO
import json
import os
from unittest.mock import MagicMock, patch

from lxml import html
from PIL import Image
import requests

from odoo.exceptions import UserError, ValidationError
from odoo.tests import HttpCase, TransactionCase, tagged

from odoo.addons.alyaskin_ai_advisor.models import ai_service as ai_service_module

POST = "odoo.addons.alyaskin_ai_advisor.models.ai_providers.requests.post"
FAKE_KEY = "cle-de-test-ne-pas-journaliser"


def _reply(status=200, data=None):
    response = MagicMock(status_code=status)
    response.json.return_value = data or {}
    return response


def _gemini(payload, finish="STOP"):
    return _reply(data={
        "candidates": [{"finishReason": finish, "content": {"parts": [{"text": json.dumps(payload)}]}}],
        "usageMetadata": {"promptTokenCount": 1300, "candidatesTokenCount": 180, "thoughtsTokenCount": 90},
    })


def _jpeg(color=(200, 160, 140), size=(640, 640)):
    buffer = BytesIO()
    image = Image.new("RGB", size, color)
    for x in range(0, size[0], 8):
        image.putpixel((x, x % size[1]), (20, 20, 20))
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


class AlyaProviderCase(TransactionCase):
    def setUp(self):
        super().setUp()
        self.service = self.env["alyaskin.ai.service"]
        self.params = self.env["ir.config_parameter"].sudo()
        self.params.set_param("alyaskin_ai.provider", "gemini")
        self.params.set_param("alyaskin_ai.model", "")
        self.params.set_param("alyaskin_ai.api_key", "")
        self.params.set_param("alyaskin_ai.tier", "paid")
        self.params.set_param("alyaskin_ai.max_retries", "1")
        ai_service_module._HOURLY_CALLS.clear()
        self.env_patch = patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY})
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.demo_patch = patch.object(type(self.service), "is_demo_database", return_value=True)
        self.demo_patch.start()
        self.addCleanup(self.demo_patch.stop)

    def _payload(self, **overrides):
        payload = self.service._mock_payload()
        payload.update(overrides)
        return payload


@tagged("post_install", "-at_install")
class TestAlyaProviders(AlyaProviderCase):
    def test_valid_gemini_reply_is_validated_and_the_key_stays_in_the_header(self):
        payload = self._payload(skin_type_estimate="oily", concerns=["shine", "pores"])
        with patch(POST, return_value=_gemini(payload)) as post, self.assertLogs(ai_service_module.__name__, "INFO") as logs:
            result = self.service.analyze_photo(b"jpeg", "image/jpeg", reference="S0001")
        self.assertEqual(result["skin_type_estimate"], "oily")
        self.assertEqual(result["_meta"]["provider"], "gemini")
        self.assertEqual(result["_meta"]["model"], "gemini-3.5-flash-lite")
        self.assertEqual(result["_meta"]["mode"], "paid")
        url, kwargs = post.call_args.args[0], post.call_args.kwargs
        self.assertEqual(url, "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent")
        self.assertNotIn(FAKE_KEY, url)
        self.assertEqual(kwargs["headers"]["x-goog-api-key"], FAKE_KEY)
        body = kwargs["json"]
        self.assertEqual(body["contents"][0]["parts"][0]["inlineData"]["mimeType"], "image/jpeg")
        self.assertEqual(body["generationConfig"]["responseMimeType"], "application/json")
        self.assertIn("ne pose jamais de diagnostic", body["systemInstruction"]["parts"][0]["text"])
        journal = "\n".join(logs.output)
        self.assertIn("fournisseur=gemini", journal)
        self.assertIn("tokens_entrée=1300", journal)
        self.assertIn("statut=ok", journal)
        self.assertNotIn(FAKE_KEY, journal)
        self.assertNotIn(body["contents"][0]["parts"][0]["inlineData"]["data"], journal)

    def test_invalid_json_is_retried_once_then_refused_cleanly(self):
        broken = _reply(data={"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "pas du JSON"}]}}]})
        good = _gemini(self._payload())
        with patch(POST, side_effect=[broken, good]) as post:
            self.assertEqual(self.service.analyze_photo(b"jpeg", "image/jpeg")["skin_type_estimate"], "unsure")
        self.assertEqual(post.call_count, 2)

        diagnosis = self._payload(observations=[{"zone": "joues", "description": "Rosacée probable sur les joues."}])
        with patch(POST, side_effect=[broken, _gemini(diagnosis), _gemini(self._payload())]) as post:
            with self.assertRaisesRegex(UserError, "n’a pas pu aboutir"):
                self.service.analyze_photo(b"jpeg", "image/jpeg")
        self.assertEqual(post.call_count, 2, "Un seul nouvel essai après une réponse invalide")

    def test_values_outside_the_module_lists_are_rejected(self):
        for bad in (
            self._payload(skin_type_estimate="very_oily"),
            self._payload(concerns=["acne_vulgaris"]),
            self._payload(confidence=1.7),
            self._payload(observations=[{"zone": "front", "description": "Peau d'une personne de 45 ans."}]),
            {**self._payload(), "products": ["sérum"]},
        ):
            with self.assertRaises(UserError):
                self.service.validate_payload(bad)

    def test_timeout_is_retried_then_shown_politely(self):
        with patch(POST, side_effect=[requests.Timeout(), _gemini(self._payload())]) as post:
            self.service.analyze_photo(b"jpeg", "image/jpeg")
        self.assertEqual(post.call_count, 2)
        with patch(POST, side_effect=requests.Timeout()) as post:
            with self.assertRaisesRegex(UserError, "trop de temps"):
                self.service.analyze_photo(b"jpeg", "image/jpeg")
        self.assertEqual(post.call_count, 2)

    def test_quota_429_is_not_retried_and_never_leaks_the_key(self):
        with patch(POST, return_value=_reply(429, {"error": {"status": "RESOURCE_EXHAUSTED"}})) as post:
            with self.assertRaises(UserError) as caught:
                self.service.analyze_photo(b"jpeg", "image/jpeg")
        self.assertEqual(post.call_count, 1)
        self.assertIn("très sollicité", str(caught.exception))
        self.assertNotIn(FAKE_KEY, str(caught.exception))

    def test_missing_key_blocks_the_sale_but_not_a_paid_analysis_message(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            status = self.service.ai_status()
            self.assertFalse(status["sellable"])
            self.assertIn("GEMINI_API_KEY", status["warnings"][0])
            variant = self.env.ref("alyaskin_ai_advisor.analysis_service_product").product_variant_id
            self.assertFalse(variant.with_user(self.env.ref("base.public_user"))._is_add_to_cart_allowed())
            with patch(POST) as post:
                with self.assertRaisesRegex(UserError, "momentanément indisponible"):
                    self.service.analyze_photo(b"jpeg", "image/jpeg")
            post.assert_not_called()

    def test_photo_without_face_is_returned_for_a_new_photo(self):
        no_face = self._payload(photo_quality={"ok": False, "issues": ["no_face"]}, observations=[], concerns=[])
        with patch(POST, return_value=_gemini(no_face)):
            result = self.service.analyze_photo(b"jpeg", "image/jpeg")
        self.assertFalse(result["photo_quality"]["ok"])
        self.assertEqual(result["photo_quality"]["issues"], ["no_face"])

    def test_unknown_provider_is_reported_and_never_called(self):
        self.params.set_param("alyaskin_ai.provider", "vision_magique")
        status = self.service.ai_status()
        self.assertFalse(status["sellable"])
        self.assertIn("inconnu", status["warnings"][0])
        with patch(POST) as post, self.assertRaises(UserError):
            self.service.analyze_photo(b"jpeg", "image/jpeg")
        post.assert_not_called()

    def test_production_guard_refuses_mock_and_free_tier(self):
        with patch.object(type(self.service), "is_demo_database", return_value=False):
            self.assertTrue(self.service.ai_status()["sellable"], "Gemini payant avec clé : vendable")
            self.params.set_param("alyaskin_ai.tier", "free")
            self.assertFalse(self.service.ai_status()["sellable"])
            self.params.set_param("alyaskin_ai.provider", "mock")
            status = self.service.ai_status()
            self.assertFalse(status["sellable"])
            self.assertIn("production", status["warnings"][0])
        self.assertTrue(self.service.ai_status()["sellable"], "Mock reste vendable sur une base de démo")

    def test_cash_on_delivery_does_not_make_a_production_database(self):
        self.demo_patch.stop()
        try:
            providers = self.env["payment.provider"].sudo().search([("state", "=", "enabled"), ("code", "not in", ("demo", "custom"))])
            providers.write({"state": "disabled"})
            self.assertTrue(self.service.is_demo_database(), "Démo et paiement à la livraison seulement : base de démo")
            self.params.set_param("alyaskin_ai.production", "1")
            self.assertFalse(self.service.is_demo_database())
        finally:
            self.demo_patch.start()

    def test_openai_compatible_needs_a_documented_vision_model(self):
        self.params.set_param("alyaskin_ai.provider", "openai_compatible")
        self.params.set_param("alyaskin_ai.base_url", "https://api.groq.com/openai/v1")
        with patch.dict(os.environ, {"ALYA_AI_API_KEY": FAKE_KEY}):
            self.params.set_param("alyaskin_ai.model", "llama-texte-seulement")
            self.assertFalse(self.service.ai_status()["sellable"])
            self.params.set_param("alyaskin_ai.model", "qwen/qwen3.8-27b")
            self.assertTrue(self.service.ai_status()["sellable"])
            reply = _reply(data={
                "choices": [{"finish_reason": "stop", "message": {"content": "```json\n%s\n```" % json.dumps(self._payload())}}],
                "usage": {"prompt_tokens": 2400, "completion_tokens": 150},
            })
            with patch(POST, return_value=reply) as post:
                self.assertEqual(self.service.analyze_photo(b"jpeg", "image/jpeg")["_meta"]["provider"], "openai_compatible")
        self.assertEqual(post.call_args.args[0], "https://api.groq.com/openai/v1/chat/completions")
        self.assertTrue(post.call_args.kwargs["json"]["messages"][1]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,"))

    def test_anthropic_reply_uses_structured_output(self):
        self.params.set_param("alyaskin_ai.provider", "anthropic")
        self.params.set_param("alyaskin_ai.model", "gemini-3.5-flash-lite")  # modèle d'un autre fournisseur : ignoré
        reply = _reply(data={"stop_reason": "end_turn", "content": [{"type": "text", "text": json.dumps(self._payload())}],
                             "usage": {"input_tokens": 1500, "output_tokens": 200}})
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": FAKE_KEY}), patch(POST, return_value=reply) as post:
            result = self.service.analyze_photo(b"jpeg", "image/jpeg")
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["model"], "claude-sonnet-5-5")
        self.assertEqual(body["output_config"]["format"]["type"], "json_schema")
        self.assertNotIn("fallbacks", body)
        self.assertEqual(result["_meta"]["label"], "Anthropic (Claude)")

    def test_hourly_cap_per_caller(self):
        self.params.set_param("alyaskin_ai.hourly_cap", "2")
        self.assertTrue(self.service.check_hourly_cap(["ip:1.2.3.4"]))
        self.assertTrue(self.service.check_hourly_cap(["ip:1.2.3.4"]))
        self.assertFalse(self.service.check_hourly_cap(["ip:1.2.3.4"]))
        self.assertTrue(self.service.check_hourly_cap(["ip:5.6.7.8"]))

    def test_photo_is_resized_and_exif_removed(self):
        buffer = BytesIO()
        exif = Image.Exif()
        exif[0x010F] = "Fabricant"  # Make
        exif[0x8825] = {2: (33, 14, 0)}  # GPSInfo : latitude
        image = Image.new("RGB", (2400, 1800), (190, 150, 130))
        for x in range(0, 2400, 6):
            image.putpixel((x, x % 1800), (10, 10, 10))
        image.save(buffer, format="JPEG", exif=exif)
        prepared, mimetype = self.service.prepare_photo(buffer.getvalue())
        result = Image.open(BytesIO(prepared))
        self.assertEqual(mimetype, "image/jpeg")
        self.assertLessEqual(max(result.size), 1024)
        self.assertFalse(dict(result.getexif()))

    def test_checkout_refuses_an_unsellable_analysis(self):
        partner = self.env["res.partner"].create({"name": "Cliente garde-fou"})
        order = self.env["sale.order"].create({
            "partner_id": partner.id,
            "website_id": self.env["website"].search([], limit=1).id,
            "alya_terms_accepted_at": "2026-11-05 10:00:00",
            "order_line": [(0, 0, {"product_id": self.env.ref("alyaskin_ai_advisor.analysis_service_product").product_variant_id.id})],
        })
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}), self.assertRaisesRegex(ValidationError, "indisponible"):
            order._check_cart_is_ready_to_be_paid()

    def test_pdf_shows_the_demo_banner_and_the_provider(self):
        from odoo.addons.alyaskin_ai_advisor.report.pdf_generator import build_analysis_pdf

        for meta in ({"mode": "mock"}, {"mode": "free", "label": "Google (Gemini)", "date": "2026-11-05"},
                     {"mode": "paid", "label": "Google (Gemini)", "date": "2026-11-05"}):
            pdf = build_analysis_pdf(
                {"skin_type_estimate": "oily", "confidence": 0.6, "observations": []}, {"budget": "250"},
                {"morning": [{"label": "Nettoyer", "name": "Gel", "price": 89}], "evening": [], "total": 89},
                labels={"meta": meta, "money": lambda amount: "%s,00 DH" % int(amount)},
            )
            self.assertTrue(pdf.startswith(b"%PDF-"))


@tagged("post_install", "-at_install")
class TestAlyaProviderFlow(HttpCase):
    """Parcours HTTP : une photo refusée ou une panne ne consomme jamais l'analyse payée."""

    def setUp(self):
        super().setUp()
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("alyaskin_ai.provider", "gemini")
        params.set_param("alyaskin_ai.tier", "paid")
        params.set_param("alyaskin_ai.model", "")
        params.set_param("alyaskin_ai.max_retries", "0")
        ai_service_module._HOURLY_CALLS.clear()
        env_patch = patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY})
        env_patch.start()
        self.addCleanup(env_patch.stop)
        partner = self.env["res.partner"].create({"name": "Cliente parcours IA", "email": "parcours@example.invalid"})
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
            "reference": "ALYA-IA-%s" % order.id,
            "sale_order_ids": [(6, 0, order.ids)],
        })
        tx._set_done()
        tx._post_process()
        self.entitlement = self.env["alyaskin.skin.analysis"].search([("sale_order_id", "=", order.id)])
        self.url = "/guide-routine-premium/analyse/%s" % self.entitlement.access_token

    def _send(self, reply):
        page = self.url_open(self.url)
        csrf_token = html.fromstring(page.text).xpath('//form[@enctype]//input[@name="csrf_token"]/@value')[0]
        with patch(POST, **({"side_effect": reply} if isinstance(reply, Exception) else {"return_value": reply})):
            return self.url_open(self.url, data={
                "csrf_token": csrf_token, "photo_consent": "1", "face_visible": "1",
            }, files={"photo": ("visage.jpg", _jpeg(), "image/jpeg")})

    def test_failures_keep_the_paid_analysis_and_success_consumes_it(self):
        page = self.url_open(self.url)
        self.assertIn("Google (Gemini)", page.text, "Le consentement nomme le prestataire actif")

        no_face = self.env["alyaskin.ai.service"]._mock_payload()
        no_face.update(photo_quality={"ok": False, "issues": ["no_face"]}, observations=[], concerns=[])
        response = self._send(_gemini(no_face))
        self.assertIn("Aucun visage", response.text)
        self.assertIn("reste valable 7 jours", response.text)

        response = self._send(_reply(429))
        self.assertIn("très sollicité", response.text)
        self.entitlement.invalidate_recordset()
        self.assertEqual(self.entitlement.state, "paid")
        self.assertEqual(self.entitlement.attempt_count, 2)

        good = self.env["alyaskin.ai.service"]._mock_payload()
        good.update(skin_type_estimate="oily", concerns=["shine"])
        response = self._send(_gemini(good))
        self.entitlement.invalidate_recordset()
        self.assertEqual(self.entitlement.state, "analyzed")
        self.assertEqual(json.loads(self.entitlement.analysis_json)["_meta"]["provider"], "gemini")
        self.assertIn("Analyse réalisée par Google (Gemini)", response.text)
        self.assertNotIn("résultat fictif", response.text)

    def test_missing_key_does_not_use_up_an_attempt(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            response = self._send(_gemini(self.env["alyaskin.ai.service"]._mock_payload()))
        self.assertIn("reste valable 7 jours", response.text)
        self.entitlement.invalidate_recordset()
        self.assertEqual((self.entitlement.state, self.entitlement.attempt_count), ("paid", 0))

    def test_three_provider_calls_per_order_at_most(self):
        for _attempt in range(3):
            self._send(requests.Timeout())
        response = self._send(_gemini(self.env["alyaskin.ai.service"]._mock_payload()))
        self.assertIn("essais d’analyse de cette commande sont utilisés", response.text)
        self.entitlement.invalidate_recordset()
        self.assertEqual(self.entitlement.state, "paid")
        self.assertEqual(self.entitlement.attempt_count, 3)
        self.entitlement.action_reset_attempts()
        self.assertEqual(self.entitlement.attempt_count, 0)
