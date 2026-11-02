from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    alyaskin_ai_provider = fields.Selection(
        [("mock", "Mock — démonstration locale"), ("anthropic", "Anthropic — analyse IA distante")],
        string="Fournisseur de vision Alya",
        default="mock",
        config_parameter="alyaskin_ai.provider",
        groups="base.group_system",
    )
    alyaskin_ai_api_key = fields.Char(
        string="Clé API Anthropic", config_parameter="alyaskin_ai.api_key",
        groups="base.group_system",
    )
    alyaskin_ai_model = fields.Char(
        string="Modèle Anthropic", default="claude-opus-5-5",
        config_parameter="alyaskin_ai.model", groups="base.group_system",
    )
    alyaskin_google_places_key = fields.Char(
        string="Clé Google Places", config_parameter="alyaskin_ai.google_places_key",
        groups="base.group_system",
    )
