"""Run Odoo's normal post-processing for the latest successful demo checkout."""

from odoo.exceptions import UserError

if env.company.name != "Alya Skin":
    raise UserError("Refus de traiter une transaction hors de la base Alya Skin.")

orders = env["sale.order"].search([
    ("partner_id.email", "=", "checkout.web@example.invalid"),
    ("website_id", "!=", False),
    ("state", "in", ("draft", "sent")),
], order="id desc", limit=10)
transactions = env["payment.transaction"].search([
    ("state", "=", "done"),
    ("is_post_processed", "=", False),
    ("provider_id.code", "=", "demo"),
    ("sale_order_ids", "in", orders.ids),
], order="id desc", limit=1)
if not transactions:
    raise UserError("Aucun paiement demo réussi non traité ne correspond au client web fictif.")

params = env["ir.config_parameter"].sudo()
key = "sale.async_emails"
old_value = params.get_param(key)
cron = env.ref("sale.send_pending_emails_cron", raise_if_not_found=False)
old_cron_active = cron.active if cron else False

with env.cr.savepoint():
    # La confirmation standard peut générer une pièce jointe PDF. Différer son courriel
    # permet de confirmer localement la vente même lorsque wkhtmltopdf est absent.
    params.set_param(key, "True")
    if cron and not cron.active:
        cron.active = True
    transactions._post_process()
    if any(order.state != "sale" for order in transactions.sale_order_ids):
        raise UserError("Le post-traitement n'a pas confirmé la commande comme prévu.")

if old_value is None:
    params.search([("key", "=", key)]).unlink()
else:
    params.set_param(key, old_value)
if cron:
    cron.active = old_cron_active
env.cr.commit()

order = transactions.sale_order_ids[:1]
print(
    f"Checkout confirmé: commande={order.name}, état={order.state}; "
    f"transaction={transactions.reference}, état={transactions.state}, "
    f"post-traitée={transactions.is_post_processed}; "
    f"courriel={order.pending_email_template_id.display_name or 'aucun'} (SMTP non testé)."
)
