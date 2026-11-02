import json
import re

from odoo import api, models, _
from odoo.exceptions import ValidationError

from .ai_service import (
    AGE_RANGES, CONCERN_KEYS, CURRENT_ROUTINES, PROFILE_KEYS, RED_FLAG_KEYS, SAFE_RED_FLAGS,
)

# (moment, step, position in the displayed routine, label). Listed by priority: the
# essentials claim the budget first, the optional steps only use what remains.
ROUTINE_PLAN = [
    ("morning", "cleanse", 10, "Nettoyer doucement"),
    ("morning", "spf", 40, "Terminer par une protection solaire SPF 30 ou 50"),
    ("morning", "hydrate", 30, "Hydrater"),
    ("evening", "cleanse", 20, "Nettoyer pour retirer les impuretés"),
    ("evening", "hydrate", 40, "Maintenir l’hydratation"),
    ("evening", "remove", 10, "Démaquiller"),
    ("morning", "serum", 20, "Appliquer un sérum adapté"),
    ("evening", "serum", 30, "Appliquer un sérum sans superposer les actifs forts"),
]
OPTIONAL_STEPS = {"serum", "remove"}
STRONG_ACTIVES = {"retinol", "aha", "bha"}

SKIN_NEEDS = {
    "blackheads": "Garder les pores dégagés avec un nettoyage régulier et doux.",
    "pores": "Limiter l’apparence des pores par un nettoyage adapté.",
    "texture": "Lisser l’aspect de la peau en la gardant hydratée.",
    "pigmentation_marks": "Protéger des UV pour limiter l’accentuation des marques.",
    "blemishes": "Nettoyer sans agresser pour apaiser les imperfections visibles.",
    "dehydration": "Renforcer l’hydratation matin et soir.",
    "redness": "Privilégier des soins doux et limiter les frottements.",
    "dullness": "Redonner de l’éclat par l’hydratation et une protection quotidienne.",
    "shine": "Équilibrer la brillance sans dessécher la peau.",
}
GENERAL_ADVICE = [
    "Appliquez les soins du plus léger au plus riche.",
    "Introduisez un seul nouveau produit à la fois, à une ou deux semaines d’intervalle.",
    "Renouvelez la protection solaire en cas d’exposition prolongée.",
]
PRECAUTIONS = [
    "Faites un essai sur une petite zone avant d’utiliser un nouveau produit.",
    "Arrêtez un produit en cas de brûlure, de démangeaison ou de rougeur persistante.",
    "Une lésion suspecte, une douleur ou un problème persistant doit être vu par un dermatologue.",
    "Cette routine est indicative et ne remplace pas un avis médical.",
]


