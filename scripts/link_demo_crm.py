"""Lie une opportunité CRM fictive à la vente livrée et facturée DEMO-ALYA-01."""

if env.company.name != "Alya Skin":
    raise RuntimeError("Base active incorrecte; scénario arrêté.")

customer = env.ref("alyaskin_demo.customer_pro_01")
lead = env["crm.lead"].search([
    ("name", "=", "DEMO-ALYA-CRM-01 - Réassort pharmacie"),
    ("partner_id", "=", customer.id),
], limit=1)
if not lead:
    lead = env["crm.lead"].create({
        "name": "DEMO-ALYA-CRM-01 - Réassort pharmacie",
        "type": "opportunity",
        "partner_id": customer.id,
        "expected_revenue": 2500,
        "description": "Opportunité fictive reliée à la commande pédagogique DEMO-ALYA-01.",
    })

order = env["sale.order"].search([("client_order_ref", "=", "DEMO-ALYA-01")], limit=1)
if not order or order.state != "sale":
    raise RuntimeError("Commande de démonstration confirmée introuvable.")
order.opportunity_id = lead.id
env.cr.commit()
print(f"CRM vérifié : opportunité {lead.name} reliée à la commande {order.name}.")
