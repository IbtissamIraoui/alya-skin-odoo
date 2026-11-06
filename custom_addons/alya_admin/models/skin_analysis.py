import json

from odoo import _, fields, models
from odoo.exceptions import AccessError

from odoo.addons.alyaskin_ai_advisor.models.ai_providers import PROVIDERS


class AlyaSkinAnalysis(models.Model):
    _inherit = "alyaskin.skin.analysis"

    # Champs calculés non stockés : aucune colonne ajoutée, la photo n'existe nulle part.
    alya_call_ids = fields.One2many("alya.ai.call", "analysis_id", string="Appels au fournisseur", readonly=True)
    alya_provider = fields.Char(string="Fournisseur", compute="_compute_alya_admin")
    alya_model = fields.Char(string="Modèle", compute="_compute_alya_admin")
    alya_mode = fields.Char(string="Mode", compute="_compute_alya_admin")
    alya_analysis_date = fields.Char(string="Date du bilan", compute="_compute_alya_admin")
    alya_duration = fields.Float(string="Durée totale (s)", digits=(6, 1), compute="_compute_alya_admin")
    alya_failures = fields.Integer(string="Appels en échec", compute="_compute_alya_admin")
    alya_cost = fields.Float(string="Coût estimé (DH)", digits=(10, 4), compute="_compute_alya_admin")

    def _compute_alya_admin(self):
        modes = {"mock": "Démo (résultat fictif)", "free": "Palier gratuit", "paid": "Palier payant"}
        for analysis in self:
            calls = analysis.sudo().alya_call_ids
            try:
                meta = json.loads(analysis.sudo().analysis_json or "{}").get("_meta") or {}
            except ValueError:
                meta = {}
            last = calls[:1]
            provider_cls = PROVIDERS.get(last.provider)
            analysis.alya_provider = meta.get("label") or (provider_cls.label if provider_cls else last.provider) or ""
            analysis.alya_model = meta.get("model") or last.model_name or ""
            analysis.alya_mode = modes.get(meta.get("mode"), "")
            analysis.alya_analysis_date = meta.get("date") or ""
            analysis.alya_duration = sum(calls.mapped("duration"))
            analysis.alya_failures = len(calls.filtered(lambda call: call.status != "ok"))
            analysis.alya_cost = sum(calls.mapped("cost"))

    def action_alya_erase_data(self):
        """Réutilise la suppression existante ; réservée aux administrateurs Alya."""
        if not self.env.user.has_group("alya_admin.group_alya_admin"):
            raise AccessError(_("Seul un administrateur Alya peut supprimer les données d'une analyse."))
        self._erase_personal_data()
        return True
