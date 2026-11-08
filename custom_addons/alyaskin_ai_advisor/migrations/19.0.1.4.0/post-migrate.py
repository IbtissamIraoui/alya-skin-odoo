from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Cicaplast Baume B5+ et Weleda Skin Food redeviennent compatibles avec une peau mixte.
    env["alyaskin.ai.settings"].apply_product_metadata()
