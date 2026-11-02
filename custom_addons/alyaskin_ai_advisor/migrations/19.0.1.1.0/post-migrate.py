from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["alyaskin.ai.settings"].apply_product_metadata()
    params = env["ir.config_parameter"].sudo()
    params.set_param("sale.async_emails", "True")
    env.ref("sale.send_pending_emails_cron").sudo().active = True
    if params.get_param("alyaskin_ai.model") == "claude-haiku-4-5-20251001":
        params.set_param("alyaskin_ai.model", "claude-opus-5-5")
