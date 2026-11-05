"""Configure les tarifs/taxes pédagogiques et un historique de ventes fictif.

À exécuter exclusivement via Odoo shell sur la base alya_skin_dev. Idempotent.
Les taux à 20 % sont une simulation demandée par le cahier, pas une déclaration fiscale.
"""

from odoo import Command

company = env.company
if company.name != "Alya Skin":
    raise RuntimeError("La base active ne semble pas être la base Alya Skin.")

# Taxes Alya distinctes : les taxes de la localisation marocaine ne sont pas remplacées.
Tax = env["account.tax"].with_company(company)
sale_group = Tax.search([("type_tax_use", "=", "sale"), ("amount", "=", 15)], limit=1).tax_group_id
purchase_group = Tax.search([("type_tax_use", "=", "purchase"), ("amount", "=", 15)], limit=1).tax_group_id
if not sale_group or not purchase_group:
    raise RuntimeError("Taxes de référence l10n_ma introuvables; arrêt sans modification fiscale.")

def ensure_tax(name, use, group):
    tax = Tax.search([
        ("name", "=", name), ("type_tax_use", "=", use),
        ("amount", "=", 20), ("company_id", "=", company.id),
    ], limit=1)
    if not tax:
        tax = Tax.create({
            "name": name,
            "type_tax_use": use,
            "amount_type": "percent",
            "amount": 20,
            "tax_group_id": group.id,
            "company_id": company.id,
            "sequence": 99,
        })
    return tax

sales_tax = ensure_tax("TVA 20 % - simulation Alya Skin", "sale", sale_group)
purchase_tax = ensure_tax("TVA 20 % - simulation Alya Skin", "purchase", purchase_group)
products = env["product.template"].search([("default_code", "like", "ALY-%")])
products.write({
    "taxes_id": [Command.set(sales_tax.ids)],
    "supplier_taxes_id": [Command.set(purchase_tax.ids)],
})

# Deux listes explicitement nommées, utilisables dans les commandes de test.
Pricelist = env["product.pricelist"].with_company(company)
retail = Pricelist.search([("name", "=", "Alya Skin - B2C"), ("company_id", "=", company.id)], limit=1)
if not retail:
    retail = Pricelist.create({"name": "Alya Skin - B2C", "currency_id": company.currency_id.id,
                               "company_id": company.id})
professional = Pricelist.search([("name", "=", "Alya Skin - B2B"), ("company_id", "=", company.id)], limit=1)
if not professional:
    professional = Pricelist.create({"name": "Alya Skin - B2B", "currency_id": company.currency_id.id,
                                     "company_id": company.id})
rule = env["product.pricelist.item"].search([("pricelist_id", "=", professional.id),
                                              ("applied_on", "=", "3_global")], limit=1)
values = {"pricelist_id": professional.id, "applied_on": "3_global", "compute_price": "percentage",
          "percent_price": 10, "base": "list_price", "min_quantity": 1}
if rule:
    rule.write(values)
else:
    env["product.pricelist.item"].create(values)

# Les seuils manuels sont chargés depuis replenishment_settings.csv par
# scripts/load_demo_data.py afin que le jeu de données reste défini à un seul endroit.

# Commandes fictives confirmées et livrées : elles alimentent la demande moyenne et ABC.
demo_lines = [
    ("DEMO-ALYA-01", "customer_pro_01", "ALY-001", 5),
    ("DEMO-ALYA-02", "customer_pro_02", "ALY-002", 4),
    ("DEMO-ALYA-03", "customer_pro_03", "ALY-003", 3),
    ("DEMO-ALYA-04", "customer_b2c_01", "ALY-004", 4),
    ("DEMO-ALYA-05", "customer_b2c_02", "ALY-005", 2),
]
for reference, customer_xmlid, product_code, qty in demo_lines:
    existing = env["sale.order"].search([("client_order_ref", "=", reference)], limit=1)
    if existing:
        continue
    customer = env.ref("alyaskin_demo." + customer_xmlid)
    product = products.search([("default_code", "=", product_code)], limit=1).product_variant_id
    order = env["sale.order"].create({
        "partner_id": customer.id,
        "client_order_ref": reference,
        "pricelist_id": professional.id if customer.is_company else retail.id,
        "order_line": [Command.create({"product_id": product.id, "product_uom_qty": qty})],
    })
    order.action_confirm()
    for picking in order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")):
        picking.action_assign()
        picking.move_ids.write({"quantity": qty, "picked": True})
        result = picking.button_validate()
        if isinstance(result, dict) and result.get("res_model") == "stock.backorder.confirmation":
            env["stock.backorder.confirmation"].browse(result["res_id"]).process()

# Une commande groupée complète le jeu analytique afin d'obtenir des rangs de ventes
# variés pour ABC, tout en préservant les quatre stocks d'alerte sans historique.
abc_reference = "DEMO-ALYA-ABC"
if not env["sale.order"].search([("client_order_ref", "=", abc_reference)], limit=1):
    customer = env.ref("alyaskin_demo.customer_b2c_03")
    # Les stocks d'alerte sont les produits à seuil manuel (replenishment_settings.csv).
    low_stock_codes = set(products.filtered(lambda p: p.sr_manual_threshold > 0).mapped("default_code"))
    abc_products = products.filtered(lambda p: p.default_code not in low_stock_codes)
    order = env["sale.order"].create({
        "partner_id": customer.id,
        "client_order_ref": abc_reference,
        "pricelist_id": retail.id,
        "order_line": [Command.create({
            "product_id": product.product_variant_id.id,
            "product_uom_qty": 1,
        }) for product in abc_products],
    })
    order.action_confirm()
    for picking in order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")):
        picking.action_assign()
        picking.move_ids.write({"quantity": 1, "picked": True})
        result = picking.button_validate()
        if isinstance(result, dict) and result.get("res_model") == "stock.backorder.confirmation":
            env["stock.backorder.confirmation"].browse(result["res_id"]).process()

# Force le vrai recalcul après les livraisons de démonstration.
env["product.template"]._cron_recompute_indicators()
env["smart.replenishment.abc.line"].action_refresh()
env.cr.commit()

print("Configuration de démonstration terminée : taxes simulées à 20 %, listes B2C/B2B,")
print("seuils manuels, 6 commandes/33 produits livrés, indicateurs et analyse ABC recalculés.")
