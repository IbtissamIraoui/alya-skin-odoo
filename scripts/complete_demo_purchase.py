"""Crée une RFQ, réceptionne, facture et paie l'achat fictif d'ALY-006."""

from odoo import fields

if env.company.name != "Alya Skin":
    raise RuntimeError("Base active incorrecte; scénario arrêté.")

product = env["product.template"].search([("default_code", "=", "ALY-006")], limit=1)
order = env["purchase.order"].search([("partner_ref", "=", "DEMO-ALYA-BUY-01")], limit=1)
if not order:
    if not product or product.sr_suggested_qty <= 0:
        raise RuntimeError("ALY-006 doit avoir une suggestion positive avant le scénario d'achat.")
    wizard = env["smart.replenishment.rfq.wizard"].create({
        "product_tmpl_ids": [(6, 0, product.ids)],
    })
    wizard.action_create_rfqs()
    order = env["purchase.order"].search([
        ("origin", "=", "Alya Skin - Réapprovisionnement intelligent"),
        ("order_line.product_id.product_tmpl_id", "=", product.id),
        ("state", "in", ("draft", "sent")),
    ], order="id desc", limit=1)
    if not order:
        raise RuntimeError("Le wizard n'a pas créé de RFQ pour ALY-006.")
    order.partner_ref = "DEMO-ALYA-BUY-01"

if order.state in ("draft", "sent"):
    order.button_confirm()
for picking in order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")):
    picking.action_assign()
    for move in picking.move_ids:
        move.write({"quantity": move.product_uom_qty, "picked": True})
    result = picking.button_validate()
    if isinstance(result, dict) and result.get("res_model") == "stock.backorder.confirmation":
        env["stock.backorder.confirmation"].browse(result["res_id"]).process()

if not order.invoice_ids.filtered(lambda move: move.move_type == "in_invoice"):
    order.action_create_invoice()
bill = order.invoice_ids.filtered(lambda move: move.move_type == "in_invoice")[:1]
if not bill:
    raise RuntimeError("La facture fournisseur n'a pas été créée.")
if bill.state == "draft":
    bill.invoice_date = fields.Date.context_today(bill)
    bill.action_post()
if bill.payment_state != "paid":
    journal = env["account.journal"].search([
        ("company_id", "=", env.company.id), ("type", "in", ("bank", "cash")),
    ], limit=1)
    wizard = env["account.payment.register"].with_context(
        active_model="account.move", active_ids=bill.ids,
    ).create({
        "journal_id": journal.id,
        "payment_date": fields.Date.context_today(bill),
    })
    wizard.action_create_payments()

env["product.template"]._cron_recompute_indicators()
if bill.payment_state != "paid":
    raise RuntimeError(f"Facture fournisseur {bill.name} pas réglée ({bill.payment_state}).")
if product.product_variant_id.qty_available <= 0:
    raise RuntimeError("La réception n'a pas augmenté le stock disponible.")
env.cr.commit()
print(f"Achat terminé : {order.partner_ref}; état commande {order.state}; réception faite;")
print(f"facture {bill.name} {bill.payment_state}; stock ALY-006={product.product_variant_id.qty_available}; alerte={product.sr_alert_level}.")
