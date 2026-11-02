from . import controllers
from . import models
from . import report


def post_init_hook(env):
    env["alyaskin.ai.settings"].sudo().apply_product_metadata()
    params = env["ir.config_parameter"].sudo()
    # Order e-mails attach a PDF: rendering it must never interrupt a confirmed payment.
    params.set_param("sale.async_emails", "True")
    env.ref("sale.send_pending_emails_cron").sudo().active = True
    if not params.get_param("alyaskin_ai.provider"):
        params.set_param("alyaskin_ai.provider", "mock")
    if not params.get_param("alyaskin_ai.model"):
        params.set_param("alyaskin_ai.model", "claude-opus-5-5")
