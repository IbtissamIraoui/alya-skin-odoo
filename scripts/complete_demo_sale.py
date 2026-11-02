"""Finalise une facture et un paiement purement fictifs sur alya_skin_dev."""

from odoo import fields

if env.company.name != "Alya Skin":
    raise RuntimeError("Base active incorrecte; scénario arrêté.")

order = env["sale.order"].search([("client_order_ref", "=", "DEMO-ALYA-01")], limit=1)
if not order or order.state != "sale" or any(p.state != "done" for p in order.picking_ids):
    raise RuntimeError("La commande de démonstration doit être confirmée et livrée avant facturation.")

invoices = order.invoice_ids.filtered(lambda move: move.move_type == "out_invoice")
if not invoices:
    invoices = order._create_invoices()
invoice = invoices[:1]
if invoice.state == "draft":
    invoice.action_post()
journal = False
if invoice.payment_state != "paid":
    journal = env["account.journal"].search([
        ("company_id", "=", env.company.id), ("type", "in", ("bank", "cash")),
    ], limit=1)
    if not journal:
        raise RuntimeError("Aucun journal de paiement de démonstration configuré.")
    wizard = env["account.payment.register"].with_context(
        active_model="account.move", active_ids=invoice.ids,
    ).create({
        "journal_id": journal.id,
        "payment_date": fields.Date.context_today(invoice),
    })
    wizard.action_create_payments()

if invoice.payment_state != "paid":
    raise RuntimeError(f"Facture {invoice.name} pas encore payée (état {invoice.payment_state}).")

env.cr.commit()
print(f"Scénario de vente terminé : {order.client_order_ref}, facture {invoice.name}, état {invoice.payment_state}, journal {journal.name if journal else 'déjà réglée'}.")
