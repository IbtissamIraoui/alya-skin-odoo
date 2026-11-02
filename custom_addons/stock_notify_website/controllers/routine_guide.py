from odoo import http
from odoo.http import request
from odoo.addons.stock_notify_website.models.routine_guide import (
    AGE_RANGES, FREE_NEEDS, FREE_SKIN_TYPES, ROUTINE_GOALS, SKIN_CONCERNS, SKIN_PROFILES,
    YES_NO_SOMETIMES,
)


BUDGET_OPTIONS = [
    ("", "Sans limite de budget"),
    ("150", "Jusqu’à 150 DH"),
    ("250", "Jusqu’à 250 DH"),
    ("400", "Jusqu’à 400 DH"),
]


class AlyaRoutineGuideController(http.Controller):

    @http.route("/guide-routine-premium", type="http", auth="public", website=True,
                sitemap=True, methods=["GET", "POST"], csrf=True)
    def routine_guide_premium(self, **post):
        result = False
        error = False
        selected_concerns = []
        selected_skin_profile = ""
        selected_budget = ""
        if request.httprequest.method == "POST":
            form = request.httprequest.form
            selected_concerns = list(dict.fromkeys(form.getlist("skin_concerns")))
            selected_skin_profile = form.get("skin_profile", "")
            selected_budget = form.get("budget", "")
            valid_budgets = {value for value, _label in BUDGET_OPTIONS}
            if (not 1 <= len(selected_concerns) <= 3
                    or any(item not in SKIN_CONCERNS for item in selected_concerns)
                    or selected_skin_profile not in SKIN_PROFILES
                    or selected_budget not in valid_budgets):
                error = "Indiquez votre type de peau, choisissez une à trois préoccupations et un budget valide."
            else:
                budget_max = int(selected_budget) if selected_budget else None
                result = request.env["alyaskin.routine.guide"].sudo().advise_from_answers(
                    selected_concerns, selected_skin_profile, budget_max
                )
        return request.render("stock_notify_website.alyaskin_routine_premium", {
            "error": error, "result": result,
            "goals": [{"key": key, **value} for key, value in ROUTINE_GOALS.items()],
            "skin_concerns": [{"key": key, **value} for key, value in SKIN_CONCERNS.items()],
            "skin_profiles": SKIN_PROFILES,
            "selected_concerns": selected_concerns,
            "selected_skin_profile": selected_skin_profile,
            "selected_budget": selected_budget,
            "budget_options": BUDGET_OPTIONS,
        })

    @http.route(
        "/guide-routine",
        type="http",
        auth="public",
        website=True,
        sitemap=True,
        methods=["GET", "POST"],
        csrf=True,
    )
    def routine_guide(self, **post):
        answers = {}
        error = False
        result = False

        if request.httprequest.method == "POST":
            form = request.httprequest.form
            answers = {
                "skin_type": form.get("skin_type", ""),
                "imperfections": form.get("imperfections", ""),
                "sensitive": form.get("sensitive", ""),
                "needs": list(dict.fromkeys(form.getlist("needs"))),
                "age_range": form.get("age_range", ""),
                "budget": form.get("budget", ""),
            }
            valid_budgets = {value for value, _label in BUDGET_OPTIONS}
            if (answers["skin_type"] not in FREE_SKIN_TYPES
                    or answers["imperfections"] not in YES_NO_SOMETIMES
                    or answers["sensitive"] not in YES_NO_SOMETIMES
                    or not answers["needs"]
                    or any(need not in FREE_NEEDS for need in answers["needs"])
                    or answers["age_range"] not in AGE_RANGES
                    or answers["budget"] not in valid_budgets):
                error = "Répondez à toutes les questions et choisissez au moins un besoin."
            else:
                budget_max = int(answers["budget"]) if answers["budget"] else None
                result = request.env["alyaskin.routine.guide"].sudo().free_guide(
                    answers["skin_type"], answers["imperfections"], answers["sensitive"],
                    answers["needs"], answers["age_range"], budget_max,
                )

        return request.render("stock_notify_website.alyaskin_routine_guide", {
            "skin_types": FREE_SKIN_TYPES,
            "yes_no": YES_NO_SOMETIMES,
            "needs": FREE_NEEDS,
            "age_ranges": AGE_RANGES,
            "budget_options": BUDGET_OPTIONS,
            "answers": answers,
            "error": error,
            "result": result,
        })
