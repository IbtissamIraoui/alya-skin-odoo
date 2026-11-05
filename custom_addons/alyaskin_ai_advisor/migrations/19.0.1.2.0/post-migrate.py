from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    params = env["ir.config_parameter"].sudo()
    # Chaque fournisseur a désormais son modèle par défaut : l'ancien forçage Claude ne vaut que pour Anthropic.
    if params.get_param("alyaskin_ai.provider", "mock") != "anthropic" and params.get_param("alyaskin_ai.model") == "claude-opus-5-5":
        params.set_param("alyaskin_ai.model", False)
    if not params.get_param("alyaskin_ai.tier"):
        params.set_param("alyaskin_ai.tier", "free")
