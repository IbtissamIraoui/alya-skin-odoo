from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Nouvelles métadonnées : produits génériques de démonstration et types de peau affinés.
    env["alyaskin.ai.settings"].apply_product_metadata()
