from odoo import api, fields, models

from .ai_providers import PROVIDERS


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    alyaskin_ai_provider = fields.Selection(
        [
            ("mock", "Mock — démonstration locale"),
            ("gemini", "Google Gemini (AI Studio)"),
            ("anthropic", "Anthropic Claude"),
            ("openai_compatible", "Compatible OpenAI (Groq, proxy)"),
        ],
        string="Fournisseur de vision Alya",
        default="mock",
        config_parameter="alyaskin_ai.provider",
        groups="base.group_system",
    )
    alyaskin_ai_tier = fields.Selection(
        [("free", "Gratuit (démo uniquement)"), ("paid", "Payant")],
        string="Palier du fournisseur", default="free",
        config_parameter="alyaskin_ai.tier", groups="base.group_system",
    )
    alyaskin_ai_api_key = fields.Char(
        string="Clé API (développement)", config_parameter="alyaskin_ai.api_key",
        groups="base.group_system",
    )
    alyaskin_ai_model = fields.Char(
        string="Modèle", config_parameter="alyaskin_ai.model", groups="base.group_system",
    )
    alyaskin_ai_base_url = fields.Char(
        string="URL de base (compatible OpenAI)", config_parameter="alyaskin_ai.base_url",
        groups="base.group_system",
    )
    alyaskin_ai_timeout = fields.Integer(
        string="Délai maximal (s)", default=60, config_parameter="alyaskin_ai.timeout",
        groups="base.group_system",
    )
    alyaskin_ai_max_retries = fields.Integer(
        string="Nouveaux essais réseau", default=1, config_parameter="alyaskin_ai.max_retries",
        groups="base.group_system",
    )
    alyaskin_ai_hourly_cap = fields.Integer(
        string="Appels par heure et par IP", default=10, config_parameter="alyaskin_ai.hourly_cap",
        groups="base.group_system",
    )
    alyaskin_ai_status = fields.Text(
        string="État de l’analyse IA", compute="_compute_alyaskin_ai_status", groups="base.group_system",
    )
    alyaskin_google_places_key = fields.Char(
        string="Clé Google Places", config_parameter="alyaskin_ai.google_places_key",
        groups="base.group_system",
    )

    @api.depends("alyaskin_ai_provider", "alyaskin_ai_tier")
    def _compute_alyaskin_ai_status(self):
        # État de la configuration enregistrée, pas des valeurs en cours de saisie.
        status = self.env["alyaskin.ai.service"].sudo().ai_status()
        for settings in self:
            settings.alyaskin_ai_status = "\n".join(status["warnings"])

    @api.onchange("alyaskin_ai_provider")
    def _onchange_alyaskin_ai_provider(self):
        provider = PROVIDERS.get(self.alyaskin_ai_provider)
        if provider:
            self.alyaskin_ai_model = provider.default_model
