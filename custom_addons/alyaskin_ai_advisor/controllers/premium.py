import json
import time

from odoo import fields, http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request
from odoo.tools import format_amount

from odoo.addons.stock_notify_website.controllers.routine_guide import AlyaRoutineGuideController
from odoo.addons.website_sale.controllers.main import WebsiteSale
from odoo.addons.alyaskin_ai_advisor.models.ai_service import (
    AGE_RANGES, CURRENT_ROUTINES, REFINE_QUESTIONS, SAFE_RED_FLAGS, ZONE_LABELS,
)
from odoo.addons.alyaskin_ai_advisor.models.dermatologist_service import MOROCCO_REGIONS

# Appels au fournisseur IA autorisés par commande (les refus locaux de photo ne comptent pas).
MAX_PROVIDER_CALLS = 3


class AlyaPremiumController(AlyaRoutineGuideController):
    @http.route()
    def routine_guide_premium(self, **post):
        return self._render_purchase_page()

    def _render_purchase_page(self, error=False):
        return request.render("alyaskin_ai_advisor.purchase_page", {
            "error": error,
            "service": request.env.ref("alyaskin_ai_advisor.analysis_service_product").sudo(),
            "provider": request.env["ir.config_parameter"].sudo().get_param("alyaskin_ai.provider", "mock"),
            "ai": request.env["alyaskin.ai.service"].sudo().ai_status(),
        })

    def _pending_entitlement(self):
        """Find an already paid, still unused analysis so that it is not bought twice."""
        Analysis = request.env["alyaskin.skin.analysis"].sudo()
        domain = [("access_token", "in", request.session.get("alya_tokens", []))]
        if not request.env.user._is_public():
            domain = ["|", ("partner_id", "=", request.env.user.partner_id.id), *domain]
        return Analysis.search([("state", "=", "paid"), *domain]).filtered(
            lambda entitlement: entitlement._has_valid_access(require_unused=True)
        )[:1]

    @http.route("/alya/conditions", type="http", auth="public", website=True, sitemap=True)
    def conditions(self, **kwargs):
        return request.render("alyaskin_ai_advisor.conditions_page", {
            "ai": request.env["alyaskin.ai.service"].sudo().ai_status(),
        })

    @http.route(
        "/alya/skin-analysis/checkout", type="http", auth="public", website=True,
        methods=["POST"], csrf=True,
    )
    def buy_analysis(self, **post):
        if not request.httprequest.form.get("accept_terms"):
            return self._render_purchase_page(
                "Acceptez les conditions d’utilisation et la politique de confidentialité pour continuer."
            )
        pending = self._pending_entitlement()
        if pending:
            return request.redirect("/guide-routine-premium/analyse/%s" % pending.access_token)
        status = request.env["alyaskin.ai.service"].sudo().ai_status()
        if not status["sellable"]:
            return self._render_purchase_page(status["reason"])
        service = request.env.ref("alyaskin_ai_advisor.analysis_service_product").sudo()
        order = request.cart or request.website._create_cart()
        variant = service.product_variant_id
        line = order.order_line.filtered(lambda item: item.product_id == variant)[:1]
        if line:
            if line.product_uom_qty != 1:
                order._cart_update_line_quantity(line.id, 1)
        else:
            order._cart_add(variant.id, 1)
        order.sudo().alya_terms_accepted_at = fields.Datetime.now()
        return request.redirect("/shop/cart")

    @http.route(
        "/guide-routine-premium/analyse/<string:token>", type="http", auth="public",
        website=True, methods=["GET", "POST"], csrf=True, sitemap=False,
    )
    def analyze(self, token, **post):
        entitlement = request.env["alyaskin.skin.analysis"].sudo()._find_by_token(token)
        if not entitlement or entitlement.state == "deleted":
            return request.redirect("/guide-routine-premium")
        if entitlement._refresh_expiry():
            return request.render("alyaskin_ai_advisor.expired_page", {})
        if not entitlement._is_purchase_paid():
            return request.redirect("/guide-routine-premium")

        analysis = json.loads(entitlement.analysis_json) if entitlement.analysis_json else False
        answers = json.loads(entitlement.answers_json) if entitlement.answers_json else False
        routine = json.loads(entitlement.routine_json) if entitlement.routine_json else False
        error = False
        quality_error = False

        if request.httprequest.method == "POST":
            form = request.httprequest.form
            if entitlement.state == "paid" and entitlement.analyses_used < entitlement.analyses_allowed:
                if not form.get("photo_consent"):
                    error = "Cochez le consentement avant d’envoyer la photo pour l’analyse."
                elif not form.get("face_visible"):
                    error = "Confirmez que votre visage est visible de face avant l’envoi."
                elif not self._allow_attempt(token):
                    error = "Trop d’essais rapprochés. Attendez une minute avant de réessayer."
                else:
                    photo = request.httprequest.files.get("photo")
                    if not photo or not photo.filename:
                        error = "Prenez une photo ou importez un fichier JPEG, PNG ou WebP."
                    else:
                        ai_service = request.env["alyaskin.ai.service"].sudo()
                        try:
                            raw = photo.read(4 * 1024 * 1024 + 1)
                            image_bytes, mimetype = ai_service.prepare_photo(raw)
                            ai_service.ensure_provider_ready(entitlement.sale_order_id.name)
                            if entitlement.attempt_count >= MAX_PROVIDER_CALLS:
                                raise UserError(
                                    "Les %s essais d’analyse de cette commande sont utilisés. Écrivez à alyaskin@gmail.com "
                                    "avec le numéro %s : l’équipe rouvrira votre accès."
                                    % (MAX_PROVIDER_CALLS, entitlement.sale_order_id.name)
                                )
                            if not ai_service.check_hourly_cap(self._caller_keys()):
                                raise UserError("Trop d’analyses ont été demandées depuis cette connexion. Réessayez dans une heure.")
                            # Chaque appel au fournisseur compte, qu'il réussisse ou non.
                            entitlement.write({
                                "attempt_count": entitlement.attempt_count + 1,
                                "last_attempt_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                            })
                            payload = ai_service.analyze_photo(image_bytes, mimetype, reference=entitlement.sale_order_id.name)
                            if not payload["photo_quality"]["ok"]:
                                quality_error = self._quality_message(payload["photo_quality"]["issues"])
                            else:
                                # The pixels are never attached to an Odoo record or written to disk.
                                entitlement.write({
                                    "name": "Analyse Alya — %s" % entitlement.sale_order_id.name,
                                    "state": "analyzed",
                                    "analyses_used": 1,
                                    "analysis_json": json.dumps(payload, ensure_ascii=False),
                                })
                                return request.redirect("/guide-routine-premium/analyse/%s" % token)
                        except (UserError, ValidationError) as exc:
                            quality_error = str(exc)
                        except Exception:
                            quality_error = "L’analyse n’a pas abouti. Votre analyse Alya reste disponible; vérifiez l’image ou réessayez plus tard."
            elif entitlement.state == "analyzed" and analysis:
                submitted = {
                    "skin_type": form.get("skin_type", ""),
                    "after_wash": form.get("after_wash", ""),
                    "main_concern": form.get("main_concern", ""),
                    "reactivity": form.get("reactivity", ""),
                    "budget": form.get("budget", ""),
                    "age_range": form.get("age_range", ""),
                    "makeup": form.get("makeup", ""),
                    "current_routine": form.get("current_routine", ""),
                    "avoid_actives": form.getlist("avoid_actives"),
                    "avoid_text": form.get("avoid_text", "").strip(),
                    "city": form.get("city", ""),
                }
                try:
                    routine = request.env["alyaskin.routine.engine"].sudo().build_routine(analysis, submitted)
                    entitlement.write({
                        "answers_json": json.dumps(submitted, ensure_ascii=False),
                        "routine_json": json.dumps(routine, ensure_ascii=False),
                    })
                    return request.redirect("/guide-routine-premium/analyse/%s" % token)
                except ValidationError as exc:
                    # Rejected answers never reach the summary, which expects allowed keys only.
                    error = str(exc)
            else:
                error = "Cet accès ne dispose plus d’une analyse disponible."

        return self._render_analysis(entitlement, analysis, answers, routine, error, quality_error)

    @http.route(
        "/guide-routine-premium/analyse/<string:token>/medecins", type="http", auth="public",
        website=True, methods=["POST"], csrf=True, sitemap=False,
    )
    def search_dermatologists(self, token, **post):
        entitlement = request.env["alyaskin.skin.analysis"].sudo()._find_by_token(token)
        if not entitlement or not entitlement._has_valid_access():
            return request.make_json_response({"error": "Accès Alya invalide ou expiré."}, status=403)
        try:
            results = request.env["alyaskin.dermatologist.service"].sudo().search(
                post.get("latitude"), post.get("longitude"), post.get("city", "")
            )
        except UserError as exc:
            return request.make_json_response({"error": str(exc)}, status=400)
        if results["places"]:
            # The visitor's coordinates are not kept, only the practices found for the report.
            entitlement.doctors_json = json.dumps(results["places"], ensure_ascii=False)
        return request.make_json_response(results)

    @http.route(
        "/guide-routine-premium/analyse/<string:token>/supprimer", type="http", auth="public",
        website=True, methods=["POST"], csrf=True, sitemap=False,
    )
    def delete_analysis_data(self, token, **post):
        entitlement = request.env["alyaskin.skin.analysis"].sudo()._find_by_token(token)
        if entitlement:
            entitlement._erase_personal_data()
        return request.render("alyaskin_ai_advisor.data_deleted_page", {})

    @http.route(
        "/guide-routine-premium/analyse/<string:token>/pdf", type="http", auth="public",
        website=True, methods=["GET"], csrf=False, sitemap=False,
    )
    def download_pdf(self, token, **kwargs):
        entitlement = request.env["alyaskin.skin.analysis"].sudo()._find_by_token(token)
        if not entitlement or not entitlement._has_valid_access() or not entitlement.routine_json:
            return request.redirect("/guide-routine-premium")
        from odoo.addons.alyaskin_ai_advisor.report.pdf_generator import build_analysis_pdf

        analysis = json.loads(entitlement.analysis_json)
        answers = json.loads(entitlement.answers_json)
        routine = request.env["alyaskin.routine.engine"].sudo().refresh_rows(
            json.loads(entitlement.routine_json)
        )
        labels = self._labels()
        pdf_labels = {
            "summary": self._summary(answers, labels),
            "skin_type": labels["profiles"].get(analysis["skin_type_estimate"]),
            "zones": ZONE_LABELS,
            "money": self._money,
            "meta": self._analysis_meta(analysis),
        }
        content = build_analysis_pdf(
            analysis, answers, routine,
            doctors=json.loads(entitlement.doctors_json or "[]"),
            labels=pdf_labels,
            base_url=request.httprequest.url_root.rstrip("/"),
        )
        return request.make_response(content, headers=[
            ("Content-Type", "application/pdf"),
            ("Content-Disposition", "attachment; filename=rapport-alya.pdf"),
            ("Content-Length", str(len(content))),
        ])

    @http.route(
        "/guide-routine-premium/analyse/<string:token>/panier", type="http", auth="public",
        website=True, methods=["POST"], csrf=True, sitemap=False,
    )
    def add_routine_to_cart(self, token, **post):
        entitlement = request.env["alyaskin.skin.analysis"].sudo()._find_by_token(token)
        if not entitlement or not entitlement._has_valid_access() or not entitlement.routine_json:
            return request.redirect("/guide-routine-premium")
        routine = json.loads(entitlement.routine_json)
        product_ids = {
            row["product_id"]
            for moment in ("morning", "evening")
            for row in routine.get(moment, []) if row.get("product_id")
        }
        requested = post.get("product_id", "")
        if requested:
            product_ids &= {int(requested)} if requested.isdigit() else set()
        if not product_ids:
            return request.redirect("/guide-routine-premium/analyse/%s" % token)
        order = request.cart or request.website._create_cart()
        for product in request.env["product.template"].sudo().browse(sorted(product_ids)).exists():
            if product.product_variant_id.free_qty > 0:
                order._cart_add(product.product_variant_id.id, 1)
        return request.redirect("/shop/cart")

    def _render_analysis(self, entitlement, analysis, answers, routine, error=False, quality_error=False):
        profiles = request.env["alyaskin.skin.profile"].sudo().search([], order="sequence,name")
        concerns = request.env["alyaskin.skin.concern"].sudo().search([], order="sequence,name")
        labels = self._labels()
        if routine:
            routine = request.env["alyaskin.routine.engine"].sudo().refresh_rows(routine)
        return request.render("alyaskin_ai_advisor.analysis_page", {
            "labels": labels,
            "zone_labels": ZONE_LABELS,
            "summary": self._summary(answers, labels) if answers else [],
            "age_ranges": AGE_RANGES,
            "current_routines": CURRENT_ROUTINES,
            "actives": request.env["alyaskin.skin.active"].sudo().search([]),
            "regions": MOROCCO_REGIONS,
            "doctors": json.loads(entitlement.doctors_json or "[]"),
            "token": entitlement.access_token,
            "entitlement": entitlement,
            "analysis": analysis,
            "answers": answers or {},
            "routine": routine,
            "profiles": profiles,
            "concerns": concerns,
            "error": error,
            "quality_error": quality_error,
            "refine_questions": REFINE_QUESTIONS,
            "safe_red_flags": SAFE_RED_FLAGS,
            "csrf_token": request.csrf_token(),
            "refine": entitlement.state == "analyzed" and not routine,
            "provider": request.env["ir.config_parameter"].sudo().get_param("alyaskin_ai.provider", "mock"),
            "ai": request.env["alyaskin.ai.service"].sudo().ai_status(),
            "analysis_meta": self._analysis_meta(analysis) if analysis else {},
            "money": self._money,
        })

    @staticmethod
    def _analysis_meta(analysis):
        """Fournisseur réellement utilisé ; les bilans antérieurs sans « _meta » viennent du mode Mock."""
        return analysis.get("_meta") or {"provider": "mock", "label": "Démo locale", "mode": "mock", "model": "", "date": ""}

    @staticmethod
    def _money(amount):
        # Format monétaire Odoo de la devise du site, par exemple « 89,00 DH ».
        return format_amount(request.env, amount or 0.0, request.website.currency_id)

    @staticmethod
    def _caller_keys():
        keys = ["ip:%s" % request.httprequest.remote_addr]
        if not request.env.user._is_public():
            keys.append("user:%s" % request.env.user.id)
        return keys

    @staticmethod
    def _labels():
        return {
            "profiles": dict(request.env["alyaskin.skin.profile"].sudo().search([]).mapped(lambda r: (r.key, r.name))),
            "concerns": dict(request.env["alyaskin.skin.concern"].sudo().search([]).mapped(lambda r: (r.key, r.name))),
        }

    @staticmethod
    def _summary(answers, labels):
        actives = request.env["alyaskin.skin.active"].sudo().search([("key", "in", answers["avoid_actives"])])
        avoided = [*actives.mapped("name"), *([answers["avoid_text"]] if answers["avoid_text"] else [])]
        return [
            "Âge : %s" % AGE_RANGES[answers["age_range"]],
            "Type de peau déclaré : %s" % labels["profiles"].get(answers["skin_type"], answers["skin_type"]),
            "Préoccupation principale : %s" % labels["concerns"].get(answers["main_concern"], answers["main_concern"]),
            "Routine actuelle : %s" % CURRENT_ROUTINES[answers["current_routine"]],
            "Ingrédients à éviter : %s" % (", ".join(avoided) or "aucun déclaré"),
            "Ville : %s" % (answers["city"] or "non renseignée"),
        ]

    @staticmethod
    def _quality_message(issues):
        messages = {
            "too_dark": "La photo est trop sombre. Utilisez un éclairage doux.",
            "blurry": "La photo paraît floue. Stabilisez l’appareil et recommencez.",
            "no_face": "Aucun visage suffisamment visible n’a été détecté. Reprenez la photo.",
            "too_small": "La photo est trop petite. Approchez l’appareil.",
            "overexposed": "La photo est surexposée. Réduisez la lumière directe.",
        }
        return " ".join(messages.get(issue, "La photo doit être reprise.") for issue in issues) or "La photo doit être reprise."

    @staticmethod
    def _allow_attempt(token):
        now = time.time()
        bucket = request.session.get("alya_ai_attempts", {})
        recent = [stamp for stamp in bucket.get(token, []) if now - stamp < 60]
        if len(recent) >= 5:
            return False
        bucket[token] = recent + [now]
        request.session["alya_ai_attempts"] = bucket
        return True


class AlyaPortal(http.Controller):
    @http.route("/my/analyses-alya", type="http", auth="user", website=True, sitemap=False)
    def my_analyses(self, **kwargs):
        analyses = request.env["alyaskin.skin.analysis"].sudo().search(
            [("partner_id", "=", request.env.user.partner_id.id)]
        )
        return request.render("alyaskin_ai_advisor.portal_my_analyses", {"analyses": analyses})


class AlyaWebsiteSale(WebsiteSale):
    @http.route()
    def product(self, product, category=None, pricelist=None, **kwargs):
        # La fiche produit du service d'analyse n'est pas une page de vente : les visiteurs
        # passent par la page d'analyse (conditions, état de l'IA). Les utilisateurs internes
        # gardent la fiche pour l'éditer. L'ajout au panier et le paiement ne passent pas ici.
        if product.sudo().alya_analysis_service and not request.env.user._is_internal():
            return request.redirect("/guide-routine-premium")
        return super().product(product, category=category, pricelist=pricelist, **kwargs)

    def _prepare_shop_payment_confirmation_values(self, order):
        values = super()._prepare_shop_payment_confirmation_values(order)
        for line in order.order_line.filtered(lambda item: item.product_id.product_tmpl_id.alya_analysis_service):
            entitlement = request.env["alyaskin.skin.analysis"].sudo()._grant_for_order_line(line)
            if entitlement and entitlement._has_valid_access():
                values["alya_analysis_url"] = "/guide-routine-premium/analyse/%s" % entitlement.access_token
                tokens = request.session.get("alya_tokens", [])
                request.session["alya_tokens"] = [*tokens, entitlement.access_token][-10:]
                break
        return values
