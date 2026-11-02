from odoo import api, models


ROUTINE_GOALS = {
    "cleanse": {
        "label": "Nettoyer et rafraîchir",
        "category": "Nettoyants et toniques",
        "explanation": "Produits classés dans la catégorie Nettoyants et toniques.",
    },
    "hydrate": {
        "label": "Hydrater et nourrir",
        "category": "Hydratants et crèmes",
        "explanation": "Produits classés dans la catégorie Hydratants et crèmes.",
    },
    "serum": {
        "label": "Découvrir les sérums et essences",
        "category": "Sérums et essences",
        "explanation": "Produits classés dans la catégorie Sérums et essences.",
    },
    "sun": {
        "label": "Choisir une protection solaire",
        "category": "Solaire",
        "explanation": "Produits classés dans la catégorie Solaire.",
    },
    "body": {
        "label": "Prendre soin du corps et des mains",
        "category": "Corps et mains",
        "explanation": "Produits classés dans la catégorie Corps et mains.",
    },
}

SKIN_PROFILES = {
    "dry": "Sèche / tiraillements",
    "oily": "Grasse / brillante",
    "combination": "Mixte",
    "normal": "Normale",
    "sensitive": "Sensible ou réactive",
    "unsure": "Je ne sais pas encore",
}

# These are self-reported cosmetic concerns, not conditions detected from a photo.
# The rules deliberately map preferences to catalogue categories and never diagnose.
SKIN_CONCERNS = {
    "imperfections": {"label": "Imperfections / boutons", "goals": ["cleanse", "serum"]},
    "dryness": {"label": "Sécheresse / tiraillements", "goals": ["hydrate"]},
    "shine": {"label": "Brillance / excès de sébum", "goals": ["cleanse", "hydrate"]},
    "redness": {"label": "Rougeurs / peau réactive", "goals": ["hydrate"]},
    "spots": {"label": "Taches / teint irrégulier", "goals": ["serum", "sun"]},
    "dullness": {"label": "Teint terne", "goals": ["serum", "sun"]},
    "texture": {"label": "Texture / pores visibles", "goals": ["cleanse", "serum"]},
    "fine_lines": {"label": "Ridules / prévention", "goals": ["hydrate", "sun", "serum"]},
}

FREE_SKIN_TYPES = {
    "dry": "Peau sèche",
    "oily": "Peau grasse",
    "combination": "Peau mixte",
    "normal": "Peau normale",
    "unsure": "Je ne sais pas",
}
YES_NO_SOMETIMES = {"yes": "Oui", "no": "Non", "sometimes": "Parfois"}
FREE_NEEDS = {
    "hydration": {"label": "Hydratation", "concern": "dryness",
                  "description": "Votre peau a besoin d’hydratation matin et soir."},
    "imperfections": {"label": "Réduction des imperfections", "concern": "imperfections",
                      "description": "Un nettoyage doux et régulier aide à limiter les imperfections visibles."},
    "radiance": {"label": "Éclat du teint", "concern": "dullness",
                 "description": "Hydratation et protection quotidienne soutiennent l’éclat du teint."},
    "sebum": {"label": "Contrôle du sébum", "concern": "shine",
              "description": "Des textures légères aident à équilibrer la brillance sans dessécher."},
    "sun": {"label": "Protection solaire", "concern": "spots",
            "description": "Une protection SPF 30 ou 50 est à appliquer chaque matin."},
}
AGE_RANGES = {
    "under18": "Moins de 18 ans",
    "18_25": "18–25 ans",
    "26_35": "26–35 ans",
    "36_50": "36–50 ans",
    "over50": "Plus de 50 ans",
}

ROUTINE_STEPS = {
    "cleanse": {"morning": "Nettoyer doucement", "evening": "Nettoyer pour retirer les impuretés"},
    "hydrate": {"morning": "Hydrater", "evening": "Appliquer un soin hydratant"},
    "serum": {"morning": "Appliquer un sérum selon sa notice", "evening": "Appliquer un sérum selon sa notice"},
    "sun": {"morning": "Terminer par une protection solaire SPF 30+", "evening": False},
    "body": {"morning": "Hydrater le corps selon le besoin", "evening": "Hydrater le corps selon le besoin"},
}