class AlyaRoutineEngine(models.AbstractModel):
    _name = "alyaskin.routine.engine"
    _description = "Moteur de routine Alya basé sur les produits Odoo"

    @api.model
    def _validate_answers(self, answers):
        expected = {
            "skin_type", "after_wash", "main_concern", "reactivity", "budget", "age_range",
            "makeup", "current_routine", "avoid_actives", "avoid_text", "city",
        }
        if not isinstance(answers, dict) or set(answers) != expected:
            raise ValidationError(_("Réponses d’affinage invalides."))
        active_keys = set(self.env["alyaskin.skin.active"].sudo().search([]).mapped("key"))
        if (answers["skin_type"] not in PROFILE_KEYS
                or answers["after_wash"] not in {"tight", "comfortable", "shiny"}
                or answers["main_concern"] not in CONCERN_KEYS
                or answers["reactivity"] not in {"yes", "sometimes", "no"}
                or answers["budget"] not in {"150", "250", "400", "800"}
                or answers["age_range"] not in AGE_RANGES
                or answers["makeup"] not in {"yes", "no"}
                or answers["current_routine"] not in CURRENT_ROUTINES
                or not set(answers["avoid_actives"]) <= active_keys
                or len(answers["avoid_text"]) > 200
                or len(answers["city"]) > 80):
            raise ValidationError(_("Une réponse d’affinage ne figure pas dans les choix autorisés."))

    @api.model
    def _resolve_profile(self, answers):
        if answers["reactivity"] == "yes":
            return "sensitive"
        if answers["after_wash"] == "tight":
            return "dry"
        if answers["after_wash"] == "shiny":
            return "oily"
        return answers["skin_type"]

    @api.model
    def _product_row(self, product, step, position, label):
        documented = bool(product.alya_active_ids)
        return {
            "step": step, "position": position, "label": label, "product_id": product.id,
            "name": product.name, "price": product.list_price,
            "url": product.website_url,
            "image_url": "/web/image/product.template/%s/image_256" % product.id,
            "description": product.description_sale or product.categ_id.name,
            "available_qty": product.product_variant_id.free_qty,
            "demo_metadata": product.alya_metadata_demo_only,
            "inci": product.alya_inci_actives or "Composition à vérifier sur l’emballage.",
            "verify_inci": not documented,
        }

    @api.model
    def build_routine(self, analysis, answers):
        self._validate_answers(answers)
        red_flags = analysis.get("red_flags", [])
        if any(flag not in RED_FLAG_KEYS for flag in red_flags):
            raise ValidationError(_("Un signal d’orientation est invalide."))
        budget = int(answers["budget"])
        if red_flags:
            return {
                "morning": [], "evening": [], "total": 0, "budget": budget,
                "red_flag_messages": [SAFE_RED_FLAGS[flag] for flag in red_flags],
                "blocked_for_safety": True, "conflicts": [], "needs": [], "advice": [],
                "precautions": PRECAUTIONS, "avoid_warning": False,
            }

        profile_key = self._resolve_profile(answers)
        concern_keys = set(analysis.get("concerns", [])) | {answers["main_concern"]}
        concerns = self.env["alyaskin.skin.concern"].sudo().search([("key", "in", list(concern_keys))])
        avoid_actives = set(answers["avoid_actives"])
        avoid_terms = [term.casefold() for term in re.split(r"[,;\n]+", answers["avoid_text"]) if term.strip()]
        avoid_terms = [term.strip() for term in avoid_terms]
        chosen_products = self.env["product.template"]
        chosen_active_keys = set()
        used_total = 0.0
        conflict_notes = []

        def is_excluded(product):
            searchable = " ".join(filter(None, [
                product.display_name, product.alya_inci_actives,
                *product.alya_active_ids.mapped("name"),
            ])).casefold()
            return (bool(avoid_actives & set(product.alya_active_ids.mapped("key")))
                    or any(term in searchable for term in avoid_terms))

        result = {
            "morning": [], "evening": [], "total": 0, "budget": budget,
            "red_flag_messages": [], "blocked_for_safety": False, "conflicts": conflict_notes,
            "profile": profile_key,
            "needs": [SKIN_NEEDS[key] for key in sorted(concern_keys)],
            "advice": list(GENERAL_ADVICE),
            "precautions": PRECAUTIONS,
            "avoid_warning": bool(avoid_actives or avoid_terms),
        }
        if answers["current_routine"] == "none":
            result["advice"].insert(0, "Vous débutez : commencez par nettoyant, crème et protection solaire, puis ajoutez le sérum.")
        for moment, step, position, label in ROUTINE_PLAN:
            if step == "remove" and answers["makeup"] != "yes":
                continue
            candidates = self.env["product.template"].sudo().search([
                ("alya_routine_step", "=", step), ("is_published", "=", True),
                ("alya_analysis_service", "=", False),
            ], order="list_price asc, id asc")
            candidates = candidates.filtered(lambda product: (
                product.product_variant_id.free_qty > 0
                and (profile_key == "unsure" or not product.alya_skin_type_ids
                     or profile_key in product.alya_skin_type_ids.mapped("key"))
                and (product.alya_use_morning if moment == "morning" else product.alya_use_evening)
                and not (profile_key == "sensitive" and product.alya_sensitive_avoid)
                and not (moment == "morning" and set(product.alya_active_ids.mapped("key")) & STRONG_ACTIVES)
                and not is_excluded(product)
            ))
            if step == "serum":
                # A serum is only proposed when it answers a concern of this skin.
                candidates = candidates.filtered(lambda product: product.alya_concern_ids & concerns)
            candidates = candidates.sorted(
                key=lambda product: (-len(product.alya_concern_ids & concerns), product.list_price, product.id)
            )
            selected = self.env["product.template"]
            for product in candidates:
                if product in chosen_products:
                    selected = product
                    break
                if used_total + product.list_price > budget:
                    continue
                keys = set(product.alya_active_ids.mapped("key"))
                existing_strong = chosen_active_keys & STRONG_ACTIVES
                new_strong = keys & STRONG_ACTIVES
                if existing_strong and new_strong and not new_strong <= existing_strong:
                    note = "%s écarté : à ne pas superposer avec les actifs forts déjà retenus." % product.name
                    if note not in conflict_notes:
                        conflict_notes.append(note)
                    continue
                selected = product
                chosen_products |= product
                chosen_active_keys.update(keys)
                used_total += product.list_price
                break
            if selected:
                result[moment].append(self._product_row(selected, step, position, label))
            elif step not in OPTIONAL_STEPS or step == "remove":
                result[moment].append({
                    "step": step, "position": position, "label": label,
                    "product_id": False, "name": False, "price": 0,
                    "missing_note": "Aucune référence disponible ne correspond à ce budget et à vos exclusions.",
                })
        for moment in ("morning", "evening"):
            result[moment].sort(key=lambda row: row["position"])
        result["total"] = round(used_total, 2)
        result["metadata_note"] = "Les types de peau et actifs du catalogue sont des métadonnées de démonstration; vérifiez l’INCI de l’emballage."
        return result

    @api.model
    def refresh_rows(self, routine):
        """Replace the stored price and stock by the live Odoo values before display."""
        seen = {}
        for moment in ("morning", "evening"):
            for row in routine.get(moment, []):
                if not row.get("product_id"):
                    continue
                product = self.env["product.template"].sudo().browse(row["product_id"]).exists()
                available = bool(product) and product.is_published
                row["available_qty"] = product.product_variant_id.free_qty if available else 0
                if available:
                    row["price"] = product.list_price
                    seen[product.id] = product.list_price
        if seen:
            routine["total"] = round(sum(seen.values()), 2)
        return routine

    @api.model
    def serialize_answers(self, answers):
        return json.dumps(answers, ensure_ascii=False, separators=(",", ":"))