class AlyaRoutineGuide(models.AbstractModel):
    _name = "alyaskin.routine.guide"
    _description = "Guide de choix cosmétique Alya Skin"

    @api.model
    def recommend_products(self, goals, skin_profile, budget_max=None):
        """Match selected catalogue categories and budget; skin profile is contextual only."""
        goals = list(dict.fromkeys(goals))
        if not goals or any(goal not in ROUTINE_GOALS for goal in goals):
            return {"products": self.env["product.template"], "goal": False,
                    "within_budget": False, "has_products": False}
        goal_data = [ROUTINE_GOALS[goal] for goal in goals]
        products = self.env["product.template"].sudo().search([
            ("website_published", "=", True),
            ("categ_id.name", "in", [item["category"] for item in goal_data]),
        ], order="list_price asc, id asc").filtered(
            lambda product: product.product_variant_id.free_qty > 0
        )
        affordable = products
        if budget_max is not None:
            affordable = products.filtered(lambda product: product.list_price <= budget_max)
        pool = affordable or products
        # Cover each chosen category before completing with the cheapest remaining products.
        selected = self.env["product.template"].browse()
        for item in goal_data:
            selected |= pool.filtered(lambda product: product.categ_id.name == item["category"])[:1]
        selected = (selected | pool)[:4]
        return {
            "products": selected,
            "goals": goal_data,
            "skin_profile": SKIN_PROFILES.get(skin_profile, ""),
            "sensitive_profile": skin_profile in ("sensitive", "unsure"),
            "within_budget": bool(affordable) if budget_max is not None else True,
            "has_products": bool(products),
            "budget_max": budget_max,
        }

    @api.model
    def advise_from_answers(self, concerns, skin_profile, budget_max=None):
        """Build a local, explainable cosmetic routine from visitor answers."""
        concerns = list(dict.fromkeys(concerns))
        if not concerns or any(item not in SKIN_CONCERNS for item in concerns):
            return {"valid": False}
        concern_goals = [
            goal for concern in concerns for goal in SKIN_CONCERNS[concern]["goals"]
        ]
        # Keep the core cleanse/moisturize/sun-protection routine even when the
        # selected concern only maps to a serum category.
        goals = list(dict.fromkeys(["cleanse", "hydrate", *concern_goals, "sun"]))
        result = self.recommend_products(goals, skin_profile, budget_max)
        morning_order = ("cleanse", "serum", "hydrate", "body", "sun")
        evening_order = ("cleanse", "serum", "hydrate", "body")
        result.update({
            "valid": True,
            "concerns": [SKIN_CONCERNS[item] for item in concerns],
            "morning_steps": [ROUTINE_STEPS[goal]["morning"] for goal in morning_order if goal in goals],
            "evening_steps": [ROUTINE_STEPS[goal]["evening"] for goal in evening_order if goal in goals and ROUTINE_STEPS[goal]["evening"]],
            "local_only": True,
        })
        if skin_profile == "sensitive":
            result["advice_note"] = "Introduisez un seul nouveau produit à la fois et arrêtez en cas d’irritation. Vérifiez les ingrédients et demandez conseil à un professionnel si nécessaire."
        return result

    @api.model
    def free_guide(self, skin_type, imperfections, sensitive, needs, age_range, budget_max=None):
        """Turn the free questionnaire into an indicative, explainable result."""
        concerns = [FREE_NEEDS[need]["concern"] for need in needs]
        if imperfections == "yes" and "imperfections" not in concerns:
            concerns.append("imperfections")
        result = self.advise_from_answers(
            concerns, "sensitive" if sensitive == "yes" else skin_type, budget_max
        )
        indication = FREE_SKIN_TYPES[skin_type]
        if skin_type == "unsure":
            if "sebum" in needs:
                indication = "Plutôt grasse ou mixte, à confirmer"
            elif "hydration" in needs:
                indication = "Plutôt sèche, à confirmer"
            else:
                indication = "Indéterminée : observez votre peau une heure après le nettoyage"
        tips = [
            "Nettoyez votre peau sans frotter et appliquez une crème adaptée.",
            "Appliquez une protection solaire chaque matin.",
            "Testez tout nouveau produit sur une petite zone.",
        ]
        if sensitive != "no":
            tips.append("Introduisez un seul nouveau produit à la fois et arrêtez en cas d’irritation.")
        if age_range == "under18":
            tips.append("Une routine simple suffit : nettoyant doux, crème et protection solaire.")
        result.update({
            "indication": indication,
            "needs_text": [FREE_NEEDS[need]["description"] for need in needs],
            "tips": tips,
        })
        return result
